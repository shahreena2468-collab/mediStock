# MediStock

Home pharmacy inventory & medication tracker with a machine-learning-based refill predictor.

## Problem

Caregivers managing medication for an elderly or sick family member usually rely on a fixed
schedule to know when a refill is needed. In practice, doses get skipped or delayed, so a
simple `quantity ÷ daily dose` calculation is often wrong.

## What it does

- Add and manage medicines (name, quantity, prescribed daily dose, expiry date)
- Log each day's dose as **taken** or **skipped**
- **ML-powered refill prediction**: once enough dose history is logged, a Linear Regression
  model learns the patient's *actual* average consumption rate from their logged history and
  predicts a more realistic "days remaining" and refill date — instead of assuming every dose
  is taken exactly on schedule.
- Falls back to the standard calculation automatically when there isn't enough history yet.

## Tech stack

- Python 3
- Tkinter (GUI)
- SQLite (local storage, via `sqlite3`)
- scikit-learn / numpy (the ML prediction model)

## How the ML feature works

1. Every logged day contributes a data point: `(day index, cumulative doses taken so far)`.
2. A Linear Regression model is fit through these points.
3. The **slope** of the fitted line is the patient's real average doses-per-day rate.
4. `days_remaining = quantity_left / real_rate`.

This means if a patient consistently skips ~30% of doses, the model picks that pattern up
from the logs and pushes the predicted refill date later — which is what actually happens
in practice.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

## Project structure

```
mediStock/
├── app.py            # Tkinter GUI, main entry point
├── database.py        # SQLite storage layer
├── ml_predictor.py     # Linear Regression refill prediction
└── requirements.txt
```

## Possible next steps

- Notifications/reminders for upcoming refills
- Multi-user support (one caregiver tracking several patients)
- Expiry-date alerts
- Export history to PDF/CSV
