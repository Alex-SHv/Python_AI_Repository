import pytest
from fastapi.testclient import TestClient

from stock_server.config import Settings
from stock_server.data.base import PriceProvider
from stock_server.data.synthetic_provider import SyntheticProvider
from stock_server.forecasting.chronos import ChronosBoltModel
from stock_server.forecasting.naive import NaiveModel
from stock_server.main import create_app

from helpers import LAST_DAY


def build_app(provider: PriceProvider):
    settings = Settings(data_source="synthetic", cache_ttl_seconds=3600)
    models = {m.name: m for m in (NaiveModel(), ChronosBoltModel())}
    return create_app(settings=settings, provider=provider, models=models)


@pytest.fixture
def client():
    with TestClient(build_app(SyntheticProvider(end_date=LAST_DAY))) as test_client:
        yield test_client


@pytest.fixture
def client_for():

    def make(provider: PriceProvider) -> TestClient:
        return TestClient(build_app(provider))

    return make
