"""Forecast Check: does a forecast beat a simple guess?"""

import hvplot.pandas  # noqa: F401  (adds .hvplot to pandas tables)
import pandas as pd
import panel as pn
from data import read_monthly_csv
from sktime.datasets import load_airline
from sktime.forecasting.exp_smoothing import ExponentialSmoothing
from sktime.forecasting.naive import NaiveForecaster
from sktime.forecasting.theta import ThetaForecaster
from sktime.forecasting.trend import TrendForecaster
from sktime.performance_metrics.forecasting import MeanAbsoluteError
from sktime.split import temporal_train_test_split
from sktime.transformations.detrend import Deseasonalizer

pn.extension()

GUESSES = {
    "Repeat the last value": NaiveForecaster(strategy="last"),
    "Repeat last year": NaiveForecaster(strategy="last", sp=12),
}
MODEL_NAMES = ["Exponential smoothing", "Theta", "Straight line with seasons"]
MIN_TRAINING_MONTHS = 24  # the models need two full years to learn the seasons
MAX_PERIODS = 4  # how many periods to test, counting back from the end


def make_model(name, y_train):
    """Create the chosen model with a season type that suits the data."""
    # multiplying by the season only works if every value is above zero
    kind = "multiplicative" if (y_train > 0).all() else "additive"
    if name == "Theta":
        return ThetaForecaster(sp=12, deseasonalize_model=kind)
    if name == "Straight line with seasons":
        # remove the seasons, draw a straight line, then put the seasons back
        return Deseasonalizer(sp=12, model=kind) * TrendForecaster()
    return ExponentialSmoothing(trend="add", seasonal=kind, sp=12)


def make_forecasts(y_train, months, model_name):
    """Return one column of forecasts for each guess and for the chosen model."""
    forecasters = {**GUESSES, model_name: make_model(model_name, y_train)}
    fh = list(range(1, months + 1))
    return pd.DataFrame(
        {
            name: forecaster.clone().fit(y_train, fh=fh).predict()
            for name, forecaster in forecasters.items()
        }
    )


def make_chart(y, forecasts, label):
    """Draw the real values and the forecasts as lines."""
    table = pd.concat([y.rename("Real values"), forecasts], axis=1)
    table.index = table.index.to_timestamp()
    return table.hvplot.line(
        xlabel="Month",
        ylabel=label,
        legend="top",
        responsive=True,
        height=420,
    ).opts(
        legend_cols=2,
        active_tools=["pan"],  # scrolling moves the page, not the chart
    )


def make_errors(y_test, forecasts):
    """Return the average error of each forecast."""
    mae = MeanAbsoluteError()
    errors = {}
    for name in forecasts:
        y_pred = forecasts[name].rename(y_test.name)  # same name as the real data
        errors[name] = mae(y_test, y_pred)
    return pd.DataFrame({"Average error": errors})


def format_error(value):
    """Show one decimal for big errors and three digits for small ones."""
    return f"{value:,.1f}" if value >= 10 else f"{value:.3g}"


def make_message(errors, model_name):
    """Say if the chosen model beats the better of the two simple guesses."""
    average_error = errors["Average error"]
    model_error = average_error[model_name]
    guess_error = average_error[list(GUESSES)].min()

    if model_error < guess_error:
        percent = (guess_error - model_error) / guess_error * 100
        amount = f"{percent:.0f}%" if percent >= 1 else "less than 1%"
        text = f"**{model_name}** beats the best simple guess by **{amount}**."
        return pn.pane.Alert(text, alert_type="success")

    text = f"**{model_name}** does **not** beat the best simple guess."
    return pn.pane.Alert(text, alert_type="warning")


def run_test(y, months, model_name):
    """Hide the last months, forecast them and measure the errors."""
    y_train, y_test = temporal_train_test_split(y, test_size=months)
    forecasts = make_forecasts(y_train, months, model_name)
    return forecasts, make_errors(y_test, forecasts)


def check_periods(y, months, model_name):
    """Repeat the test on earlier periods, as far back as the data allows."""
    rows = []
    for step in range(MAX_PERIODS):
        part = y.iloc[: len(y) - step * months]
        if len(part) < months + MIN_TRAINING_MONTHS:
            break
        _, errors = run_test(part, months, model_name)
        average_error = errors["Average error"]
        rows.append(
            {
                "Hidden months": f"{part.index[-months]} to {part.index[-1]}",
                "Best simple guess": average_error[list(GUESSES)].min(),
                model_name: average_error[model_name],
            }
        )
    return pd.DataFrame(rows).set_index("Hidden months")


def make_periods_message(periods, model_name):
    """Say in how many of the tested periods the model beats the guesses."""
    wins = (periods[model_name] < periods["Best simple guess"]).sum()
    return (
        "### Is it only luck?\nThe same test, repeated further back in the data. "
        f"{model_name} wins **{wins} of {len(periods)}**."
    )


def load_data(contents):
    """Return the uploaded data, or the airline example if there is no file."""
    if contents is None:
        return load_airline(), "Passengers (thousands)"
    y = read_monthly_csv(contents)
    return y, y.name


def make_results(model_name, months, contents):
    """Build the message, chart and table for the current choices."""
    try:
        y, label = load_data(contents)
        needed = months + MIN_TRAINING_MONTHS
        if len(y) < needed:
            raise ValueError(
                f"Hiding {months} months needs at least {needed} months of data, "
                f"but this file has {len(y)}."
            )
    except ValueError as error:
        return pn.pane.Alert(str(error), alert_type="danger")

    forecasts, errors = run_test(y, months, model_name)
    periods = check_periods(y, months, model_name)
    return pn.Column(
        make_message(errors, model_name),
        make_chart(y, forecasts, label),
        pn.pane.DataFrame(errors, float_format=format_error),
        make_periods_message(periods, model_name),
        pn.pane.DataFrame(periods, float_format=format_error),
        sizing_mode="stretch_width",
    )


model_menu = pn.widgets.Select(label="Model", options=MODEL_NAMES, width=240)
months_menu = pn.widgets.Select(
    label="Months to hide", options=[6, 12, 24, 36], value=12, width=140
)
file_input = pn.widgets.FileInput(accept=".csv")

pn.Column(
    "# Forecast Check",
    "The hidden months are kept secret from the model. "
    "Does it get closer than the simple guesses?",
    pn.Row(model_menu, months_menu),
    "**Your own data (optional):** a CSV file with one row per month. "
    "First column: the month, like 2024-01. Second column: the number.",
    file_input,
    pn.bind(make_results, model_menu, months_menu, file_input),
    sizing_mode="stretch_width",
).servable(title="Forecast Check")
