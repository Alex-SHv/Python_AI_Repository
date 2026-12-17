"""Внутренние токены: цены, лимиты, возврат при ошибке, журнал."""

import json
import threading
from datetime import datetime

import pytest
from sqlalchemy import create_engine, func
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from stock_server.admin.database import Base
from stock_server.admin.models import Experiment, TokenLedger
from stock_server.config import Settings
from stock_server.errors import TokenLimitExceededError, TokenRequestTooLargeError
from stock_server.services.token_budget import TokenBudget, subject_for

from helpers import LAST_DAY, RejectingProvider

NOON = datetime(2026, 12, 16, 12, 0, 0)


class FakeClock:
    def __init__(self, now: datetime = NOON) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def make_settings(**overrides) -> Settings:
    base = dict(
        data_source="synthetic",
        token_prices=(("Naive", 1), ("Chronos-Bolt", 5)),
        token_daily_limit=10,
        token_max_per_request=8,
        backtest_cuts=7,
    )
    base.update(overrides)
    return Settings(**base)


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'tokens.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db(session_factory):
    session = session_factory()
    yield session
    session.close()


def ledger(db):
    return [(r.tokens, r.status) for r in db.query(TokenLedger).order_by(TokenLedger.id)]


# ---------- цены ----------

def test_prices_per_model_and_backtest_multiplier():
    budget = TokenBudget(make_settings())
    assert budget.forecast_cost(["Naive"]) == 1
    assert budget.forecast_cost(["Naive", "Chronos-Bolt"]) == 6
    assert budget.backtest_cost(["Chronos-Bolt"]) == 35  # 5 токенов × 7 точек отсечения
    assert budget.forecast_cost([]) == 0


def test_unknown_model_uses_default_price_and_zero_price_is_kept():
    settings = make_settings(token_prices=(("Naive", 0),), token_default_price=3)
    assert settings.token_price("Naive") == 0
    assert settings.token_price("Other") == 3


def test_negative_prices_and_limits_are_rejected():
    with pytest.raises(ValueError):
        make_settings(token_daily_limit=-1)
    with pytest.raises(ValueError):
        make_settings(token_prices=(("Naive", -1),))


def test_prices_parsed_from_environment(monkeypatch):
    monkeypatch.setenv("SP_TOKEN_PRICES", "Naive=2, Chronos-Bolt=9")
    monkeypatch.setenv("SP_TOKEN_GLOBAL_DAILY_LIMIT", "0")
    settings = Settings.from_env()
    assert settings.token_price("Chronos-Bolt") == 9
    assert settings.token_global_daily_limit == 0  # ноль не подменяется значением по умолчанию

    monkeypatch.setenv("SP_TOKEN_PRICES", "Naive")
    with pytest.raises(ValueError):
        Settings.from_env()


def test_subject_prefers_participant():
    assert subject_for("p1", "10.0.0.1") == "participant:p1"
    assert subject_for(None, "10.0.0.1") == "ip:10.0.0.1"
    assert subject_for(None, None) == "ip:unknown"


# ---------- лимиты ----------

def test_reserve_tracks_usage_and_blocks_over_quota(db):
    budget = TokenBudget(make_settings(), FakeClock())
    first = budget.reserve(db, "participant:a", "forecast", 6)
    assert (first.cost, first.usage.used, first.usage.remaining) == (6, 6, 4)

    with pytest.raises(TokenLimitExceededError) as raised:
        budget.reserve(db, "participant:a", "forecast", 5)
    assert "доступно 4 из 10" in str(raised.value)
    assert raised.value.status_code == 429
    assert raised.value.headers["Retry-After"] == str(12 * 3600)

    assert budget.reserve(db, "participant:a", "forecast", 4).usage.remaining == 0  # ровно до лимита можно
    assert len(ledger(db)) == 2  # отклонённый запрос в журнал не попал


def test_quotas_are_separate_per_subject(db):
    budget = TokenBudget(make_settings(), FakeClock())
    budget.reserve(db, "participant:a", "forecast", 8)
    assert budget.reserve(db, "participant:b", "forecast", 8).usage.remaining == 2


def test_request_above_per_request_cap_is_rejected_without_charge(db):
    budget = TokenBudget(make_settings(), FakeClock())
    with pytest.raises(TokenRequestTooLargeError) as raised:
        budget.reserve(db, "participant:a", "backtest", 9)
    assert raised.value.status_code == 422
    assert ledger(db) == []


def test_quota_resets_at_utc_midnight(db):
    clock = FakeClock()
    budget = TokenBudget(make_settings(), clock)
    budget.reserve(db, "participant:a", "forecast", 8)
    assert budget.usage(db, "participant:a").remaining == 2

    clock.now = datetime(2026, 12, 17, 0, 0, 1)
    usage = budget.usage(db, "participant:a")
    assert (usage.used, usage.remaining) == (0, 10)
    assert usage.resets_at == datetime(2026, 12, 18)
    budget.reserve(db, "participant:a", "forecast", 8)


