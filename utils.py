"""Fonctions utilitaires pour le chatbot salle de sport."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from difflib import SequenceMatcher
from typing import Any, Iterable, Mapping, Optional


EMAIL_PATTERN = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
PHONE_PATTERN = re.compile(r"(?:(?:\+|00)33|0)\s*[1-9](?:[\s.-]*\d{2}){4}\b")
TIME_PATTERN = re.compile(r"\b(?:[01]?\d|2[0-3])(?:[:h][0-5]\d)?\b")


def clean_text(text: str) -> str:
	"""Nettoie un texte utilisateur en conservant les accents."""
	if not text:
		return ""

	cleaned = text.strip().lower()
	cleaned = re.sub(r"\s+", " ", cleaned)
	return cleaned


def normalize_for_matching(text: str) -> str:
	"""Normalise un texte pour comparaison floue (sans accents ni ponctuation)."""
	if not text:
		return ""

	normalized = unicodedata.normalize("NFD", text)
	normalized = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
	normalized = normalized.lower()
	normalized = re.sub(r"[^a-z0-9\s]", " ", normalized)
	normalized = re.sub(r"\s+", " ", normalized).strip()
	return normalized


def extract_email(text: str) -> Optional[str]:
	"""Extrait le premier email trouve dans un message."""
	match = EMAIL_PATTERN.search(text or "")
	return match.group(0) if match else None


def extract_phone(text: str) -> Optional[str]:
	"""Extrait un numero de telephone FR et le normalise."""
	match = PHONE_PATTERN.search(text or "")
	if not match:
		return None

	number = re.sub(r"\D", "", match.group(0))
	if number.startswith("0033"):
		number = "+33" + number[4:]
	elif number.startswith("33"):
		number = "+33" + number[2:]
	elif number.startswith("0"):
		number = "+33" + number[1:]
	elif not number.startswith("+33"):
		number = "+" + number

	return number


def extract_location(text: str) -> Optional[str]:
	"""Extrait une localisation simple apres un marqueur de lieu."""
	if not text:
		return None

	match = re.search(
		r"(?:\ba\b|\bau\b|\baux\b|\bchez\b|\bdans\b)\s+([a-zA-Z0-9\-\s']{2,60})",
		text,
		flags=re.IGNORECASE,
	)
	if not match:
		return None

	location = match.group(1).strip(" .,!?:;")
	return location if location else None


def extract_time_values(text: str) -> list[str]:
	"""Extrait les heures mentionnees (formats 18h, 18:30, 8)."""
	if not text:
		return []

	matches = TIME_PATTERN.findall(text)
	values: list[str] = []
	for value in matches:
		formatted = format_time(value)
		if formatted and formatted not in values:
			values.append(formatted)
	return values


def format_time(raw_time: str) -> Optional[str]:
	"""Convertit une heure utilisateur vers HH:MM."""
	if not raw_time:
		return None

	raw = raw_time.strip().lower().replace("h", ":")
	if ":" not in raw:
		raw = f"{raw}:00"

	try:
		hour_str, minute_str = raw.split(":", maxsplit=1)
		hour = int(hour_str)
		minute = int(minute_str)
		if hour < 0 or hour > 23 or minute < 0 or minute > 59:
			return None
		return f"{hour:02d}:{minute:02d}"
	except ValueError:
		return None


def format_date_fr(value: date | datetime | str) -> str:
	"""Formate une date en francais court (ex: lundi 13/04/2026)."""
	if isinstance(value, str):
		parsed = _parse_date_string(value)
		if parsed is None:
			return value
		value = parsed

	if isinstance(value, datetime):
		value = value.date()

	days = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
	day_name = days[value.weekday()]
	return f"{day_name} {value.strftime('%d/%m/%Y')}"


def format_booking_summary(booking: Mapping[str, Any]) -> str:
	"""Construit un resume lisible de reservation."""
	class_data = booking.get("class", {}) if isinstance(booking, Mapping) else {}
	class_name = class_data.get("name") or booking.get("course") or "Cours inconnu"
	day = class_data.get("day") or booking.get("day") or "jour non precise"
	start_time = class_data.get("start_time") or booking.get("time") or "heure non precise"
	coach = class_data.get("coach") or booking.get("coach")
	booking_id = booking.get("booking_id") or booking.get("id")

	parts = [f"Reservation: {class_name}", f"Quand: {day} a {start_time}"]
	if coach:
		parts.append(f"Coach: {coach}")
	if booking_id:
		parts.append(f"Reference: {booking_id}")
	return " | ".join(parts)


def text_similarity(text_a: str, text_b: str) -> float:
	"""Calcule une similarite simple entre 2 textes (0 a 1)."""
	a = normalize_for_matching(text_a)
	b = normalize_for_matching(text_b)
	if not a and not b:
		return 1.0
	if not a or not b:
		return 0.0
	return SequenceMatcher(None, a, b).ratio()


def best_fuzzy_match(query: str, candidates: Iterable[str], min_score: float = 0.60) -> Optional[str]:
	"""Retourne le meilleur candidat au-dessus d'un seuil de similarite."""
	best_value: Optional[str] = None
	best_score = 0.0

	for candidate in candidates:
		score = text_similarity(query, candidate)
		if score > best_score:
			best_score = score
			best_value = candidate

	if best_score < min_score:
		return None
	return best_value


def _parse_date_string(value: str) -> Optional[date]:
	"""Parse quelques formats de date frequents."""
	value = value.strip()
	for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
		try:
			return datetime.strptime(value, fmt).date()
		except ValueError:
			continue
	return None


__all__ = [
	"best_fuzzy_match",
	"clean_text",
	"extract_email",
	"extract_location",
	"extract_phone",
	"extract_time_values",
	"format_booking_summary",
	"format_date_fr",
	"format_time",
	"normalize_for_matching",
	"text_similarity",
]
