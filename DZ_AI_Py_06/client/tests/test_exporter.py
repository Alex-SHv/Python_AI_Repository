import pandas as pd

from stock_client.exporter import COMPARISON_COLUMNS, PREDICTION_COLUMNS, ResultsCollector
from stock_client.schemas import BacktestReport, ForecastResult

from payloads import backtest_payload, forecast_payload


def test_empty_collector_reports_empty():
    assert ResultsCollector().is_empty()


def test_csv_files_have_expected_columns_and_rows(tmp_path):
    collector = ResultsCollector()
    collector.add_forecast(ForecastResult.model_validate(forecast_payload(5)))
    collector.add_backtest(BacktestReport.model_validate(backtest_payload(5)))
    predictions_path, comparison_path = collector.write(tmp_path)

    predictions = pd.read_csv(predictions_path, encoding="utf-8-sig")
    comparison = pd.read_csv(comparison_path, encoding="utf-8-sig")
    assert list(predictions.columns) == PREDICTION_COLUMNS
    assert list(comparison.columns) == COMPARISON_COLUMNS
    assert len(predictions) == 5 + 35
    assert len(comparison) == 1
    assert predictions["actual_price"].isna().sum() == 5


def test_csv_has_bom_so_excel_shows_cyrillic(tmp_path):
    collector = ResultsCollector()
    collector.add_backtest(BacktestReport.model_validate(backtest_payload(5)))
    predictions_path, _ = collector.write(tmp_path)
    assert predictions_path.read_bytes()[:3] == b"\xef\xbb\xbf"
