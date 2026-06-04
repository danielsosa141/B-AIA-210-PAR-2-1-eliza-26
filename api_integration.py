"""Integration de donnees pour le chatbot salle de sport."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from typing import Any, Dict, List, Optional

try:
	import requests
except Exception:  # pragma: no cover - fallback si requests n'est pas installe
	requests = None


@dataclass(frozen=True)
class GymClass:
	"""Representation simple d'un cours."""

	id: str
	name: str
	coach: str
	day: str
	start_time: str
	duration_minutes: int
	spots_left: int


class GymAPI:
	"""Client de donnees pour les fonctionnalites de la salle de sport."""

	def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None) -> None:
		self.base_url = base_url
		self.api_key = api_key
		self.session = requests.Session() if requests else None
		self._mock_classes = self._build_mock_classes()
		self._mock_memberships = {
			"monthly": {"label": "Mensuel", "price": 39.99, "benefits": ["Acces libre", "Cours collectifs"]},
			"quarterly": {"label": "Trimestriel", "price": 109.99, "benefits": ["Acces libre", "Cours collectifs", "2 seances coach"]},
			"yearly": {"label": "Annuel", "price": 349.99, "benefits": ["Acces libre", "Cours collectifs", "Coach prioritaire", "Gants offerts"]},
		}

	def _build_mock_classes(self) -> List[GymClass]:
		"""Construit un planning fictif base sur des horaires moyens de salle."""
		return [
			GymClass("c1", "HIIT Express", "Lucas", "lundi", "07:00", 45, 10),
			GymClass("c2", "Pilates", "Sofia", "lundi", "12:30", 50, 12),
			GymClass("c3", "Yoga Flow", "Lea", "lundi", "18:30", 60, 14),
			GymClass("c4", "Musculation Debutant", "Emma", "mardi", "07:15", 60, 10),
			GymClass("c5", "Cross Training", "Karim", "mardi", "19:00", 45, 8),
			GymClass("c6", "Cardio Boxe", "Nassim", "mercredi", "18:45", 50, 9),
			GymClass("c7", "Yoga Recovery", "Lea", "jeudi", "12:15", 45, 11),
			GymClass("c8", "HIIT", "Lucas", "jeudi", "19:15", 40, 7),
			GymClass("c9", "Pilates", "Sofia", "vendredi", "18:00", 50, 13),
			GymClass("c10", "Cross Training", "Karim", "vendredi", "19:00", 45, 6),
			GymClass("c11", "Circuit Training", "Emma", "samedi", "10:00", 60, 10),
			GymClass("c12", "Stretch & Mobilite", "Sofia", "samedi", "11:30", 45, 12),
			GymClass("c13", "Yoga Doux", "Lea", "dimanche", "10:30", 60, 15),
			GymClass("c14", "Core Training", "Nassim", "dimanche", "12:00", 45, 10),
		]

	def list_classes(self, day: Optional[str] = None, query: Optional[str] = None) -> List[Dict[str, Any]]:
		"""Retourne la liste des cours disponibles."""
		classes = self._mock_classes

		if day:
			normalized_day = day.lower().strip()
			classes = [course for course in classes if course.day == normalized_day]

		if query:
			normalized_query = query.lower().strip()
			classes = [
				course for course in classes
				if normalized_query in course.name.lower()
				or normalized_query in course.coach.lower()
				or normalized_query in course.day.lower()
			]

		return [course.__dict__ for course in classes]

	def get_class_schedule(self, class_name: str) -> List[Dict[str, Any]]:
		"""Recherche les horaires d'un type de cours precis."""
		normalized = class_name.lower().strip()
		return [course.__dict__ for course in self._mock_classes if normalized in course.name.lower()]

	def get_coach_availability(self, coach_name: str) -> List[Dict[str, Any]]:
		"""Retourne les disponibilites d'un coach."""
		normalized = coach_name.lower().strip()
		return [course.__dict__ for course in self._mock_classes if normalized in course.coach.lower()]

	def get_membership_plans(self) -> List[Dict[str, Any]]:
		"""Retourne les forfaits d'abonnement disponibles."""
		return [
			{"id": key, **value}
			for key, value in self._mock_memberships.items()
		]

	def get_membership_plan(self, plan_id: str) -> Dict[str, Any]:
		"""Retourne le detail d'un forfait donne."""
		return self._mock_memberships.get(plan_id, {})

	def book_class(self, user_id: str, class_id: str) -> Dict[str, Any]:
		"""Simule une reservation de cours."""
		course = next((item for item in self._mock_classes if item.id == class_id), None)
		if not course:
			return {"success": False, "message": "Cours introuvable."}

		if course.spots_left <= 0:
			return {"success": False, "message": "Plus de places disponibles."}

		return {
			"success": True,
			"booking_id": f"bk_{user_id}_{class_id}",
			"class": course.__dict__,
			"message": f"Reservation confirmee pour {course.name} le {course.day} a {course.start_time}."
		}

	def cancel_booking(self, booking_id: str) -> Dict[str, Any]:
		"""Simule l'annulation d'une reservation."""
		return {
			"success": True,
			"booking_id": booking_id,
			"message": "Reservation annulee avec succes."
		}

	def get_gym_info(self) -> Dict[str, Any]:
		"""Retourne les informations generales de la salle."""
		return {
			"name": "Salle de Sport Demo",
			"address": "12 rue du Fitness, Paris",
			"opening_hours": {
				"lundi": "06:00 - 22:00",
				"mardi": "06:00 - 22:00",
				"mercredi": "06:00 - 22:00",
				"jeudi": "06:00 - 22:00",
				"vendredi": "06:00 - 22:00",
				"samedi": "08:00 - 20:00",
				"dimanche": "09:00 - 18:00",
			},
			"notes": "Horaires bases sur des amplitudes moyennes de salles de sport urbaines.",
			"phone": "+33 1 23 45 67 89",
		}

	def get_next_available_slot(self, class_name: str) -> Dict[str, Any]:
		"""Retourne le prochain creneau disponible pour un type de cours."""
		schedules = self.get_class_schedule(class_name)
		if not schedules:
			return {"success": False, "message": "Aucun cours trouve."}

		next_slot = schedules[0]
		return {
			"success": True,
			"class": next_slot,
			"message": f"Prochain cours disponible: {next_slot['name']} le {next_slot['day']} a {next_slot['start_time']}."
		}

	def search(self, topic: str) -> Dict[str, Any]:
		"""Recherche pratique unifiee pour le chatbot."""
		topic = topic.lower().strip()

		if topic in {"abonnement", "abonnements", "membership", "forfait"}:
			return {"success": True, "type": "membership", "data": self.get_membership_plans()}

		if topic in {"coach", "coachs", "entraineur"}:
			return {"success": True, "type": "coach", "data": [course.__dict__ for course in self._mock_classes]}

		classes = self.list_classes(query=topic)
		return {"success": True, "type": "class", "data": classes}

