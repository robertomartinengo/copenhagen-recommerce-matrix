import hmac
import json
import logging
import os
import asyncio
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from supabase import create_client
from dotenv import load_dotenv

# Rate limiting pubblico (TODO 5.02): slowapi, in-memory storage, zero budget.
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from cpi_engine import calculate_dynamic_cpi
from schemas import ZoneOut
from bot import start_telegram_bot, stop_telegram_bot

load_dotenv(override=True)

# Riferimento al task del bot Telegram per evitare avvii duplicati
# (es. reload in sviluppo) e per lo shutdown pulito.
_bot_task: asyncio.Task | None = None


# ---------------------------------------------------------------------------
# In-process TTL cache (stdlib only, zero budget). Usata per l'endpoint
# /zones: stesso business_type entro il TTL restituisce il risultato in
# cache senza rieseguire la query a Supabase né il ricalcolo del CPI.
# TODO 5.03: in-process TTL cache per /zones per business_type.
# ---------------------------------------------------------------------------
class TTLCache:
    """Cache in-process con time-to-live, thread-safe."""

    def __init__(self, ttl_seconds: int = 60):
        self._ttl = timedelta(seconds=ttl_seconds)
        self._store: dict[str, tuple[datetime, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expiry, value = entry
            if datetime.now() > expiry:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (datetime.now() + self._ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


# Cache per l'endpoint /zones: chiave "<endpoint>:<business_type>", TTL 60 s.
_zones_cache = TTLCache(ttl_seconds=60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _bot_task
    # Ferma eventuali task precedenti (es. reload in sviluppo)
    if _bot_task is not None and not _bot_task.done():
        _bot_task.cancel()
        try:
            await _bot_task
        except asyncio.CancelledError:
            pass
    # Avvia il bot Telegram in background all'avvio del server
    _bot_task = asyncio.create_task(start_telegram_bot())
    try:
        yield
    finally:
        # Shutdown pulito del bot
        if _bot_task is not None and not _bot_task.done():
            _bot_task.cancel()
            try:
                await _bot_task
            except asyncio.CancelledError:
                pass
        await stop_telegram_bot()
        _bot_task = None


app = FastAPI(
    title="Copenhagen Re-Commerce Matrix API",
    description="API per il calcolo del potenziale di re-commerce nei distretti di Copenhagen.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting pubblico (TODO 5.02): chiave = IP remoto, limite 30 req/min su /zones.
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None

# Chiave condivisa tra dashboard, bot e API (TODO 5.01).
# Letta solo dall'ambiente; mai stampata nei log né committata.
API_KEY = os.getenv("API_KEY")


# ---------------------------------------------------------------------------
# Structured logging (TODO 5.04): output JSON, senza PII.
# Logga method, path (senza query string), status_code e durata per ogni
# richiesta HTTP. Non logga mai parametri di query, body, header di
# autenticazione o dati personali (nomi, email, telegram_user_id, indirizzi).
# ---------------------------------------------------------------------------
class _JsonFormatter(logging.Formatter):
    """Formatter JSON che include i campi `extra` passati al logger."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key in ("method", "path", "status_code", "duration_ms"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, ensure_ascii=False)


_logger = logging.getLogger("cpi_matrix")
_logger.setLevel(logging.INFO)
_handler = logging.StreamHandler()
_handler.setFormatter(_JsonFormatter())
_logger.addHandler(_handler)
_logger.propagate = False

logger = _logger


@app.middleware("http")
async def _log_request(request: Request, call_next):
    """Middleware di logging strutturato: logga ogni richiesta senza PII.

    Il path della query string viene scartato per evitare di registrare
    dati personali (es. email, telegram_user_id, district).
    """
    start = time.time()
    response = await call_next(request)
    duration_ms = int((time.time() - start) * 1000)
    logger.info(
        "request_handled",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Verifica la chiave API condivisa (TODO 5.01).

    Se API_KEY non è configurata (sviluppo locale), il controllo è saltato.
    In produzione deve essere impostata e inviata come header X-API-Key.
    """
    if API_KEY is None:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.get("/")
def read_root():
    return {"status": "online", "message": "Copenhagen Re-Commerce Matrix API is running."}


@app.delete("/leads/{telegram_user_id}")
@limiter.limit("5/minute")
def delete_lead(
    request: Request,
    telegram_user_id: int,
    x_lead_delete_token: str | None = Header(default=None),
    _: str | None = Depends(verify_api_key),
):
    """Delete all lead data for a Telegram user after an authenticated request."""
    configured_token = os.getenv("LEAD_DELETE_TOKEN")
    if not configured_token:
        raise HTTPException(status_code=503, detail="Lead deletion is not configured")
    if not x_lead_delete_token or not hmac.compare_digest(
        x_lead_delete_token, configured_token
    ):
        raise HTTPException(status_code=401, detail="Invalid deletion token")

    if supabase is None:
        raise HTTPException(status_code=503, detail="Database is not configured")

    try:
        response = supabase.rpc(
            "delete_lead_data",
            {
                "p_telegram_user_id": telegram_user_id,
                "p_actor": "authenticated_api_request",
            },
        ).execute()
    except Exception:
        raise HTTPException(status_code=500, detail="Lead deletion failed")

    deleted = getattr(response, "data", 0) or 0
    if isinstance(deleted, list):
        deleted = deleted[0] if deleted else 0
    return {"deleted": int(deleted)}


@app.get("/zones", response_model=list[ZoneOut])
@app.get("/zones", response_model=list[ZoneOut])
@limiter.limit("30/minute")
def get_zones(
    request: Request,
    business_type: str = "curated_vintage",
    _: str | None = Depends(verify_api_key),
):
    # Cache hit: restituisce il risultato già calcolato entro il TTL.
    cache_key = f"zones:{business_type}"
    cached = _zones_cache.get(cache_key)
    if cached is not None:
        return cached

    # Cache miss: recupera i dati da Supabase e ricalcola il CPI.
    response = supabase.table("copenhagen_zones").select("*").execute()
    zones = response.data

    updated_zones = [
        {**z, **calculate_dynamic_cpi(z, business_type=business_type)}
        for z in zones
    ]

    updated_zones.sort(key=lambda x: float(x.get("cpi_score", 0)), reverse=True)

    # Memorizza in cache per le richieste successive entro il TTL.
    _zones_cache.set(cache_key, updated_zones)
    return updated_zones

@app.get("/zones/top")
@app.get("/zones/top")
@limiter.limit("30/minute")
def get_top_zone(
    request: Request,
    business_type: str = "curated_vintage",
    _: str | None = Depends(verify_api_key),
):
    zones = get_zones(request, business_type=business_type)
    return zones[0] if zones else {}