def test_personal_limit_overrides_default_and_zero_blocks(db):
    budget = TokenBudget(make_settings(), FakeClock())
    assert budget.set_daily_limit(db, "participant:vip", 100).limit == 100
    budget.reserve(db, "participant:vip", "forecast", 8)

    assert budget.set_daily_limit(db, "participant:vip", 0).limit == 0
    with pytest.raises(TokenLimitExceededError):
        budget.reserve(db, "participant:vip", "forecast", 1)

    assert budget.set_daily_limit(db, "participant:vip", None).limit == 10  # снова лимит по умолчанию
    with pytest.raises(ValueError):
        budget.set_daily_limit(db, "participant:vip", -5)


def test_global_limit_caps_all_subjects(db):
    budget = TokenBudget(make_settings(token_global_daily_limit=12), FakeClock())
    budget.reserve(db, "participant:a", "forecast", 8)
    with pytest.raises(TokenLimitExceededError) as raised:
        budget.reserve(db, "participant:b", "forecast", 8)
    assert "Общий" in str(raised.value)
    budget.reserve(db, "participant:b", "forecast", 4)


# ---------- списание и возврат ----------

def test_charge_commits_on_success(db):
    budget = TokenBudget(make_settings(), FakeClock())
    with budget.charge(db, "participant:a", "forecast", 3, {"ticker": "AAPL"}) as receipt:
        assert receipt is not None and receipt.usage.remaining == 7
    assert ledger(db) == [(3, "committed")]
    assert json.loads(db.query(TokenLedger).one().details_json) == {"ticker": "AAPL"}


def test_charge_refunds_when_block_fails(db):
    budget = TokenBudget(make_settings(), FakeClock())
    with pytest.raises(RuntimeError, match="boom"):
        with budget.charge(db, "participant:a", "forecast", 6):
            raise RuntimeError("boom")
    assert ledger(db) == [(6, "refunded")]
    assert budget.usage(db, "participant:a").used == 0


def test_refund_works_after_failed_transaction(db):
    budget = TokenBudget(make_settings(), FakeClock())
    with pytest.raises(OperationalError):
        with budget.charge(db, "participant:a", "forecast", 2):
            db.execute(TokenLedger.__table__.select().where(TokenLedger.id == "x").with_only_columns(func.nope()))
    assert ledger(db) == [(2, "refunded")]


def test_failed_settle_does_not_break_the_request(db, monkeypatch, caplog):
    budget = TokenBudget(make_settings(), FakeClock())
    with budget.charge(db, "participant:a", "forecast", 2):
        def broken_commit():
            raise OperationalError("COMMIT", {}, Exception("disk full"))

        monkeypatch.setattr(db, "commit", broken_commit)
    monkeypatch.undo()
    assert "Не удалось перевести запись журнала токенов" in caplog.text
    assert ledger(db) == [(2, "reserved")]  # остаётся в квоте: ошибка в сторону экономии
    assert budget.usage(db, "participant:a").used == 2


def test_disabled_budget_writes_nothing(db):
    budget = TokenBudget(make_settings(tokens_enabled=False), FakeClock())
    with budget.charge(db, "participant:a", "forecast", 1000) as receipt:
        assert receipt is None
    assert ledger(db) == []


def test_parallel_requests_cannot_overspend(session_factory):
    budget = TokenBudget(make_settings(token_daily_limit=10), FakeClock())
    outcomes: list[bool] = []
    guard = threading.Lock()
    start = threading.Barrier(24)

    def worker() -> None:
        session = session_factory()
        try:
            start.wait()
            try:
                budget.reserve(session, "participant:a", "forecast", 1)
                ok = True
            except TokenLimitExceededError:
                ok = False
            with guard:
                outcomes.append(ok)
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(24)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert outcomes.count(True) == 10
    assert outcomes.count(False) == 14


# ---------- HTTP ----------

def usage(client, **params):
    response = client.get("/api/v1/tokens/usage", params=params)
    assert response.status_code == 200
    return response.json()


def test_forecast_is_charged_and_reports_balance(client_for):
    with client_for(
        RejectingProvider(end_date=LAST_DAY), token_prices=(("Naive", 3),), token_daily_limit=10
    ) as client:
        response = client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 5, "models": ["Naive"]})
        assert response.status_code == 200
        assert response.headers["X-Tokens-Charged"] == "3"
        assert response.headers["X-Tokens-Remaining"] == "7"
        assert response.headers["X-Tokens-Limit"] == "10"
        assert usage(client)["used"] == 3


def test_limit_exhausted_returns_429_with_retry_after(client_for):
    with client_for(
        RejectingProvider(end_date=LAST_DAY),
        token_prices=(("Naive", 4),),
        token_daily_limit=10,
        token_max_per_request=10,
    ) as client:
        body = {"ticker": "AAPL", "horizon": 5, "models": ["Naive"]}
        assert client.post("/api/v1/forecasts", json=body).status_code == 200
        assert client.post("/api/v1/forecasts", json=body).status_code == 200
        blocked = client.post("/api/v1/forecasts", json=body)
        assert blocked.status_code == 429
        assert "лимит" in blocked.json()["detail"].lower()
        assert int(blocked.headers["Retry-After"]) > 0
        assert usage(client)["used"] == 8


