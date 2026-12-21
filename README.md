<img width="1774" height="887" alt="DemandSense banner" src="https://github.com/user-attachments/assets/d0849701-4e05-4326-ab0a-5b6d00b208b0" />

# DemandSense

**A retail dashboard that forecasts daily sales per product, flags unusual sales or prices, and suggests when to reorder.**

[Live demo](https://demand-sense-rfgt.vercel.app/) (the free backend sleeps when idle, so the first load can take a minute or two)

![Dashboard with a 14-day forecast, stock status and alerts](docs/dashboard.png)

## Features

- **Sales forecasts** for 7, 14 or 30 days, with a lower and upper bound
- **Unusual activity alerts** for demand spikes, price changes and possible stockouts
- **Reorder advice** based on the forecast, demand variability and supplier lead time
- **Festival markers** for dates such as Pongal, Ayudha Pooja and Diwali
- **Units or revenue** view for every chart

## Results

One-day-ahead error, averaged over 20 products. Each model is trained on the first 80% of days and tested on the last 20%.

| Method | MAPE | RMSE (units) |
|---|---|---|
| **XGBoost** | **17.3%** | **7.9** |
| Mean of the last 7 days | 21.6% | 10.3 |
| Same day last week | 26.1% | 13.7 |

Reproduce it with `python scripts/evaluate_holdout.py`.

The API returns a lower error (9.5% MAPE on average) because its models were trained on all days, including the ones used for scoring. The table above is the fair number.

## How it works

```mermaid
flowchart LR
    A[Daily sales, 20 products] --> B[Lag, rolling and calendar features]
    B --> C[XGBoost: forecast and bounds]
    A --> D[Isolation Forest and rules]
    C --> E[Reorder calculation]
    C --> F[Flask API]
    D --> F
    E --> F
    F --> G[React dashboard]
```

- Each product has its own three XGBoost models: the forecast, a 10% bound and a 90% bound.
- Forecasts run one day at a time, and each prediction feeds the next day's features.
- Alerts combine an Isolation Forest with simple rules, such as sales more than 3 standard deviations above the 30-day mean.

**Data:** `data/clean.json` has 14,620 rows of synthetic sales for 20 Tamil Nadu grocery products, from 2023 to 2024. Festival increases were added by `scripts/boost_festival_demand.py`.

## Tech stack

Python, Flask, XGBoost, scikit-learn, pandas, React, Vite, Tailwind CSS, Recharts, pytest, Hypothesis, Jest, Docker, GitHub Actions

## How to run

You need Python 3.11 and Node 20.

```bash
git clone https://github.com/Shy4n7/DemandSense.git
cd DemandSense
pip install -r requirements.txt
python server.py
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Keep the pinned XGBoost version. The saved models need 3.1 or newer; older versions load them without an error but give wrong forecasts.

### Run the tests

```bash
pip install -r requirements-dev.txt
pytest
cd frontend && npm test
```

### Retrain the models

```bash
python scripts/train_forecast.py
python scripts/train_anomaly.py
```

## Limitations

- **The sales data is synthetic**, so these errors do not show how the models would do in a real shop.
- **Festival forecasts are too high.** The code multiplies festival days by 4.5, although the model already knows about festivals. For coffee, it predicts about 160 units on Pongal 2025, against 35 on the same day in 2024.
- **The rolling features used in training include the current day**, which is not known when forecasting. The evaluation script avoids this; the saved models do not.
- The results are for one day ahead. Errors over 14 or 30 days will be larger.
- `scripts/preprocess.py` is for the UCI Online Retail dataset used in an earlier version. It does not create the current data.

## What I learned

- Test a model only on days it has never seen. Scoring on training days made the error look about half its real size.
- Always compare with a simple baseline. The 7-day mean is hard to beat by a wide margin.
- Saved models depend on the library version. A mismatch can give wrong numbers without any error.
- Features must be built the same way in training and in production.

## License

[MIT](LICENSE)
