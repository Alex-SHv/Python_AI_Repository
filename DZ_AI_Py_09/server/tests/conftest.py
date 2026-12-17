import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from stock_server.admin.database import Base, get_db
from stock_server.config import Settings
from stock_server.data.base import PriceProvider
from stock_server.data.synthetic_provider import SyntheticProvider
from stock_server.forecasting.chronos import ChronosBoltModel
from stock_server.forecasting.naive import NaiveModel
from stock_server.main import create_app

from helpers import LAST_DAY


def build_app(provider: PriceProvider, **settings_overrides):
    settings = Settings(data_source="synthetic", cache_ttl_seconds=3600, **settings_overrides)
    models = {m.name: m for m in (NaiveModel(), ChronosBoltModel())}
    app = create_app(settings=settings, provider=provider, models=models)

    # У каждого приложения своя БД в памяти: тесты не трогают файл ab_testing.db и друг друга.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.state.test_session_factory = session_factory
    return app


@pytest.fixture
def client():
    with TestClient(build_app(SyntheticProvider(end_date=LAST_DAY))) as test_client:
        yield test_client


@pytest.fixture
def client_for():

    def make(provider: PriceProvider, **settings_overrides) -> TestClient:
        return TestClient(build_app(provider, **settings_overrides))

    return make
