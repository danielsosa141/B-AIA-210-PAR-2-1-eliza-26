"""Gestionnaires de messages pour le chatbot salle de sport."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from chatbot_core import GymChatbot


class MessageHandler(ABC):
	"""Classe de base pour tous les gestionnaires de messages."""

	def __init__(self, chatbot: GymChatbot) -> None:
		self.chatbot = chatbot

	@abstractmethod
	async def send_message(self, user_id: str, message: str) -> None:
		"""Envoie un message vers l'utilisateur."""

	@abstractmethod
	async def handle_message(self, user_id: str, message: str) -> None:
		"""Traite un message entrant et renvoie une reponse."""


class BasePlatformHandler(MessageHandler):
	"""Handler generique avec fallback console."""

	platform_name = "platform"

	def __init__(self, chatbot: GymChatbot, client: Optional[Any] = None) -> None:
		super().__init__(chatbot)
		self.client = client

	async def send_message(self, user_id: str, message: str) -> None:
		"""Fallback simple si aucun SDK n'est branche."""
		print(f"[{self.platform_name}] -> {user_id}: {message}")

	async def handle_message(self, user_id: str, message: str) -> None:
		"""Passe le message au coeur du chatbot puis envoie la reponse."""
		response = self.chatbot.process_message(user_id, message)
		await self.send_message(user_id, response)


class DiscordHandler(BasePlatformHandler):
	"""Gestionnaire pour Discord."""

	platform_name = "discord"

	async def send_message(self, user_id: str, message: str) -> None:
		"""Envoie un message via Discord si le client est disponible."""
		if self.client is None:
			await super().send_message(user_id, message)
			return

		try:
			user = await self.client.fetch_user(int(user_id))
			await user.send(message)
		except Exception:
			await super().send_message(user_id, message)


class TelegramHandler(BasePlatformHandler):
	"""Gestionnaire pour Telegram."""

	platform_name = "telegram"

	async def send_message(self, user_id: str, message: str) -> None:
		"""Envoie un message via Telegram si le bot est disponible."""
		if self.client is None:
			await super().send_message(user_id, message)
			return

		try:
			await self.client.send_message(chat_id=int(user_id), text=message)
		except Exception:
			await super().send_message(user_id, message)


class SlackHandler(BasePlatformHandler):
	"""Gestionnaire pour Slack."""

	platform_name = "slack"

	async def send_message(self, user_id: str, message: str) -> None:
		"""Envoie un message via Slack si le client est disponible."""
		if self.client is None:
			await super().send_message(user_id, message)
			return

		try:
			await self.client.chat_postMessage(channel=user_id, text=message)
		except Exception:
			await super().send_message(user_id, message)


class TeamsHandler(BasePlatformHandler):
	"""Gestionnaire pour Microsoft Teams."""

	platform_name = "teams"

	async def send_message(self, user_id: str, message: str) -> None:
		"""Envoie un message via Teams si le connecteur est disponible."""
		if self.client is None:
			await super().send_message(user_id, message)
			return

		try:
			if hasattr(self.client, "send_message"):
				await self.client.send_message(user_id=user_id, message=message)
			elif hasattr(self.client, "post_message"):
				await self.client.post_message(user_id=user_id, message=message)
			else:
				await super().send_message(user_id, message)
		except Exception:
			await super().send_message(user_id, message)

