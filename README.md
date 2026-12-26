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
2. The model (exponential smoothing or Theta) forecasts the hidden months.
3. Two simple guesses do the same: repeat the last value, and repeat last year.
4. The app compares the average error of each one. The model has to beat the
   better of the two guesses.

If the data has zeros or negative numbers, the models add the season instead of
multiplying by it, because multiplying only works above zero.

## Limits

- Monthly data only, with no missing months.
- It tests one period: the last months of the data. A model that wins there can
  still lose in another period.

## Tests

```bash
pip install pytest
pytest
```

## Credits

I built this with help from Claude Code. The example data is the classic airline
passengers data set that comes with sktime. Licence: MIT.
