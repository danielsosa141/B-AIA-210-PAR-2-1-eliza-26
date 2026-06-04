"""Point d'entree du chatbot salle de sport."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
from typing import Optional

from dotenv import load_dotenv

from api_integration import GymAPI
from chatbot_core import GymChatbot
from database import init_db
from message_handlers import BasePlatformHandler


LOGGER = logging.getLogger("gym_chatbot")


def setup_logging(verbose: bool = False) -> None:
	"""Configure un logging simple pour le projet."""
	level = logging.DEBUG if verbose else logging.INFO
	logging.basicConfig(
		level=level,
		format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
	)


def build_app() -> tuple[GymChatbot, GymAPI]:
	"""Initialise les composants principaux du chatbot."""
	init_db()
	gym_api = GymAPI()
	chatbot = GymChatbot(gym_api=gym_api)
	LOGGER.info("Application initialisee (DB + chatbot + API).")
	return chatbot, gym_api


def run_discord_bot(chatbot: GymChatbot, token: str, prefix: str = "!gym") -> None:
	"""Lance le bot sur Discord avec un prefix de commande."""
	try:
		import discord
	except ImportError as exc:
		raise RuntimeError("discord.py n'est pas installe. Lance: pip install -r requirements.txt") from exc

	intents = discord.Intents.default()
	intents.message_content = True
	client = discord.Client(intents=intents)

	@client.event
	async def on_ready() -> None:
		if client.user:
			LOGGER.info("Discord connecte en tant que %s", client.user)

	@client.event
	async def on_message(message: discord.Message) -> None:
		if message.author.bot:
			return

		content = message.content.strip()
		if not content:
			return

		# Repond si le message commence par le prefix, ex: !gym bonjour
		if content.lower().startswith(prefix.lower()):
			user_text = content[len(prefix):].strip()
			if not user_text:
				await message.channel.send(
					"Ecris ta question apres le prefix (ex: !gym horaires yoga demain) "
					"ou tape !gym guide pour voir toutes les commandes utiles."
				)
				return
			response = chatbot.process_message(str(message.author.id), user_text)
			await message.channel.send(response)
			return

		# Reponse aussi en message prive (DM), sans prefix.
		if isinstance(message.channel, discord.DMChannel):
			response = chatbot.process_message(str(message.author.id), content)
			await message.channel.send(response)
			return

		# Traite aussi les reponses courtes contextuelles (ex: "matin", "midi", "soir", "oui", "non")
		# sans prefix dans les canaux publics, pour continuer une conversation
		contextual_keywords = {
			"matin", "midi", "soir", "oui", "non", "yes", "no",
			"cours", "yoga", "crossfit", "pilates", "cardio", "musculation", "zumba",
			"coach", "entraineur", "prof",
			"abonnement", "prix", "forfait", "mensuel", "trimestriel", "annuel",
			"lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
			"aujourd'hui", "demain", "aujourd hui", "demain",
		}
		words = content.lower().split()
		if len(words) <= 2 and any(w in contextual_keywords for w in words):
			response = chatbot.process_message(str(message.author.id), content)
			await message.channel.send(response)

	client.run(token)


def run_console(chatbot: GymChatbot) -> None:
	"""Lance une boucle texte locale pour tester rapidement le bot."""
	user_id = "local_user"

	print("Chatbot salle de sport pret. Tape 'quit' pour quitter.")
	print("Exemples: 'horaires yoga demain', 'je veux reserver crossfit a 19h'.")

	while True:
		try:
			user_message = input("Vous: ").strip()
		except (EOFError, KeyboardInterrupt):
			print("\nArret du chatbot.")
			break

		if not user_message:
			continue
		if user_message.lower() in {"quit", "exit", "q"}:
			print("A bientot.")
			break

		bot_response = chatbot.process_message(user_id=user_id, message=user_message)
		print(f"Bot: {bot_response}")


async def run_handler_demo(chatbot: GymChatbot, message: str, user_id: str = "demo_user") -> None:
	"""Teste le flux asynchrone d'un handler sans SDK externe."""
	handler = BasePlatformHandler(chatbot=chatbot)
	await handler.handle_message(user_id=user_id, message=message)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
	"""Parse les arguments de lancement."""
	parser = argparse.ArgumentParser(description="Lance le chatbot salle de sport.")
	parser.add_argument(
		"--mode",
		choices=["console", "handler-demo", "discord"],
		default="console",
		help="Mode d'execution: console interactive, test handler asynchrone, ou Discord.",
	)
	parser.add_argument(
		"--message",
		default="bonjour",
		help="Message a traiter en mode handler-demo.",
	)
	parser.add_argument(
		"--user-id",
		default="demo_user",
		help="Identifiant utilisateur utilise en mode handler-demo.",
	)
	parser.add_argument(
		"--verbose",
		action="store_true",
		help="Active les logs debug.",
	)
	parser.add_argument(
		"--discord-prefix",
		default=os.getenv("DISCORD_PREFIX", "!gym"),
		help="Prefix de commande Discord (defaut: !gym).",
	)
	return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> None:
	"""Fonction principale."""
	load_dotenv()
	args = parse_args(argv)
	setup_logging(verbose=args.verbose)
	chatbot, _gym_api = build_app()

	if args.mode == "console":
		run_console(chatbot)
		return

	if args.mode == "handler-demo":
		asyncio.run(run_handler_demo(chatbot=chatbot, message=args.message, user_id=args.user_id))
		return

	if args.mode == "discord":
		token = os.getenv("DISCORD_TOKEN", "").strip()
		if not token:
			raise ValueError("DISCORD_TOKEN manquant. Ajoute-le dans .env")
		run_discord_bot(chatbot=chatbot, token=token, prefix=args.discord_prefix)
		return

	raise ValueError(f"Mode non supporte: {args.mode}")


if __name__ == "__main__":
	main()

