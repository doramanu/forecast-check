# Forecast Check

Does a forecast beat a simple guess?

A forecasting model can look clever and still be no better than repeating last
year's numbers. This small app hides the last months of a monthly data set,
makes a forecast for them, and compares it with two simple guesses.

![The app with the airline example](images/app.png)

It is built with [Panel](https://panel.holoviz.org) and
[hvPlot](https://hvplot.holoviz.org) for the page, and
[sktime](https://www.sktime.net) for the forecasts.

## Run it

You need Python 3.12 or newer.

```bash
pip install -r requirements.txt
panel serve app.py --show
```

## Use your own data

Upload a CSV file with one row per month. The first column is the month and the
second is the number:

```text
month,sales
2024-01,140
2024-02,155
```

`example_sales.csv` is a made-up file you can try. The app needs at least 24
months to learn from, plus the months you hide. If something is wrong with your
file, the app tells you what to fix.

## How it works

1. The last 6, 12, 24 or 36 months are hidden from the model.
2. The model you choose forecasts the hidden months: exponential smoothing,
   Theta, or a straight line with seasons.
3. Two simple guesses do the same: repeat the last value, and repeat last year.
4. The app compares the average error of each one. The model has to beat the
   better of the two guesses.
5. The same test runs on up to four periods, counting back from the end of the
   data, to show if one good result was only luck.

In the airline example with 12 months hidden, all three models beat the guesses
in 1957, 1959 and 1960, but lose in 1958. One test is not enough to trust a
model.

If the data has zeros or negative numbers, the models add the season instead of
multiplying by it, because multiplying only works above zero.

## Limits

- Monthly data only, with no missing months.
- If every value is above zero, the models always multiply by the season. For
  data where the season adds a fixed amount, that gives a worse forecast.
- Four periods is still a small test. It shows luck, but it can't prove that a
  model will win in the future.

## Tests

```bash
pip install pytest
pytest
```

## Credits

I built this with help from Claude Code. The example data is the classic airline
passengers data set that comes with sktime. Licence: MIT.
