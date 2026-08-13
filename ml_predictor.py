"""
ml_predictor.py

This is the "ML feature" of MediStock.

Problem it solves:
  A static calculation (quantity / daily_dose) assumes the patient takes every
  dose on schedule. In reality, doses get skipped. This module looks at the
  patient's actual dose_logs history and uses Linear Regression to estimate
  the REAL average consumption rate, then predicts a more realistic
  "days remaining" and refill date than the naive calculation.

Approach:
  - x = day index (0, 1, 2, ...) for each logged day
  - y = cumulative doses actually taken so far
  - Fit a straight line (Linear Regression) through these points.
  - The slope of that line = the patient's real average dose-taking rate
    (e.g. 0.8 doses/day instead of the assumed 1.0 doses/day if they skip often).
  - days_remaining = quantity_left / real_rate

Falls back to the simple static calculation when there isn't enough
history yet (need at least a few logged days for the model to be meaningful).
"""

from datetime import date, timedelta
import numpy as np
from sklearn.linear_model import LinearRegression

MIN_LOGS_FOR_ML = 5  # need at least this many logged days before trusting the model


def _naive_days_remaining(quantity, daily_dose):
    """Simple fallback: assumes every dose is taken exactly on schedule."""
    if daily_dose <= 0:
        return None
    return quantity / daily_dose


def predict_days_remaining(quantity, daily_dose, dose_history):
    """
    quantity: current pills/units left
    daily_dose: prescribed doses per day
    dose_history: list of (log_date_str, taken) tuples, oldest first

    Returns a dict with the prediction and which method was used, so the UI
    can show the user whether this is a "smart" prediction or the basic one.
    """
    if len(dose_history) < MIN_LOGS_FOR_ML:
        naive = _naive_days_remaining(quantity, daily_dose)
        return {
            "method": "naive",
            "days_remaining": naive,
            "refill_date": _add_days(naive),
            "note": f"Not enough history yet ({len(dose_history)}/{MIN_LOGS_FOR_ML} days logged). "
                    f"Using standard calculation until more doses are logged."
        }

    # Build x (day index) and y (cumulative doses actually taken)
    dates = [d for d, _ in dose_history]
    taken_flags = [t for _, t in dose_history]

    start = date.fromisoformat(dates[0])
    x = []
    cumulative = 0
    y = []
    for d_str, taken in zip(dates, taken_flags):
        day_index = (date.fromisoformat(d_str) - start).days
        cumulative += taken
        x.append([day_index])
        y.append(cumulative)

    X = np.array(x)
    Y = np.array(y)

    model = LinearRegression()
    model.fit(X, Y)

    real_rate_per_day = max(model.coef_[0], 0.01)  # avoid divide-by-zero / negative slope

    days_remaining = quantity / real_rate_per_day

    return {
        "method": "ml",
        "days_remaining": round(days_remaining, 1),
        "refill_date": _add_days(days_remaining),
        "real_rate_per_day": round(real_rate_per_day, 2),
        "prescribed_rate_per_day": daily_dose,
        "note": _build_note(real_rate_per_day, daily_dose)
    }


def _add_days(days_remaining):
    if days_remaining is None:
        return None
    return (date.today() + timedelta(days=round(days_remaining))).isoformat()


def _build_note(real_rate, prescribed_rate):
    real_rate = round(real_rate, 2)
    if real_rate < prescribed_rate * 0.9:
        return (f"Patient's actual usage ({real_rate}/day) is lower than prescribed "
                f"({prescribed_rate}/day) — likely skipping doses. Refill predicted later "
                f"than the standard calculation would suggest.")
    elif real_rate > prescribed_rate * 1.1:
        return (f"Patient's actual usage ({real_rate}/day) is higher than prescribed "
                f"({prescribed_rate}/day). Refill predicted sooner than expected.")
    else:
        return "Patient is following the prescribed schedule closely."
