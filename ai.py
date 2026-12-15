"""AI feature: 7-day demand forecast per product (trend regression + weekday seasonality)
and reorder suggestions built on top of it."""
import math
from datetime import datetime, timedelta

import numpy as np

HISTORY_DAYS = 56


def _daily_series(conn, days=HISTORY_DAYS):
    """Returns (dates, {product_id: np.array of daily qty})."""
    today = datetime.now().date()
    start = today - timedelta(days=days - 1)
    dates = [start + timedelta(days=i) for i in range(days)]
    idx = {d.isoformat(): i for i, d in enumerate(dates)}
    series = {r["id"]: np.zeros(days) for r in conn.execute("SELECT id FROM products")}
    rows = conn.execute(
        "SELECT oi.product_id pid, substr(o.created_at,1,10) d, SUM(oi.qty) q FROM order_items oi "
        "JOIN orders o ON o.id=oi.order_id WHERE date(o.created_at) >= ? GROUP BY pid, d",
        (start.isoformat(),))
    for r in rows:
        if r["d"] in idx:
            series[r["pid"]][idx[r["d"]]] = r["q"]
    return dates, series


def _fit_predict(y, dates, horizon):
    """Linear trend on the history + day-of-week multipliers. Today's partial day is excluded."""
    y = y[:-1]
    d = dates[:-1]
    t = np.arange(len(y))
    slope, intercept = np.polyfit(t, y, 1)
    trend = slope * t + intercept
    mean = y.mean() if y.mean() > 0 else 1.0
    dow = np.ones(7)
    for k in range(7):
        vals = y[[i for i, day in enumerate(d) if day.weekday() == k]]
        if len(vals):
            dow[k] = np.clip(vals.mean() / mean, 0.5, 2.0)
    preds = []
    for h in range(1, horizon + 1):
        day = d[-1] + timedelta(days=h)
        base = slope * (len(y) - 1 + h) + intercept
        preds.append(max(0.0, base * dow[day.weekday()]))
    return np.array(preds), trend


def forecast(conn, horizon=7):
    """Forecast for every product + backtest error (MAE on the last 7 full days)."""
    dates, series = _daily_series(conn)
    products = {r["id"]: dict(r) for r in conn.execute(
        "SELECT p.*, s.name supplier, s.lead_days FROM products p JOIN suppliers s ON s.id=p.supplier_id")}
    on_order = {r["product_id"]: r["q"] for r in conn.execute(
        "SELECT product_id, SUM(qty) q FROM purchase_orders WHERE status='Ordered' GROUP BY product_id")}
    out = []
    for pid, y in series.items():
        p = products[pid]
        preds, _ = _fit_predict(y, dates, horizon)
        # backtest: train without the last 7 full days, compare
        bt_pred, _ = _fit_predict(y[:-7], dates[:-7], 7)
        actual = y[-8:-1]
        mae = float(np.abs(bt_pred - actual).mean())
        f7 = float(preds.sum())
        lead_demand = float(preds[: max(1, p["lead_days"])].sum())
        incoming = on_order.get(pid, 0)
        # order enough to cover 7 days of forecast + safety stock (min_stock)
        need = f7 + p["min_stock"] - p["stock"] - incoming
        reorder = int(math.ceil(need)) if need > 0 else 0
        days_left = p["stock"] / (f7 / 7) if f7 > 0 else 99
        out.append({
            **p,
            "forecast_7d": round(f7, 1),
            "daily": [round(float(v), 1) for v in preds],
            "last7": int(y[-8:-1].sum()),
            "mae": round(mae, 2),
            "incoming": incoming,
            "reorder_qty": reorder,
            "days_left": round(days_left, 1),
            "stockout_risk": p["stock"] - lead_demand < p["min_stock"] * 0.5,
        })
    out.sort(key=lambda r: r["days_left"])
    return out


def forecast_one(conn, product_id, horizon=7):
    dates, series = _daily_series(conn)
    y = series[product_id]
    preds, _ = _fit_predict(y, dates, horizon)
    hist_dates = [d.isoformat() for d in dates[-29:-1]]
    fut_dates = [(dates[-2] + timedelta(days=h)).isoformat() for h in range(1, horizon + 1)]
    return {"hist_dates": hist_dates, "hist": [int(v) for v in y[-29:-1]],
            "fut_dates": fut_dates, "fut": [round(float(v), 1) for v in preds]}
