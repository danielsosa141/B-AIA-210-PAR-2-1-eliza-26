"""Configuration centralisee de l'application chatbot."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from functools import lru_cache

from dotenv import load_dotenv


load_dotenv()


def _to_bool(value: str | None, default: bool = False) -> bool:
	"""Convertit une variable d'environnement vers un booleen."""
	if value is None:
		return default
	return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AppConfig:
	"""Parametres de configuration de l'application."""

	environment: str = "development"
	debug: bool = False
	log_level: str = "INFO"

	# Database
	database_url: str = "sqlite:///chatbot.db"

	# API metier
	gym_api_base_url: str = ""
	gym_api_key: str = ""

	# Integrations plateformes
	discord_token: str = ""
	telegram_token: str = ""
	slack_bot_token: str = ""
	teams_webhook_url: str = ""

	@classmethod
	def from_env(cls) -> "AppConfig":
		"""Construit la configuration depuis les variables d'environnement."""
		return cls(
			environment=os.getenv("ENVIRONMENT", "development"),
			debug=_to_bool(os.getenv("DEBUG"), default=False),
			log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
			database_url=os.getenv("DATABASE_URL", "sqlite:///chatbot.db"),
			gym_api_base_url=os.getenv("GYM_API_BASE_URL", ""),
			gym_api_key=os.getenv("GYM_API_KEY", ""),
			discord_token=os.getenv("DISCORD_TOKEN", ""),
			telegram_token=os.getenv("TELEGRAM_TOKEN", ""),
			slack_bot_token=os.getenv("SLACK_BOT_TOKEN", ""),
			teams_webhook_url=os.getenv("TEAMS_WEBHOOK_URL", ""),
		)

	def to_dict(self) -> dict[str, object]:
		"""Retourne la configuration sous forme de dictionnaire."""
		return asdict(self)


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
	"""Retourne une instance memoisee de la configuration."""
	return AppConfig.from_env()

