"""Tests for the forecasts and the result message."""

import app
import pandas as pd
import pytest


def make_csv(values):
    """Return the bytes of a CSV file with one value per month."""
    months = pd.period_range("2015-01", periods=len(values), freq="M").astype(str)
    return pd.DataFrame({"month": months, "sales": values}).to_csv(index=False).encode()


def make_errors(model_error):
    """Return an error table where the best simple guess has an error of 10."""
    errors = {"Repeat the last value": 20, "Repeat last year": 10, "Theta": model_error}
    return pd.DataFrame({"Average error": errors})


@pytest.mark.parametrize(
    ("model_name", "months", "percent"),
    [("Exponential smoothing", 12, "78%"), ("Theta", 24, "13%")],
)
def test_airline_example(model_name, months, percent):
    message = app.make_results(model_name, months, None)[0]
    assert message.alert_type == "success"
    assert percent in message.object


@pytest.mark.parametrize(
    ("model_error", "alert_type", "text"),
    [
        (5, "success", "50%"),
        (9.99, "success", "less than 1%"),
        (10, "warning", "does **not** beat"),
        (15, "warning", "does **not** beat"),
    ],
)
def test_message(model_error, alert_type, text):
    message = app.make_message(make_errors(model_error), "Theta")
    assert message.alert_type == alert_type
    assert text in message.object


@pytest.mark.parametrize("model_name", app.MODEL_NAMES)
def test_zero_and_negative_values_do_not_crash(model_name):
    values = [0, -5, 12, 7] * 10
    results = app.make_results(model_name, 12, make_csv(values))
    assert results[0].alert_type in ("success", "warning")


@pytest.mark.parametrize("model_name", app.MODEL_NAMES)
def test_needs_24_months_to_learn_from(model_name):
    enough = app.make_results(model_name, 12, make_csv(range(1, 37)))
    too_short = app.make_results(model_name, 12, make_csv(range(1, 36)))
    assert enough[0].alert_type in ("success", "warning")
    assert too_short.alert_type == "danger"
    assert "at least 36 months" in too_short.object


def test_empty_file_shows_an_error_and_not_the_example():
    assert app.make_results("Theta", 12, b"").alert_type == "danger"


def test_line_with_seasons_follows_a_growing_seasonal_series():
    # the season adds 5% more each month and starts again every year
    values = [(100 + 2 * m) * (1 + 0.05 * (m % 12)) for m in range(60)]
    y = app.load_data(make_csv(values))[0]
    _, errors = app.run_test(y, 12, "Straight line with seasons")
    average_error = errors["Average error"]
    assert average_error["Straight line with seasons"] < 1
    assert average_error["Repeat last year"] > 30


def test_earlier_periods_of_the_airline_example():
    y = app.load_data(None)[0]
    periods = app.check_periods(y, 12, "Theta")
    assert periods.index[0] == "1960-01 to 1960-12"
    assert periods.index[-1] == "1957-01 to 1957-12"
    assert "**3 of 4**" in app.make_periods_message(periods, "Theta")


def test_earlier_periods_stop_when_the_data_is_too_short():
    y = app.load_data(make_csv(range(1, 49)))[0]
    assert len(app.check_periods(y, 12, "Theta")) == 2
