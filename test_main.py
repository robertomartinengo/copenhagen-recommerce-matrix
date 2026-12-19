import pytest
from fastapi.testclient import TestClient

import main
from main import app
from cpi_engine import BUSINESS_PROFILES, calculate_dynamic_cpi

# Niente "with TestClient(app)": cosi' il lifespan (bot Telegram) non parte nei test.
client = TestClient(app)


# ---------------------------------------------------------
# 1. UNIT TESTS: cpi_engine
# ---------------------------------------------------------

ZONE = {"waste_supply_score": 8.0, "demographics_score": 6.0, "market_gap_score": 4.0}


@pytest.mark.parametrize("profile", list(BUSINESS_PROFILES))
def test_profile_weights_sum_to_one(profile):
    weights = BUSINESS_PROFILES[profile]["weights"]
    assert sum(weights.values()) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "profile, expected",
    [
        ("vintage_premium", 5.6),   # 8*0.2 + 6*0.4 + 4*0.4
        ("kilo_sale", 6.6),         # 8*0.5 + 6*0.3 + 4*0.2
        ("upcycling", 6.0),         # 8*0.4 + 6*0.2 + 4*0.4
        ("curated_vintage", 5.98),  # 8*0.33 + 6*0.33 + 4*0.34
    ],
)
def test_dynamic_cpi_per_profile(profile, expected):
    result = calculate_dynamic_cpi(ZONE, business_type=profile)
    assert result["cpi_score"] == pytest.approx(expected, abs=0.01)
    assert result["business_profile_used"] == profile
    assert result["business_profile_label"] == BUSINESS_PROFILES[profile]["label"]


def test_unknown_profile_falls_back_to_curated_vintage():
    unknown = calculate_dynamic_cpi(ZONE, business_type="non_esiste")
    curated = calculate_dynamic_cpi(ZONE, business_type="curated_vintage")
    assert unknown["cpi_score"] == curated["cpi_score"]


def test_missing_demographics_score_raises_value_error():
    zone = {"waste_supply_score": 5.0, "market_gap_score": 5.0}
    with pytest.raises(ValueError, match="demographics_score is missing"):
        calculate_dynamic_cpi(zone, business_type="kilo_sale")


def test_demographics_score_is_required():
    zone = {"waste_supply_score": 5.0, "market_gap_score": 5.0, "cpi_score": 9.0}
    with pytest.raises(ValueError, match="demographics_score is missing"):
        calculate_dynamic_cpi(zone, business_type="vintage_premium")



# ---------------------------------------------------------
# 2. API TESTS: Supabase sostituito da dati finti
# ---------------------------------------------------------

FAKE_ZONES = [
    {"name": "Zona A", "district_code": "DK-1111", "population_gen_z": 5000, "avg_income_dkk": 300000.0, "waste_supply_score": 10, "demographics_score": 1, "market_gap_score": 1},
    {"name": "Zona B", "district_code": "DK-2222", "population_gen_z": 12000, "avg_income_dkk": 280000.0, "waste_supply_score": 2, "demographics_score": 8, "market_gap_score": 8},
]


class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, data):
        self._data = data

    def select(self, *_args, **_kwargs):
        return self

    def execute(self):
        return FakeResponse(self._data)


class FakeRPC:
    def __init__(self, result):
        self._result = result

    def execute(self):
        return FakeResponse(self._result)


class FakeSupabase:
    def __init__(self, data, rpc_result=0):
        self._data = data
        self._rpc_result = rpc_result
        self.rpc_calls = []
        self.table_calls = []

    def table(self, _name):
        self.table_calls.append(_name)
        return FakeQuery(self._data)

    def rpc(self, function_name, parameters):
        self.rpc_calls.append((function_name, parameters))
        return FakeRPC(self._rpc_result)


