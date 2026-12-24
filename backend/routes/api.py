"""
All API endpoints.

GET  /api/health
POST /api/predict
GET  /api/vehicles/brands
GET  /api/vehicles/models?brand=TOYOTA
GET  /api/model-info
GET  /api/analytics
"""

from flask import Blueprint, current_app, jsonify, request

from extensions import db
from services.analytics_service import get_analytics, record_prediction
from services.predictor_service import PredictionInputError

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _get_predictor():
    return current_app.extensions.get("predictor")


def _model_unavailable():
    return jsonify(success=False, error="The prediction model is not available right now."), 503


@api_bp.get("/health")
def health():
    return jsonify(status="ok", model_loaded=_get_predictor() is not None)


@api_bp.get("/vehicles/brands")
def brands():
    predictor = _get_predictor()
    if predictor is None:
        return _model_unavailable()
    return jsonify(success=True, brands=predictor.brands())


@api_bp.get("/vehicles/models")
def models():
    predictor = _get_predictor()
    if predictor is None:
        return _model_unavailable()

    brand = request.args.get("brand", "").strip()
    if not brand:
        return jsonify(success=False, error="The 'brand' query parameter is required."), 400

    brand_key = " ".join(brand.upper().split())
    family_catalog = predictor.catalog.get(brand_key)
    if family_catalog is None:
        return jsonify(success=False, error=f"Brand '{brand_key}' is not supported."), 404

    items = [
        {
            "name": name,
            "reliability": info["reliability"],
            "ads": info["ads"],
            "year_min": info["year_min"],
            "year_max": info["year_max"],
            "supported_years": predictor.supported_years(info),
            "fuel_types": info["fuel_types"],
            "transmissions": info["transmissions"],
            "engine_suggestions": info["engine_suggestions"],
        }
        for name, info in sorted(family_catalog.items())
    ]
    return jsonify(success=True, brand=brand_key, models=items)


@api_bp.get("/model-info")
def model_info():
    predictor = _get_predictor()
    if predictor is None:
        return _model_unavailable()

    meta = predictor.metadata
    return jsonify(
        success=True,
        model_name=meta["model_name"],
        trained_on=meta["trained_on"],
        currency=meta["currency"],
        target=meta["target"],
        features=meta["features"],
        training_data=meta["training_data"],
        validation_rules=meta["validation_rules"],
        evaluation=meta["evaluation"],
        limitations=meta["limitations"],
        supported_brands=len(predictor.catalog),
    )


@api_bp.post("/predict")
def predict():
    predictor = _get_predictor()
    if predictor is None:
        return _model_unavailable()

    data = request.get_json(silent=True)
    if data is None:
        return jsonify(success=False, error="Request body must be valid JSON."), 400

    try:
        result = predictor.predict(data)
    except PredictionInputError as error:
        # Safe to show: these messages only talk about the user's own input
        return jsonify(
            success=False,
            error="Invalid or unsupported vehicle details.",
            details=error.errors,
        ), 422
    except Exception:
        # The real problem goes to the server log, never to the user
        current_app.logger.exception("Prediction failed")
        return jsonify(success=False, error="Prediction failed. Please try again later."), 500

    # Saving the prediction must never break the answer the user is waiting for
    try:
        record_prediction(result)
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save the prediction")

    return jsonify(result)


@api_bp.get("/analytics")
def analytics():
    try:
        return jsonify(success=True, **get_analytics())
    except Exception:
        current_app.logger.exception("Analytics failed")
        return jsonify(success=False, error="Analytics are not available right now."), 500