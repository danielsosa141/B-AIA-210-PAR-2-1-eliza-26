"""Modele de donnees pour le chatbot salle de sport."""

from __future__ import annotations

import os
from hashlib import md5
from contextlib import contextmanager
from datetime import datetime
from typing import Generator

from sqlalchemy import (
	Boolean,
	Column,
	DateTime,
	Float,
	ForeignKey,
	Integer,
	String,
	Text,
	create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker


Base = declarative_base()


def _default_database_url() -> str:
	"""Retourne l'URL de base de donnees depuis l'environnement."""
	return os.getenv("DATABASE_URL", "sqlite:///chatbot.db")


DATABASE_URL = _default_database_url()
ENGINE = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False)


class User(Base):
	"""Profil utilisateur."""

	__tablename__ = "users"

	id = Column(String(64), primary_key=True)
	username = Column(String(100), nullable=False)
	email = Column(String(120), unique=True, nullable=True)
	phone = Column(String(30), nullable=True)
	is_active = Column(Boolean, default=True, nullable=False)
	created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
	updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

	memberships = relationship("Membership", back_populates="user", cascade="all, delete-orphan")
	bookings = relationship("Booking", back_populates="user", cascade="all, delete-orphan")
	preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
	conversations = relationship("ConversationHistory", back_populates="user", cascade="all, delete-orphan")


class Coach(Base):
	"""Coach de la salle."""

	__tablename__ = "coaches"

	id = Column(String(64), primary_key=True)
	name = Column(String(120), nullable=False)
	specialty = Column(String(120), nullable=True)
	bio = Column(Text, nullable=True)
	is_active = Column(Boolean, default=True, nullable=False)

	sessions = relationship("ClassSession", back_populates="coach")


class ClassSession(Base):
	"""Cours collectif ou seance planifiee."""

	__tablename__ = "class_sessions"

	id = Column(String(64), primary_key=True)
	title = Column(String(120), nullable=False)
	description = Column(Text, nullable=True)
	category = Column(String(80), nullable=True)
	day = Column(String(20), nullable=False)
	start_time = Column(String(20), nullable=False)
	duration_minutes = Column(Integer, nullable=False)
	capacity = Column(Integer, nullable=False, default=10)
	spots_left = Column(Integer, nullable=False, default=10)
	room = Column(String(80), nullable=True)
	coach_id = Column(String(64), ForeignKey("coaches.id"), nullable=True)
	created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

	coach = relationship("Coach", back_populates="sessions")
	bookings = relationship("Booking", back_populates="class_session", cascade="all, delete-orphan")


class Membership(Base):
	"""Abonnement d'un utilisateur."""

	__tablename__ = "memberships"

	id = Column(String(64), primary_key=True)
	user_id = Column(String(64), ForeignKey("users.id"), nullable=False)
	plan_name = Column(String(80), nullable=False)
	status = Column(String(30), nullable=False, default="active")
	price = Column(Float, nullable=False)
	starts_at = Column(DateTime, nullable=False)
	ends_at = Column(DateTime, nullable=False)
	auto_renew = Column(Boolean, default=False, nullable=False)
	created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

	user = relationship("User", back_populates="memberships")


class Booking(Base):
	"""Reservation de cours."""

	__tablename__ = "bookings"

	id = Column(String(64), primary_key=True)
	user_id = Column(String(64), ForeignKey("users.id"), nullable=False)
	class_session_id = Column(String(64), ForeignKey("class_sessions.id"), nullable=False)
	status = Column(String(30), nullable=False, default="confirmed")
	booked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
	notes = Column(Text, nullable=True)

	user = relationship("User", back_populates="bookings")
	class_session = relationship("ClassSession", back_populates="bookings")


class UserPreference(Base):
	"""Preferences de l'utilisateur pour la personnalisation."""

	__tablename__ = "user_preferences"

	id = Column(Integer, primary_key=True, autoincrement=True)
	user_id = Column(String(64), ForeignKey("users.id"), nullable=False, unique=True)
	preferred_categories = Column(Text, nullable=True)
	preferred_coaches = Column(Text, nullable=True)
	training_goal = Column(String(120), nullable=True)
	notifications_enabled = Column(Boolean, default=True, nullable=False)
	language = Column(String(10), default="fr", nullable=False)
	updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

	user = relationship("User", back_populates="preferences")


class PromoCode(Base):
	"""Codes promotionnels."""

	__tablename__ = "promo_codes"

	id = Column(String(64), primary_key=True)
	code = Column(String(50), unique=True, nullable=False)
	discount_percent = Column(Float, nullable=True)
	discount_amount = Column(Float, nullable=True)
	max_uses = Column(Integer, nullable=True)
	current_uses = Column(Integer, default=0, nullable=False)
	valid_from = Column(DateTime, nullable=False)
	valid_until = Column(DateTime, nullable=False)
	is_active = Column(Boolean, default=True, nullable=False)


class ConversationHistory(Base):
	"""Historique des echanges utilisateur/chatbot."""

	__tablename__ = "conversation_history"

	id = Column(Integer, primary_key=True, autoincrement=True)
	user_id = Column(String(64), ForeignKey("users.id"), nullable=False)
	user_message = Column(Text, nullable=False)
	bot_response = Column(Text, nullable=False)
	intent = Column(String(80), nullable=True)
	entities = Column(Text, nullable=True)
	created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

	user = relationship("User", back_populates="conversations")


def init_db() -> None:
	"""Cree toutes les tables si elles n'existent pas."""
	Base.metadata.create_all(bind=ENGINE)


def drop_db() -> None:
	"""Supprime toutes les tables (utile en test)."""
	Base.metadata.drop_all(bind=ENGINE)


def get_session():
	"""Retourne une session SQLAlchemy."""
	return SessionLocal()


@contextmanager
def session_scope() -> Generator:
	"""Fournit une transaction avec commit/rollback automatique."""
	session = SessionLocal()
	try:
		yield session
		session.commit()
	except Exception:
		session.rollback()
		raise
	finally:
		session.close()


def _fallback_username(user_id: str) -> str:
	"""Construit un pseudo lisible et stable quand aucun nom n'est fourni."""
	hash_part = md5(user_id.encode("utf-8")).hexdigest()[:8]
	return f"user_{hash_part}"


def get_or_create_user(user_id: str, username: str | None = None) -> User:
	"""Retourne un utilisateur existant ou le cree si absent."""
	with session_scope() as session:
		user = session.get(User, user_id)
		if user is not None:
			if username and user.username != username:
				user.username = username
				session.flush()
			return user

		new_user = User(
			id=user_id,
			username=username or _fallback_username(user_id),
			is_active=True,
		)
		session.add(new_user)
		session.flush()
		return new_user


def save_conversation_entry(
	user_id: str,
	user_message: str,
	bot_response: str,
	intent: str | None = None,
	entities: str | None = None,
) -> None:
	"""Enregistre un echange utilisateur/bot dans l'historique."""
	get_or_create_user(user_id=user_id)
	with session_scope() as session:
		entry = ConversationHistory(
			user_id=user_id,
			user_message=user_message,
			bot_response=bot_response,
			intent=intent,
			entities=entities,
		)
		session.add(entry)

