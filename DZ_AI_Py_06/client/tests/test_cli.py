import httpx
import pandas as pd
import pytest

from stock_client.api import StockApiClient
from stock_client.cli import UserInputError, build_parser, resolve_model_tokens, run
from stock_client.schemas import ModelInfo

from payloads import fake_server

CATALOG = [
    ModelInfo(name="Naive", description="", has_quantiles=False, available=True),
    ModelInfo(name="Chronos-Bolt", description="", has_quantiles=True, available=False),
]


def test_resolve_by_number_and_name_without_duplicates():
    assert resolve_model_tokens(["1"], CATALOG) == ["Naive"]
    assert resolve_model_tokens(["naive", "1"], CATALOG) == ["Naive"]


def test_unavailable_model_is_rejected():
    with pytest.raises(UserInputError, match="недоступна"):
        resolve_model_tokens(["Chronos-Bolt"], CATALOG)


def test_unknown_number_is_rejected():
    with pytest.raises(UserInputError):
        resolve_model_tokens(["7"], CATALOG)


def test_parser_accepts_repeated_tickers():
    args = build_parser().parse_args(["--ticker", "aapl", "--ticker", "nvda", "--horizon", "30"])
    assert args.ticker == ["aapl", "nvda"]
    assert args.horizon == 30


def test_parser_rejects_unsupported_horizon():
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--horizon", "7"])


def test_full_run_writes_charts_and_csv(tmp_path):
    api = StockApiClient("http://testserver", transport=httpx.MockTransport(fake_server))
    args = build_parser().parse_args([
        "--ticker", "NVDA", "--horizon", "5", "--models", "1",
        "--no-prompt", "--output-dir", str(tmp_path),
    ])
    with api:
        assert run(args, api) == 0

    assert (tmp_path / "charts" / "NVDA_Naive_5d.png").exists()
    predictions = pd.read_csv(tmp_path / "results" / "stock_predictions.csv", encoding="utf-8-sig")
    comparison = pd.read_csv(tmp_path / "results" / "model_comparison.csv", encoding="utf-8-sig")
    assert len(predictions) == 5 + 35
    assert comparison["Модель"].tolist() == ["Naive"]


def test_missing_horizon_without_prompt_is_a_user_error(tmp_path):
    api = StockApiClient("http://testserver", transport=httpx.MockTransport(fake_server))
    args = build_parser().parse_args(["--ticker", "NVDA", "--no-prompt", "--output-dir", str(tmp_path)])
    with api:
        with pytest.raises(UserInputError, match="горизонт"):
            run(args, api)


def test_failed_ticker_is_reported_and_exit_code_is_nonzero(tmp_path):
    def handler(request):
        if request.url.path.endswith("/forecasts"):
            return httpx.Response(404, json={"detail": "Нет данных для тикера NOPE"})
        return fake_server(request)

    api = StockApiClient("http://testserver", transport=httpx.MockTransport(handler))
    args = build_parser().parse_args([
        "--ticker", "NOPE", "--horizon", "5", "--no-prompt", "--output-dir", str(tmp_path),
    ])
    with api:
        assert run(args, api) == 1
    assert not (tmp_path / "results").exists()
