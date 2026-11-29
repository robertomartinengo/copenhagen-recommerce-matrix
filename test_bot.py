import asyncio
import threading
from pathlib import Path
from types import SimpleNamespace

from telegram.ext import CommandHandler

import bot
from pdf_generator import _sanitize_filename


class FakeQuery:
    def __init__(self, data, message=None):
        self.data = data
        self.message = message or FakeMessage()
        self.answered = False
        self.edited_text = None
        self.edited_markup = None

    async def answer(self):
        self.answered = True

    async def edit_message_text(self, text, **_kwargs):
        self.edited_text = text
        self.edited_markup = _kwargs.get("reply_markup")


class FakeMessage:
    def __init__(self, text=None):
        self.text = text
        self.replied_text = None

    async def reply_text(self, text, **_kwargs):
        self.replied_text = text

    async def reply_document(self, document, **_kwargs):
        self.replied_document = document


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def execute(self):
        return self


class FakeSupabase:
    def __init__(self, rpc_result=0):
        self._rpc_result = rpc_result
        self.rpc_calls = []

    def rpc(self, function_name, parameters):
        self.rpc_calls.append((function_name, parameters))
        return FakeResponse(self._rpc_result)


class FakeAsyncResponse:
    def __init__(self, json_data, status_code=200):
        self._json = json_data
        self.status_code = status_code

    def json(self):
        return self._json


def test_sanitize_filename_removes_path_separators():
    assert _sanitize_filename("Vesterbro / Kongens Enghave") == (
        "Vesterbro_Kongens_Enghave"
    )


def test_generate_executive_pdf_runs_outside_event_loop_thread(monkeypatch, tmp_path):
    event_loop_thread = threading.get_ident()
    worker_thread = None

    def fake_generate(zone_data, filename):
        nonlocal worker_thread
        worker_thread = threading.get_ident()
        output = tmp_path / "report.pdf"
        output.write_bytes(b"%PDF-1.4")
        return str(output)

    monkeypatch.setattr(bot, "generate_executive_pdf", fake_generate)

    result = asyncio.run(
        bot._generate_executive_pdf({"name": "Nørrebro"}, str(tmp_path / "report.pdf"))
    )

    assert result.endswith("report.pdf")
    assert worker_thread is not None
    assert worker_thread != event_loop_thread


def test_receive_email_refuses_to_store_without_consent(monkeypatch):
    messages = []

    class FakeMessage:
        text = "user@example.com"

        async def reply_text(self, text, **_kwargs):
            messages.append(text)

    rpc_called = False

    class FakeSupabase:
        def rpc(self, *_args, **_kwargs):
            nonlocal rpc_called
            rpc_called = True
            raise AssertionError("RPC must not be called without consent")

    update = SimpleNamespace(
        message=FakeMessage(),
        effective_user=SimpleNamespace(id=123, username="test_user"),
    )
    context = SimpleNamespace(
        user_data={
            "district": "Nørrebro",
            "b_type": "curated_vintage",
            "full_name": "Test User",
        }
    )

    monkeypatch.setattr(bot, "supabase", FakeSupabase())
    result = asyncio.run(bot.receive_email(update, context))

    assert result == bot.ConversationHandler.END
    assert not rpc_called
    assert "consenso" in messages[0].lower()


def test_conversation_handler_allows_start_during_flow():
    conv_handler = bot.build_conv_handler()

    fallback_commands = [
        cmd for h in conv_handler.fallbacks
        if isinstance(h, CommandHandler)
        for cmd in h.commands
    ]

    assert "start" in fallback_commands, (
        "/start must be available as a fallback during an open conversation"
    )
    assert conv_handler.conversation_timeout is not None, (
        "conversation_timeout must be set to recover stuck conversations"
    )
    assert conv_handler.conversation_timeout > 0


# ---------------------------------------------------------
# Bot handler tests: callbacks (no external API calls)
# ---------------------------------------------------------

def test_handle_callback_menu_shows_welcome(monkeypatch):
    query = FakeQuery("menu")
    update = SimpleNamespace(
        callback_query=query,
        effective_user=SimpleNamespace(id=123, username="u"),
    )
    context = SimpleNamespace(user_data={})

    result = asyncio.run(bot.handle_callback(update, context))

    assert query.answered is True
    assert "Copenhagen Re-Commerce Matrix Bot" in query.edited_text
    assert result == bot.ConversationHandler.END


def test_handle_callback_top_zone_shows_business_profiles(monkeypatch):
    query = FakeQuery("top_zone")
    update = SimpleNamespace(
        callback_query=query,
        effective_user=SimpleNamespace(id=123, username="u"),
    )
    context = SimpleNamespace(user_data={})

    result = asyncio.run(bot.handle_callback(update, context))

    assert query.answered is True
    assert "Seleziona il tuo Modello di Business" in query.edited_text
    assert result == bot.ConversationHandler.END