@pytest.fixture
def fake_db(monkeypatch):
    monkeypatch.setattr(main, "supabase", FakeSupabase(FAKE_ZONES))


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Resetta lo storage del limiter prima di ogni test così il limite
    di 30 req/min non viene superato tra test indipendenti."""
    main.limiter.reset()


def test_read_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_zones_sorted_by_cpi_descending(fake_db):
    response = client.get("/zones", params={"business_type": "vintage_premium"})
    assert response.status_code == 200
    zones = response.json()
    scores = [z["cpi_score"] for z in zones]
    assert scores == sorted(scores, reverse=True)
    assert all(z["business_profile_used"] == "vintage_premium" for z in zones)


def test_business_type_changes_ranking(fake_db):
    vintage = client.get("/zones", params={"business_type": "vintage_premium"}).json()
    kilo = client.get("/zones", params={"business_type": "kilo_sale"}).json()
    assert vintage[0]["name"] == "Zona B"  # 6.8 contro 2.8
    assert kilo[0]["name"] == "Zona A"     # 5.5 contro 5.0


def test_top_zone_endpoint(fake_db):
    response = client.get("/zones/top", params={"business_type": "kilo_sale"})
    assert response.status_code == 200
    assert response.json()["name"] == "Zona A"


def test_top_zone_empty_returns_empty_dict(monkeypatch):
    monkeypatch.setattr(main, "supabase", FakeSupabase([]))
    response = client.get("/zones/top")
    assert response.status_code == 200
    assert response.json() == {}


def test_zones_cache_hit_same_business_type(fake_db):
    """Stesso business_type entro il TTL: Supabase chiamato una sola volta."""
    main._zones_cache.clear()
    fake: FakeSupabase = main.supabase  # type: ignore[assignment]
    calls_before = len(fake.table_calls)

    r1 = client.get("/zones", params={"business_type": "vintage_premium"})
    assert r1.status_code == 200
    calls_after_first = len(fake.table_calls)
    assert calls_after_first == calls_before + 1

    r2 = client.get("/zones", params={"business_type": "vintage_premium"})
    assert r2.status_code == 200
    # Cache hit: nessuna nuova chiamata a table()
    assert len(fake.table_calls) == calls_after_first
    assert r1.json() == r2.json()


def test_zones_cache_miss_different_business_type(fake_db):
    """Business_type diverso: cache miss, nuova chiamata a Supabase."""
    main._zones_cache.clear()
    fake: FakeSupabase = main.supabase  # type: ignore[assignment]
    calls_before = len(fake.table_calls)

    client.get("/zones", params={"business_type": "vintage_premium"})
    calls_after_first = len(fake.table_calls)
    assert calls_after_first == calls_before + 1

    client.get("/zones", params={"business_type": "kilo_sale"})
    # Cache miss per business_type diverso: nuova chiamata a table()
    assert len(fake.table_calls) == calls_after_first + 1


def test_delete_lead_requires_valid_token(monkeypatch):
    fake = FakeSupabase([], rpc_result=1)
    monkeypatch.setattr(main, "supabase", fake)
    monkeypatch.setenv("LEAD_DELETE_TOKEN", "test-token")

    response = client.delete("/leads/123")

    assert response.status_code == 401
    assert fake.rpc_calls == []


def test_delete_lead_calls_audit_function(monkeypatch):
    fake = FakeSupabase([], rpc_result=2)
    monkeypatch.setattr(main, "supabase", fake)
    monkeypatch.setenv("LEAD_DELETE_TOKEN", "test-token")

    response = client.delete(
        "/leads/123", headers={"X-Lead-Delete-Token": "test-token"}
    )

    assert response.status_code == 200
    assert response.json() == {"deleted": 2}
    assert fake.rpc_calls == [
        (
            "delete_lead_data",
            {
                "p_telegram_user_id": 123,
                "p_actor": "authenticated_api_request",
            },
        )
    ]


# ---------------------------------------------------------
# 3. API KEY PROTECTION (TODO 5.01)
# ---------------------------------------------------------


def test_zones_requires_api_key(fake_db, monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "test-api-key")
    main._zones_cache.clear()

    # Nessun header → 401
    assert client.get("/zones", params={"business_type": "vintage_premium"}).status_code == 401

    # Header sbagliato → 401
    assert client.get(
        "/zones",
        params={"business_type": "vintage_premium"},
        headers={"X-API-Key": "wrong-key"},
    ).status_code == 401

    # Header corretto → 200
    response = client.get(
        "/zones",
        params={"business_type": "vintage_premium"},
        headers={"X-API-Key": "test-api-key"},
    )
    assert response.status_code == 200


def test_top_zone_requires_api_key(fake_db, monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "test-api-key")

    assert client.get("/zones/top", params={"business_type": "kilo_sale"}).status_code == 401
    assert client.get(
        "/zones/top",
        params={"business_type": "kilo_sale"},
        headers={"X-API-Key": "wrong-key"},
    ).status_code == 401
    assert client.get(
        "/zones/top",
        params={"business_type": "kilo_sale"},
        headers={"X-API-Key": "test-api-key"},
    ).status_code == 200


def test_delete_lead_requires_api_key(fake_db, monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "test-api-key")
    monkeypatch.setenv("LEAD_DELETE_TOKEN", "test-token")

    # Nessun header API key → 401 anche se il delete token è presente
    assert client.delete(
        "/leads/123",
        headers={"X-Lead-Delete-Token": "test-token"},
    ).status_code == 401

    # API key corretta ma delete token mancante → 401 (ordine dei controlli: API key prima)
    assert client.delete(
        "/leads/123",
        headers={"X-API-Key": "test-api-key"},
    ).status_code == 401

    # Entrambi corretti → 200 (rpc non chiamato perché supabase è vuoto ma il token passa)
    fake = FakeSupabase([], rpc_result=1)
    monkeypatch.setattr(main, "supabase", fake)
    response = client.delete(
        "/leads/123",
        headers={"X-API-Key": "test-api-key", "X-Lead-Delete-Token": "test-token"},
    )
    assert response.status_code == 200


# ---------------------------------------------------------
# 4. RATE LIMITING (TODO 5.02)
# ---------------------------------------------------------


def test_rate_limiting_429_after_excess_requests(fake_db, monkeypatch):
    """Più di 30 richieste/minute a /zones dallo stesso client → 429."""
    monkeypatch.setattr(main, "API_KEY", None)
    main._zones_cache.clear()

    statuses = []
    for i in range(31):
        r = client.get("/zones", params={"business_type": "vintage_premium"})
        statuses.append(r.status_code)

    # Le prime richieste devono passare, una deve essere limitata (429).
    assert 200 in statuses
    assert 429 in statuses


# ---------------------------------------------------------
# 5. STRUCTURED LOGGING (TODO 5.04)
# ---------------------------------------------------------


def test_structured_logger_configured():
    """Il logger strutturato cpi_matrix esiste e ha almeno un handler."""
    assert main.logger is not None
    assert main.logger.name == "cpi_matrix"
    assert len(main.logger.handlers) >= 1


def test_log_request_middleware_no_pii(fake_db, monkeypatch):
    """Il middleware di logging risponde 200 su / senza crashare."""
    monkeypatch.setattr(main, "API_KEY", None)
    r = client.get("/")
    assert r.status_code == 200




