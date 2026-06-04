"""Tests de non-regression pour les boucles conversationnelles du chatbot."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from chatbot_core import GymChatbot


def test_coach_booking_happy_path_yes_then_day() -> None:
    """Le flux coach doit progresser jusqu'a la confirmation, sans boucle."""
    bot = GymChatbot()
    user_id = "test_coach_happy"

    response_1 = bot.process_message(user_id, "coach")
    assert "discipline" in response_1.lower()

    response_2 = bot.process_message(user_id, "yoga")
    assert "disponibilites coach" in response_2.lower()

    response_3 = bot.process_message(user_id, "oui")
    assert "dis-moi le jour" in response_3.lower() or "dis-moi le jour" in response_3.lower().replace("dis-moi", "dis-moi")

    response_4 = bot.process_message(user_id, "lundi")
    assert "reservation coach confirmee" in response_4.lower()


def test_coach_booking_can_be_cancelled() -> None:
    """Le flux coach doit accepter un refus et nettoyer le contexte."""
    bot = GymChatbot()
    user_id = "test_coach_cancel"

    bot.process_message(user_id, "coach")
    bot.process_message(user_id, "yoga")
    response = bot.process_message(user_id, "non")

    assert "je n'ai rien reserve" in response.lower()


def test_loop_guard_breaks_repeated_unknown_answers() -> None:
    """Si le bot repete une reponse inconnue, il doit proposer une sortie de boucle."""
    bot = GymChatbot()
    user_id = "test_loop_unknown"

    response_1 = bot.process_message(user_id, "???")
    response_2 = bot.process_message(user_id, "hein")

    assert "je n'ai pas compris" in response_1.lower()
    assert "je bloque sur ce fil" in response_2.lower()


def test_loop_guard_breaks_repeated_coach_prompt() -> None:
    """Dans un flux coach confus, le bot doit eviter les repetitions infinies."""
    bot = GymChatbot()
    user_id = "test_loop_coach"

    bot.process_message(user_id, "coach")
    bot.process_message(user_id, "yoga")
    bot.process_message(user_id, "oui")
    response_1 = bot.process_message(user_id, "quoi")
    response_2 = bot.process_message(user_id, "encore")

    assert "je n'ai pas compris" in response_1.lower()
    assert "je bloque sur ce fil" in response_2.lower()


def test_membership_flow_does_not_repeat_same_message_forever() -> None:
    """Le flux abonnement doit changer de message et sortir de la boucle en cas de repetition."""
    bot = GymChatbot()
    user_id = "test_loop_membership"

    response_1 = bot.process_message(user_id, "abonnement")
    response_2 = bot.process_message(user_id, "oui")
    response_3 = bot.process_message(user_id, "oui")

    assert "forfaits" in response_1.lower()
    assert "mensuel" in response_2.lower()
    assert response_3 != response_2
