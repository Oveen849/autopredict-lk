"""Saving predictions and building the numbers for the analytics dashboard."""

from sqlalchemy import desc, func, select

from extensions import db
from models import Prediction

# (label, lowest price included, highest price excluded) in Sri Lankan rupees
PRICE_BANDS = [
    ("Under 2M", 0, 2_000_000),
    ("2-4M", 2_000_000, 4_000_000),
    ("4-6M", 4_000_000, 6_000_000),
    ("6-8M", 6_000_000, 8_000_000),
    ("8-10M", 8_000_000, 10_000_000),
    ("10-15M", 10_000_000, 15_000_000),
    ("15M+", 15_000_000, None),
]


def record_prediction(result):
    """Save one successful prediction (the dictionary returned by VehiclePredictor.predict)."""
    vehicle = result["vehicle"]
    row = Prediction(
        brand=vehicle["brand"],
        model=vehicle["model"],
        year=int(vehicle["year"]),
        engine_cc=float(vehicle["engine_cc"]),
        transmission=vehicle["transmission"],
        fuel_type=vehicle["fuel_type"],
        predicted_price=int(result["predicted_price"]),
    )
    db.session.add(row)
    db.session.commit()


def get_analytics():
    """Numbers for the dashboard."""
    total = db.session.scalar(select(func.count(Prediction.id))) or 0
    if total == 0:
        return {
            "total_predictions": 0,
            "average_price": None,
            "popular_brands": [],
            "popular_models": [],
            "price_distribution": [],
            "year_distribution": [],
        }

    average = db.session.scalar(select(func.avg(Prediction.predicted_price)))

    brand_count = func.count(Prediction.id).label("n")
    brands = db.session.execute(
        select(Prediction.brand, brand_count)
        .group_by(Prediction.brand)
        .order_by(desc("n"), Prediction.brand)
        .limit(8)
    ).all()

    model_count = func.count(Prediction.id).label("n")
    models = db.session.execute(
        select(Prediction.brand, Prediction.model, model_count)
        .group_by(Prediction.brand, Prediction.model)
        .order_by(desc("n"), Prediction.brand, Prediction.model)
        .limit(8)
    ).all()

    years = db.session.execute(
        select(Prediction.year, func.count(Prediction.id))
        .group_by(Prediction.year)
        .order_by(Prediction.year)
    ).all()

    # Price bands are counted in Python (fine for a portfolio-sized table)
    prices = db.session.scalars(select(Prediction.predicted_price)).all()
    bands = []
    for label, low, high in PRICE_BANDS:
        count = sum(1 for price in prices if price >= low and (high is None or price < high))
        bands.append({"label": label, "count": count})

    return {
        "total_predictions": total,
        "average_price": int(round(float(average), -4)),
        "popular_brands": [{"name": name, "count": count} for name, count in brands],
        "popular_models": [
            {"name": f"{brand} {model}", "count": count} for brand, model, count in models
        ],
        "price_distribution": bands,
        "year_distribution": [{"year": year, "count": count} for year, count in years],
    }