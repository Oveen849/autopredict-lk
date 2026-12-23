"""Database tables."""

from datetime import datetime, timezone

from extensions import db


class Prediction(db.Model):
    """One successful prediction. Only vehicle details and the price are stored."""

    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    brand = db.Column(db.String(60), nullable=False, index=True)
    model = db.Column(db.String(80), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    engine_cc = db.Column(db.Float, nullable=False)
    transmission = db.Column(db.String(30), nullable=False)
    fuel_type = db.Column(db.String(30), nullable=False)
    predicted_price = db.Column(db.Integer, nullable=False)  # in LKR