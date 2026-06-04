"""Noyau du chatbot salle de sport."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, List

from api_integration import GymAPI
from database import save_conversation_entry


LOGGER = logging.getLogger("gym_chatbot")


@dataclass(frozen=True)
class IntentRule:
	"""Regle simple de detection d'intention par mots-cles."""

	name: str
	keywords: List[str]


class GymChatbot:
	"""Chatbot de base pour une salle de sport."""

	def __init__(self, gym_api: GymAPI | None = None) -> None:
		self.user_context: Dict[str, Dict[str, Any]] = {}
		self.intent_rules: List[IntentRule] = self._build_intent_rules()
		self.gym_api = gym_api or GymAPI()

	def _is_time_in_slot(self, start_time: str, slot: str) -> bool:
		"""Verifie si une heure HH:MM tombe dans un creneau matin/midi/soir."""
		try:
			hour = int(start_time.split(":")[0])
		except (ValueError, IndexError):
			return False

		if slot == "matin":
			return 6 <= hour < 12
		if slot == "midi":
			return 12 <= hour < 17
		if slot == "soir":
			return 17 <= hour <= 23
		return False

	def _build_intent_rules(self) -> List[IntentRule]:
		"""Definit les intentions detectees par le bot."""
		return [
			IntentRule("greeting", ["bonjour", "salut", "hello", "bonsoir"]),
			IntentRule("guide", ["guide", "!gym guide"]),
			IntentRule("help", ["aide", "help", "quoi faire", "commandes"]),
			IntentRule("class_search", ["cours", "crossfit", "yoga", "pilates", "cardio"]),
			IntentRule("schedule", ["horaire", "horaires", "quand", "disponible"]),
			IntentRule("booking", ["reserver", "reservation", "inscrire", "seance"]),
			IntentRule("membership", ["abonnement", "prix", "forfait", "mensuel", "trimestriel", "annuel"]),
			IntentRule("coach", ["coach", "entraineur", "prof"]),
			IntentRule("cancel", ["annuler", "supprimer", "desinscrire"]),
			IntentRule("feedback", ["plainte", "probleme", "avis", "suggestion"]),
		]

	def process_message(self, user_id: str, message: str) -> str:
		"""Traite le message utilisateur et renvoie une reponse."""
		if self._is_guide_command(message):
			response = self._build_guide_message()
			self.update_user_context(user_id, "last_intent", "guide")
			self.update_user_context(user_id, "last_entities", {})
			self._update_loop_tracking(user_id=user_id, clean_message=self._preprocess(message), response=response)

			try:
				save_conversation_entry(
					user_id=user_id,
					user_message=message,
					bot_response=response,
					intent="guide",
					entities=json.dumps({}, ensure_ascii=True),
				)
			except Exception:
				LOGGER.exception("Impossible d'enregistrer l'echange en base pour user_id=%s", user_id)

			return response

		previous_context = self.get_user_context(user_id)
		clean = self._preprocess(message)
		entities = self._extract_entities(clean)
		intent = self._classify_intent(clean, entities)
		intent, entities = self._resolve_follow_up(previous_context, intent, entities)

		self.update_user_context(user_id, "last_intent", intent)
		self.update_user_context(user_id, "last_entities", entities)

		response = self._generate_response(user_id, intent, entities)
		response = self._apply_loop_guard(
			user_id=user_id,
			clean_message=clean,
			intent=intent,
			entities=entities,
			response=response,
		)

		try:
			save_conversation_entry(
				user_id=user_id,
				user_message=message,
				bot_response=response,
				intent=intent,
				entities=json.dumps(entities, ensure_ascii=True),
			)
		except Exception:
			LOGGER.exception("Impossible d'enregistrer l'echange en base pour user_id=%s", user_id)

		return response

	def _apply_loop_guard(
		self,
		user_id: str,
		clean_message: str,
		intent: str,
		entities: Dict[str, List[str]],
		response: str,
	) -> str:
		"""Evite les boucles de reponse en proposant une sortie contextuelle."""
		context = self.get_user_context(user_id)
		last_response = str(context.get("last_bot_response", ""))
		last_message = str(context.get("last_user_message", ""))
		loop_count = int(context.get("loop_count", 0))

		if response == last_response and clean_message != last_message:
			loop_count += 1
		else:
			loop_count = 0

		self.update_user_context(user_id, "loop_count", loop_count)

		if loop_count < 1:
			self._update_loop_tracking(user_id=user_id, clean_message=clean_message, response=response)
			return response

		recovery = self._build_loop_recovery_response(intent=intent, entities=entities)
		self.update_user_context(user_id, "coach_options", [])
		self.update_user_context(user_id, "coach_course", "")
		self.update_user_context(user_id, "last_intent", "help")
		self.update_user_context(user_id, "last_entities", {})
		self._update_loop_tracking(user_id=user_id, clean_message=clean_message, response=recovery)
		self.update_user_context(user_id, "loop_count", 0)
		return recovery

	def _update_loop_tracking(self, user_id: str, clean_message: str, response: str) -> None:
		"""Mise a jour des traces minimales pour la detection de boucles."""
		self.update_user_context(user_id, "last_user_message", clean_message)
		self.update_user_context(user_id, "last_bot_response", response)

	def _build_loop_recovery_response(self, intent: str, entities: Dict[str, List[str]]) -> str:
		"""Construit une reponse de secours pour debloquer la conversation."""
		if intent in {"coach", "coach_booking_prompt", "coach_booking_confirm"}:
			return (
				"On tourne en boucle, je simplifie. Recommence avec une phrase complete, "
				"ex: 'coach yoga lundi 18h30' ou 'coach yoga' puis 'oui' puis 'lundi'."
			)

		if intent in {"schedule", "booking", "confirmation"}:
			course = entities.get("course_type", ["yoga"])[0]
			return (
				"Je te propose de repartir proprement. Ecris exactement: "
				f"'reserver {course} lundi 18h' ou 'horaires {course} demain'."
			)

		if intent in {"membership", "membership_confirm"}:
			return "Je peux te repondre directement si tu ecris: 'abonnement mensuel', 'abonnement trimestriel' ou 'abonnement annuel'."

		return (
			"Je bloque sur ce fil. Essaie une demande complete avec objectif + details, "
			"ex: 'horaires yoga demain', 'reserver crossfit mardi 19h' ou '!gym guide'."
		)

	def _resolve_follow_up(
		self,
		context: Dict[str, Any],
		intent: str,
		entities: Dict[str, List[str]],
	) -> tuple[str, Dict[str, List[str]]]:
		"""Deduit une intention a partir du contexte quand le message est court."""
		last_intent = context.get("last_intent")
		last_entities = context.get("last_entities", {})

		merged_entities: Dict[str, List[str]] = {
			"course_type": list(entities.get("course_type", [])),
			"time": list(entities.get("time", [])),
			"date": list(entities.get("date", [])),
			"slot": list(entities.get("slot", [])),
			"membership_plan": list(entities.get("membership_plan", [])),
		}
		merged_entities["affirmation"] = list(entities.get("affirmation", []))

		# Si une information manque, on la recupere depuis le tour precedent.
		# Exception: si l'utilisateur fournit une nouvelle date, on ne reprend pas le time
		# (car le time precedent etait specifique a l'ancienne date).
		for key in ("course_type", "time", "date", "slot", "affirmation", "membership_plan"):
			if not merged_entities[key] and isinstance(last_entities, dict):
				# Si nouvelle date fournie, ne pas heriter du time du contexte precedent
				if key == "time" and entities.get("date"):
					continue
				merged_entities[key] = list(last_entities.get(key, []))

		coach_options = context.get("coach_options", [])
		has_coach_options = isinstance(coach_options, list) and len(coach_options) > 0
		awaiting_reminder = bool(context.get("awaiting_reminder", False))

		# Flux coach: apres une proposition de creneaux,
		# "oui" doit demander une selection, puis un jour/heure doit confirmer.
		if last_intent in {"coach", "coach_booking_prompt"} and has_coach_options:
			affirmations = entities.get("affirmation", [])
			if "yes" in affirmations:
				return "coach_booking_prompt", merged_entities
			if "no" in affirmations:
				return "coach_booking_cancel", merged_entities
			if entities.get("date") or entities.get("time"):
				return "coach_booking_confirm", merged_entities

		# Flux rappel: apres une confirmation de reservation, le bot attend oui/non.
		if awaiting_reminder and entities.get("affirmation"):
			affirmations = entities.get("affirmation", [])
			if "yes" in affirmations:
				return "reminder_confirm", merged_entities
			if "no" in affirmations:
				return "reminder_cancel", merged_entities

		# Si on etait en contexte coach, une discipline seule (ex: "yoga")
		# doit rester une demande coach et non basculer vers class_search.
		if last_intent == "coach" and merged_entities.get("course_type"):
			return "coach", merged_entities

		# Cas principal: l'utilisateur repond juste "lundi", "demain", "18h", "matin", etc.
		# Cas special: l'utilisateur repond "oui" ou "non" apres une confirmation
		if intent == "unknown" and entities.get("affirmation"):
			if last_intent == "schedule":
				# Confirmation d'une reservation apres "Le prochain creneau disponible est a 10h30, confirme avec OUI."
				return "confirmation", merged_entities
			if last_intent == "membership":
				# Reponse a "Tu veux comparer les prix?"
				return "membership_confirm", merged_entities

		if intent == "unknown" and last_intent in {"class_search", "schedule", "booking"}:
			if entities.get("date"):
				return "schedule", merged_entities
			if entities.get("slot") and merged_entities.get("course_type"):
				# Si créneau (matin/midi/soir) + cours, c'est une demande d'horaires
				return "schedule", merged_entities
			if entities.get("time") and merged_entities.get("course_type"):
				return "booking", merged_entities
			if entities.get("course_type") and merged_entities.get("date"):
				return "schedule", merged_entities

		# Quand l'intention est deja detectee, on garde aussi le contexte utile.
		if intent in {"class_search", "schedule", "booking", "coach"}:
			return intent, merged_entities

		return intent, entities

	def _match_coach_option(self, options: List[Dict[str, Any]], entities: Dict[str, List[str]]) -> Dict[str, Any] | None:
		"""Selectionne un creneau coach selon jour/heure si fournis."""
		dates = entities.get("date", [])
		times = entities.get("time", [])

		if not options:
			return None

		date_match = dates[0] if dates else None
		time_match = times[0] if times else None

		if time_match:
			# Normalise 18h / 18:30 vers prefixe d'heure pour matching robuste.
			time_hour = time_match.split("h")[0].split(":")[0].zfill(2)
		else:
			time_hour = None

		for option in options:
			opt_day = str(option.get("day", "")).lower()
			opt_time = str(option.get("start_time", ""))
			if date_match and date_match not in opt_day:
				continue
			if time_hour and not opt_time.startswith(time_hour):
				continue
			return option

		return None

	def _preprocess(self, message: str) -> str:
		"""Nettoie le texte avant analyse."""
		text = message.lower().strip()
		text = re.sub(r"\s+", " ", text)
		return text

	def _is_guide_command(self, message: str) -> bool:
		"""Detecte la commande explicite de guide utilisateur."""
		clean = self._preprocess(message or "")
		return clean in {"guide", "!gym guide", "aide", "help", "commandes", "!gym help"}

	def _build_guide_message(self) -> str:
		"""Retourne un guide compact des commandes et mots-cles reconnus."""
		return (
			"GUIDE DU BOT SALLE DE SPORT\n"
			"\n"
			"Commande rapide\n"
			"- !gym guide : affiche ce guide\n"
			"\n"
			"Comment bien parler au bot\n"
			"- Utilise 1 objectif par message: horaires, reservation, abonnement, coach, annulation.\n"
			"- Donne si possible: cours + jour + heure.\n"
			"\n"
			"Mots-cles utiles (intents)\n"
			"- Saluer: bonjour, salut, hello, bonsoir\n"
			"- Aide: aide, help, commandes, guide\n"
			"- Cours: cours, yoga, crossfit, pilates, cardio, musculation, zumba\n"
			"- Horaires: horaire, horaires, quand, disponible, matin, midi, soir\n"
			"- Reservation: reserver, reservation, inscrire, seance\n"
			"- Abonnement: abonnement, forfait, prix, mensuel, trimestriel, annuel\n"
			"- Coach: coach, entraineur, prof\n"
			"- Annulation: annuler, supprimer, desinscrire\n"
			"\n"
			"Exemples qui marchent bien\n"
			"- !gym horaires yoga demain\n"
			"- !gym yoga lundi soir\n"
			"- !gym je veux reserver crossfit mardi 19h\n"
			"- !gym abonnement annuel\n"
			"- !gym coach musculation\n"
			"\n"
			"Astuce\n"
			"- Reponses courtes comprises selon le contexte: matin, midi, soir, oui, non."
		)

	def _classify_intent(self, message: str, entities: Dict[str, List[str]]) -> str:
		"""Detecte l'intention selon des mots-cles et des heuristiques simples."""
		has_course = bool(entities.get("course_type"))
		has_date = bool(entities.get("date"))
		has_time = bool(entities.get("time"))

		# Priorite aux demandes explicites de reservation.
		if any(keyword in message for keyword in ["reserver", "reservation", "inscrire", "seance"]):
			return "booking"

		# Si l'utilisateur demande des horaires, on classe en schedule,
		# meme si le message contient aussi un type de cours.
		if any(keyword in message for keyword in ["horaire", "horaires", "quand", "disponible"]):
			return "schedule"

		# Heuristique: cours + jour/heure sans verbe de reservation => demande d'horaire.
		if has_course and (has_date or has_time):
			return "schedule"

		for rule in self.intent_rules:
			if any(keyword in message for keyword in rule.keywords):
				return rule.name
		return "unknown"

	def _extract_entities(self, message: str) -> Dict[str, List[str]]:
		"""Extrait des entites simples: date, heure, type de cours, creneau et abonnement."""
		entities: Dict[str, List[str]] = {
			"course_type": [],
			"time": [],
			"date": [],
			"slot": [],
			"affirmation": [],
			"membership_plan": [],
		}

		course_types = ["yoga", "crossfit", "pilates", "cardio", "musculation", "zumba"]
		for course in course_types:
			if course in message:
				entities["course_type"].append(course)

		# Extraction d'heure simple: 18h, 18:30, 8h00
		time_matches = re.findall(r"\b(?:[01]?\d|2[0-3])(?:h|:[0-5]\d)(?:[0-5]\d)?\b", message)
		entities["time"].extend(time_matches)

		# Extraction de dates textuelles frequentes
		date_words = ["aujourd'hui", "demain", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
		for word in date_words:
			if word in message:
				entities["date"].append(word)

		# Extraction des creneaux horaires (matin, midi, soir)
		slot_words = ["matin", "midi", "soir"]
		for slot in slot_words:
			if slot in message:
				entities["slot"].append(slot)

		# Extraction de confirmation (oui/non)
		if any(word in message for word in ["oui", "yes", "ok", "d'accord", "accord"]):
			entities["affirmation"].append("yes")
		if any(word in message for word in ["non", "no", "nope"]):
			entities["affirmation"].append("no")

		# Extraction de forfait cible
		if "mensuel" in message:
			entities["membership_plan"].append("mensuel")
		if "trimestriel" in message:
			entities["membership_plan"].append("trimestriel")
		if "annuel" in message:
			entities["membership_plan"].append("annuel")

		return entities

	def _generate_response(self, user_id: str, intent: str, entities: Dict[str, List[str]]) -> str:
		"""Construit une reponse courte selon l'intention."""
		if intent == "greeting":
			return "Bonjour. Je peux t'aider pour les cours, horaires, reservations et abonnements."

		if intent == "guide":
			return self._build_guide_message()

		if intent == "help":
			return (
				"Tu peux me demander: horaires des cours, reservation de seance, "
				"infos abonnement, ou disponibilite d'un coach."
			)

		if intent == "class_search":
			courses = entities.get("course_type", [])
			if courses:
				return f"J'ai trouve des infos pour le cours: {', '.join(courses)}. Tu veux quel jour ?"
			return "Quel type de cours cherches-tu (yoga, crossfit, pilates, cardio) ?"

		if intent == "confirmation":
			return "Parfait! Ton créneau est réservé. À bientôt à la salle!"

		if intent == "membership_confirm":
			return (
				"Voici nos forfaits: "
				"- Mensuel: 39.99€ (accès libre, cours collectifs) "
				"- Trimestriel: 109.99€ (accès libre, cours, 2 séances coach) "
				"- Annuel: 349.99€ (accès libre, cours, coach prioritaire, gants offerts). "
				"Lequel t'intéresse?"
			)

		if intent == "schedule":
			courses = entities.get("course_type", [])
			dates = entities.get("date", [])
			times = entities.get("time", [])
			slots = entities.get("slot", [])
			
			if courses and dates and times:
				course = courses[0]
				day = dates[0]
				requested = times[0]
				requested_hour = requested.split("h")[0].split(":")[0].zfill(2)
				requested_time = f"{requested_hour}:00"

				candidates = self.gym_api.list_classes(day=day, query=course)
				exact_matches = [
					item for item in candidates
					if str(item.get("start_time", "")).startswith(requested_time[:2])
				]

				if not exact_matches:
					return f"Il n'y a pas de cours disponibles pour {course} {day} vers {requested}."

				next_time = str(exact_matches[0].get("start_time", requested_time))
				return (
					f"Parfait. Pour {course}, j'ai trouve un cours {day} vers {requested}: {next_time}. "
					"Confirme avec OUI pour reserver."
				)
			if courses and dates and slots:
				course = courses[0]
				day = dates[0]
				slot = slots[0]
				candidates = self.gym_api.list_classes(day=day, query=course)
				slot_candidates = [
					item for item in candidates
					if self._is_time_in_slot(str(item.get("start_time", "")), slot)
				]
				if not slot_candidates:
					return f"Il n'y a pas de cours disponibles pour {course} {day} en {slot}."

				times_list = [str(item.get("start_time", "")) for item in slot_candidates[:3]]
				if len(times_list) == 1:
					return (
						f"Parfait. Pour {course}, il y a un cours {day} en {slot} a {times_list[0]}. "
						"Confirme avec OUI pour reserver."
					)
				return (
					f"Parfait. Pour {course} {day} en {slot}, j'ai trouve: {', '.join(times_list)}. "
					"Dis-moi l'heure que tu veux reserver."
				)
			if courses and dates:
				return (
					f"Parfait. Pour {courses[0]}, je regarde les horaires de {dates[0]}. "
					"Tu veux plutot matin, midi ou soir ?"
				)
			if dates:
				return f"Je peux verifier les horaires pour {', '.join(dates)}. Quel cours t'interesse ?"
			return "Tu veux les horaires de quel cours et pour quel jour ?"

		if intent == "booking":
			courses = entities.get("course_type", [])
			times = entities.get("time", [])
			if courses and times:
				return (
					f"Parfait, je prepare la reservation pour {courses[0]} a {times[0]}. "
					"Confirme en repondant: OUI."
				)
			return "Pour reserver, donne-moi le cours, le jour et l'heure (ex: yoga demain 18h)."

		if intent == "membership":
			plans = entities.get("membership_plan", [])
			if plans:
				plan = plans[0]
				if plan == "mensuel":
					return "Forfait mensuel: 39.99 EUR/mois. Inclut acces libre et cours collectifs."
				if plan == "trimestriel":
					return "Forfait trimestriel: 109.99 EUR (3 mois). Inclut acces libre, cours collectifs et 2 seances coach."
				if plan == "annuel":
					return "Forfait annuel: 349.99 EUR/an. Inclut acces libre, cours collectifs, coach prioritaire et gants offerts."
			return "Nous avons des forfaits mensuel, trimestriel et annuel. Tu veux comparer les prix ?"

		if intent == "coach":
			courses = entities.get("course_type", [])
			if not courses:
				return "Tu veux un coach pour quelle discipline ? Je peux lister les disponibilites."

			discipline = courses[0]
			availabilities = self.gym_api.list_classes(query=discipline)
			if not availabilities:
				return f"Je n'ai pas trouve de disponibilite coach pour {discipline} pour le moment."

			lines = []
			for item in availabilities[:3]:
				coach_name = str(item.get("coach", "Coach inconnu"))
				day = str(item.get("day", "jour non precise"))
				start_time = str(item.get("start_time", "heure non precise"))
				lines.append(f"- {coach_name}: {day} a {start_time}")

			# Memorise les options proposees pour les reponses suivantes (oui, lundi, 18h...).
			self.update_user_context(user_id, "coach_options", availabilities[:3])
			self.update_user_context(user_id, "coach_course", discipline)

			return (
				f"Voici des disponibilites coach pour {discipline}:\n"
				+ "\n".join(lines)
				+ "\nSouhaites-tu reserver un de ces creneaux ?"
			)

		if intent == "coach_booking_prompt":
			context = self.get_user_context(user_id)
			options = context.get("coach_options", [])
			if not isinstance(options, list) or not options:
				return "Je n'ai plus les creneaux en memoire. Redonne la discipline (ex: yoga)."

			choices = [f"{item.get('day', '?')} a {item.get('start_time', '?')}" for item in options]
			return (
				"Parfait. Dis-moi le jour ou l'heure que tu veux (ex: lundi ou 18h30). "
				f"Choix proposes: {', '.join(choices)}."
			)

		if intent == "coach_booking_confirm":
			context = self.get_user_context(user_id)
			options = context.get("coach_options", [])
			course = str(context.get("coach_course", "ce cours"))
			if not isinstance(options, list) or not options:
				return "Je n'ai plus les creneaux en memoire. Redonne la discipline (ex: yoga)."

			selected = self._match_coach_option(options, entities)
			if selected is None:
				return "Je n'ai pas trouve ce creneau. Reponds avec un jour ou une heure proposes."

			coach_name = str(selected.get("coach", "Coach"))
			day = str(selected.get("day", "jour non precise"))
			start_time = str(selected.get("start_time", "heure non precise"))

			# Nettoie le contexte coach pour eviter les confirmations en boucle.
			self.update_user_context(user_id, "coach_options", [])
			self.update_user_context(user_id, "coach_course", "")
			self.update_user_context(user_id, "awaiting_reminder", True)

			return (
				f"Super, reservation coach confirmee pour {course} avec {coach_name}, {day} a {start_time}. "
				"Tu veux aussi que je te propose un rappel ?"
			)

		if intent == "coach_booking_cancel":
			self.update_user_context(user_id, "coach_options", [])
			self.update_user_context(user_id, "coach_course", "")
			self.update_user_context(user_id, "awaiting_reminder", False)
			return "Pas de souci, je n'ai rien reserve. Si tu veux, je peux proposer d'autres creneaux."

		if intent == "reminder_confirm":
			self.update_user_context(user_id, "awaiting_reminder", False)
			return "Top. Je t'enverrai un rappel avant le creneau."

		if intent == "reminder_cancel":
			self.update_user_context(user_id, "awaiting_reminder", False)
			return "Parfait, pas de rappel. Si besoin je peux quand meme t'aider pour un autre cours."

		if intent == "cancel":
			return "Je peux annuler une reservation. Donne-moi le cours et l'horaire a annuler."

		if intent == "feedback":
			return "Merci pour ton retour. Decris le probleme et je le note pour l'equipe."

		return "Je n'ai pas compris. Tu peux reformuler avec un objectif precis (cours, horaire, reservation, abonnement)."

	def update_user_context(self, user_id: str, key: str, value: Any) -> None:
		"""Met a jour le contexte conversationnel d'un utilisateur."""
		if user_id not in self.user_context:
			self.user_context[user_id] = {}
		self.user_context[user_id][key] = value

	def get_user_context(self, user_id: str) -> Dict[str, Any]:
		"""Recupere le contexte conversationnel d'un utilisateur."""
		return self.user_context.get(user_id, {})

	def clear_user_context(self, user_id: str) -> None:
		"""Supprime le contexte conversationnel d'un utilisateur."""
		if user_id in self.user_context:
			del self.user_context[user_id]