def test_handle_callback_consent_accept_stores_consent(monkeypatch):
    message = FakeMessage()
    query = FakeQuery("consent:accept", message=message)
    update = SimpleNamespace(
        callback_query=query,
        effective_user=SimpleNamespace(id=123, username="u"),
    )
    context = SimpleNamespace(user_data={"district": "Nørrebro", "b_type": "kilo_sale"})

    result = asyncio.run(bot.handle_callback(update, context))

    assert query.answered is True
    assert context.user_data["consent_version"] == bot.CONSENT_VERSION
    assert context.user_data["consent_at"] is not None
    assert context.user_data["privacy_notice_url"] == bot.PRIVACY_NOTICE_URL
    assert "Nome e Cognome" in message.replied_text
    assert result == bot.WAITING_NAME


def test_handle_callback_consent_decline_clears_consent(monkeypatch):
    message = FakeMessage()
    query = FakeQuery("consent:decline", message=message)
    update = SimpleNamespace(
        callback_query=query,
        effective_user=SimpleNamespace(id=123, username="u"),
    )
    context = SimpleNamespace(
        user_data={
            "district": "Nørrebro",
            "b_type": "kilo_sale",
            "consent_version": "v1",
            "consent_at": "2026-01-01",
            "privacy_notice_url": "https://example.com/privacy",
        }
    )

    result = asyncio.run(bot.handle_callback(update, context))

    assert query.answered is True
    assert "consent_version" not in context.user_data
    assert "consent_at" not in context.user_data
    assert "privacy_notice_url" not in context.user_data
    assert "Nessun dato personale" in message.replied_text
    assert result == bot.ConversationHandler.END


# ---------------------------------------------------------
# Bot handler tests: email validation (valid + consent)
# ---------------------------------------------------------

def test_receive_email_valid_with_consent_saves_lead_and_pdf(monkeypatch, tmp_path):
    fake_supabase = FakeSupabase(rpc_result=1)
    monkeypatch.setattr(bot, "supabase", fake_supabase)

    captured_zone = {}

    async def fake_fetch(client, url):
        captured_zone["url"] = url
        return FakeAsyncResponse(
            [
                {
                    "name": "Nørrebro",
                    "cpi_score": 8.1,
                    "business_profile_label": "Kilo Sale",
                    "population_gen_z": 14200,
                    "avg_income_dkk": 290000,
                }
            ]
        )

    monkeypatch.setattr(bot, "_fetch_with_retry", fake_fetch)

    pdf_created = {}

    async def fake_generate_pdf(zone_data, filename):
        captured_zone["zone_data"] = zone_data
        Path(filename).write_bytes(b"%PDF-1.4 fake")
        pdf_created["done"] = True
        return filename

    monkeypatch.setattr(bot, "_generate_executive_pdf", fake_generate_pdf)

    message = FakeMessage(text="utente@azienda.com")
    update = SimpleNamespace(
        message=message,
        effective_user=SimpleNamespace(id=42, username="test_user"),
    )
    context = SimpleNamespace(
        user_data={
            "district": "Nørrebro",
            "b_type": "kilo_sale",
            "full_name": "Test User",
            "consent_version": bot.CONSENT_VERSION,
            "consent_at": "2026-01-01T00:00:00+00:00",
            "privacy_notice_url": bot.PRIVACY_NOTICE_URL,
            "email": None,
        }
    )

    result = asyncio.run(bot.receive_email(update, context))

    assert result == bot.ConversationHandler.END
    assert context.user_data["email"] == "utente@azienda.com"
    assert fake_supabase.rpc_calls == [
        (
            "insert_lead_with_consent",
            {
                "p_telegram_user_id": 42,
                "p_telegram_username": "test_user",
                "p_full_name": "Test User",
                "p_email": "utente@azienda.com",
                "p_business_type": "kilo_sale",
                "p_interested_district": "Nørrebro",
                "p_consent_version": bot.CONSENT_VERSION,
                "p_consent_at": "2026-01-01T00:00:00+00:00",
                "p_privacy_notice_url": bot.PRIVACY_NOTICE_URL,
                "p_actor": "telegram_bot",
            },
        )
    ]
    assert pdf_created.get("done") is True
    assert "Dati registrati" in message.replied_text


# ---------------------------------------------------------
# Bot handler tests: filename safety (extra cases)
# ---------------------------------------------------------

def test_sanitize_filename_various_unsafe_chars():
    assert _sanitize_filename("Vesterbro / Kongens Enghave") == "Vesterbro_Kongens_Enghave"
    assert _sanitize_filename("Nørrebro: Østerbro*") == "Nørrebro_Østerbro"
    assert _sanitize_filename("  Ærø  ") == "Ærø"
    assert _sanitize_filename("a<b>c|d?e*f") == "a_b_c_d_e_f"
    assert _sanitize_filename("") == "report"
    assert _sanitize_filename("   ") == "report"