def test_failed_forecast_is_not_charged(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY), token_daily_limit=10) as client:
        response = client.post("/api/v1/forecasts", json={"ticker": "NOPE", "horizon": 5, "models": ["Naive"]})
        assert response.status_code == 404
        assert "X-Tokens-Charged" not in response.headers
        assert usage(client)["used"] == 0


def test_invalid_request_is_not_charged(client):
    assert client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 5, "models": ["Magic"]}).status_code == 422
    assert usage(client)["used"] == 0


def test_backtest_costs_price_times_cuts(client_for):
    with client_for(
        RejectingProvider(end_date=LAST_DAY), token_daily_limit=100, token_max_per_request=100
    ) as client:
        response = client.post("/api/v1/backtests", json={"ticker": "AAPL", "horizon": 5, "models": ["Naive"]})
        assert response.status_code == 200
        assert response.headers["X-Tokens-Charged"] == "7"  # 1 токен × 7 точек отсечения


def test_request_above_cap_returns_422(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY), token_prices=(("Naive", 10),)) as client:
        response = client.post("/api/v1/backtests", json={"ticker": "AAPL", "horizon": 5, "models": ["Naive"]})
        assert response.status_code == 422
        assert "за один раз" in response.json()["detail"]
        assert usage(client)["used"] == 0


def test_usage_endpoint_lists_prices_and_limits(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY), token_daily_limit=50) as client:
        body = usage(client)
        assert body["enabled"] is True
        assert body["subject"].startswith("ip:")
        assert (body["daily_limit"], body["used"], body["remaining"]) == (50, 0, 50)
        assert body["prices"] == {"Naive": 1, "Chronos-Bolt": 5}
        assert body["backtest_multiplier"] == 7
        assert body["resets_at"].endswith("Z")  # время указано явно как UTC, иначе браузер прочтёт его как местное
        assert usage(client, participant_id="p1")["subject"] == "participant:p1"


def test_disabled_tokens_leave_responses_untouched(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY), tokens_enabled=False, token_daily_limit=0) as client:
        response = client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 5, "models": ["Naive"]})
        assert response.status_code == 200
        assert "X-Tokens-Charged" not in response.headers
        assert usage(client)["enabled"] is False


def test_admin_can_set_personal_limit(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY), token_daily_limit=10) as client:
        subject = client.get("/api/v1/tokens/usage").json()["subject"]
        body = {"ticker": "AAPL", "horizon": 5, "models": ["Naive"]}

        blocked = client.put(f"/api/v1/admin/tokens/{subject}/limit", json={"daily_limit": 0})
        assert blocked.status_code == 200 and blocked.json()["daily_limit"] == 0
        assert client.post("/api/v1/forecasts", json=body).status_code == 429

        restored = client.put(f"/api/v1/admin/tokens/{subject}/limit", json={"daily_limit": None})
        assert restored.json()["daily_limit"] == 10
        assert client.post("/api/v1/forecasts", json=body).status_code == 200
        assert client.get(f"/api/v1/admin/tokens/{subject}").json()["used"] == 1

        assert client.put(f"/api/v1/admin/tokens/{subject}/limit", json={"daily_limit": -1}).status_code == 422


def seed_experiment(client, experiment_id: int) -> None:
    factory = client.app.state.test_session_factory
    with factory() as session:
        session.add(
            Experiment(
                id=experiment_id,
                name="tokens",
                status="active",
                config_json=json.dumps({"variants": {"naive": {"weight": 100}, "chronos": {"weight": 0}}}),
            )
        )
        session.commit()


def test_ab_endpoints_charge_the_participant(client_for):
    with client_for(
        RejectingProvider(end_date=LAST_DAY), token_daily_limit=50, token_max_per_request=50
    ) as client:
        seed_experiment(client, 2)

        plain = client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 5, "participant_id": "p1"})
        assert plain.status_code == 200 and plain.headers["X-Tokens-Charged"] == "1"

        exp_forecast = client.post(
            "/api/v1/experiments/2/forecast", json={"participant_id": "p1", "ticker": "AAPL", "horizon": 5}
        )
        assert exp_forecast.status_code == 200 and exp_forecast.headers["X-Tokens-Charged"] == "1"

        exp_backtest = client.post(
            "/api/v1/experiments/2/backtest", json={"participant_id": "p1", "ticker": "AAPL", "horizon": 5}
        )
        assert exp_backtest.status_code == 200 and exp_backtest.headers["X-Tokens-Charged"] == "7"

        assert usage(client, participant_id="p1")["used"] == 9
        assert usage(client)["used"] == 0  # анонимный IP-счёт не затронут


def test_ab_backtest_failure_refunds_tokens(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY), token_daily_limit=50) as client:
        seed_experiment(client, 2)
        response = client.post(
            "/api/v1/experiments/2/backtest", json={"participant_id": "p1", "ticker": "NOPE", "horizon": 5}
        )
        assert response.status_code == 422
        assert usage(client, participant_id="p1")["used"] == 0
