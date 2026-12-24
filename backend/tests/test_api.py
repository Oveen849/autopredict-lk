"""
Automated API tests. They do NOT need the servers running and use a throw-away
in-memory database, so your real data is never touched.

Run from the 'backend' folder:
    python -m pytest -v
"""

import os

# Must be set BEFORE the app is imported, so the tests use an in-memory database
os.environ["DATABASE_URL"] = "sqlite://"

import pytest  # noqa: E402

from app import app as flask_app  # noqa: E402
from predict import _format_years  # noqa: E402  (importing the app puts ml/src on the path)

GOOD = {
    "brand": "TOYOTA", "model": "AQUA", "year": 2014,
    "engine_cc": 1500, "transmission": "AUTOMATIC", "fuel_type": "HYBRID",
}
LEAK_MARKERS = ["Traceback", "C:\\", 'File "', "/Users/", "site-packages"]


@pytest.fixture(scope="module")
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as test_client:
        yield test_client


def total_predictions(client):
    return client.get("/api/analytics").get_json()["total_predictions"]


# ---- Normal use -------------------------------------------------------------
def test_health_reports_model_loaded(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["model_loaded"] is True


def test_brands_include_toyota(client):
    brands = client.get("/api/vehicles/brands").get_json()["brands"]
    assert len(brands) >= 10 and "TOYOTA" in brands


def test_models_lists_aqua_with_supported_years(client):
    models = client.get("/api/vehicles/models?brand=TOYOTA").get_json()["models"]
    aqua = next(item for item in models if item["name"] == "AQUA")
    assert len(aqua["supported_years"]) > 0


def test_models_needs_a_brand(client):
    assert client.get("/api/vehicles/models").status_code == 400


def test_models_unknown_brand_is_404(client):
    assert client.get("/api/vehicles/models?brand=TESLA").status_code == 404


def test_valid_prediction_is_in_a_sensible_range(client):
    response = client.post("/api/predict", json=GOOD)
    body = response.get_json()
    assert response.status_code == 200
    assert body["success"] is True and body["currency"] == "LKR"
    assert 6_000_000 <= body["predicted_price"] <= 9_000_000


def test_input_is_case_and_space_insensitive(client):
    plain = client.post("/api/predict", json=GOOD).get_json()["predicted_price"]
    messy = client.post("/api/predict", json={**GOOD, "brand": "toyota", "model": " aqua "})
    assert messy.get_json()["predicted_price"] == plain


# ---- Bad input is rejected, never a crash ------------------------------------
@pytest.mark.parametrize(
    "changes",
    [
        {"brand": None},
        {"model": ""},
        {"brand": "TESLA"},
        {"model": "SOME NEW MODEL"},
        {"year": 2023},
        {"year": 1980},
        {"year": "abc"},
        {"year": 2014.5},
        {"year": True},
        {"engine_cc": 9000},
        {"engine_cc": -1500},
        {"engine_cc": "big"},
        {"transmission": "MANUAL"},
        {"fuel_type": "ELECTRIC"},
    ],
)
def test_invalid_input_is_rejected(client, changes):
    response = client.post("/api/predict", json={**GOOD, **changes})
    body = response.get_json()
    assert response.status_code == 422
    assert body["success"] is False and len(body["details"]) > 0
    assert "predicted_price" not in body


def test_missing_field_is_rejected(client):
    payload = {key: value for key, value in GOOD.items() if key != "fuel_type"}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 422


def test_body_that_is_not_json_is_400(client):
    response = client.post("/api/predict", data="not json", content_type="application/json")
    assert response.status_code == 400


def test_unknown_url_is_json_404(client):
    response = client.get("/api/nothing-here")
    assert response.status_code == 404 and response.get_json()["success"] is False


def test_errors_do_not_leak_internal_details(client):
    responses = [
        client.post("/api/predict", json={**GOOD, "brand": "A" * 5000}),
        client.post("/api/predict", data="not json", content_type="application/json"),
        client.get("/api/nothing-here"),
        client.get("/api/vehicles/models?brand=TESLA"),
    ]
    for response in responses:
        text = response.get_data(as_text=True)
        assert not any(marker in text for marker in LEAK_MARKERS), text


# ---- Year gaps (found in Phase 8) --------------------------------------------
def test_honda_civic_gap_years_are_not_offered_and_are_rejected(client):
    models = client.get("/api/vehicles/models?brand=HONDA").get_json()["models"]
    civic = next(item for item in models if item["name"] == "CIVIC")
    assert 2012 not in civic["supported_years"]

    payload = {
        "brand": "HONDA", "model": "CIVIC", "year": 2012,
        "engine_cc": civic["engine_suggestions"][0],
        "transmission": civic["transmissions"][0],
        "fuel_type": civic["fuel_types"][0],
    }
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 422
    assert any("Year 2012" in message for message in response.get_json()["details"])


def test_format_years_compresses_ranges():
    assert _format_years([2012, 2013, 2014, 2016]) == "2012-2014, 2016"
    assert _format_years([2015]) == "2015"
    assert _format_years([]) == "none"


# ---- Database ----------------------------------------------------------------
def test_only_successful_predictions_are_saved(client):
    before = total_predictions(client)
    client.post("/api/predict", json=GOOD)
    assert total_predictions(client) == before + 1

    client.post("/api/predict", json={**GOOD, "brand": "TESLA"})
    assert total_predictions(client) == before + 1   # a rejected request saves nothing