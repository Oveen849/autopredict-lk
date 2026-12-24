"""
Smoke test for the RUNNING AutoPredict LK API. It only reads and sends requests.

Flask must be running. From the 'backend' folder:
    python tools/smoke_test.py

Note: each run saves 2 successful test predictions, so the dashboard count goes up by 2.
"""

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:5000"

GOOD = {
    "brand": "TOYOTA", "model": "AQUA", "year": 2014,
    "engine_cc": 1500, "transmission": "AUTOMATIC", "fuel_type": "HYBRID",
}
ALTO = {
    "brand": "SUZUKI", "model": "ALTO", "year": 2015,
    "engine_cc": 800, "transmission": "MANUAL", "fuel_type": "PETROL",
}

LEAK_MARKERS = ["Traceback", "C:\\", 'File "', "/Users/", "site-packages"]

passed = failed = skipped = 0
error_texts = []   # every error response, checked for leaks at the end


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print(f"PASS  {name}")
    else:
        failed += 1
        print(f"FAIL  {name}  {detail}")


def skip(name, reason):
    global skipped
    skipped += 1
    print(f"SKIP  {name}  ({reason})")


def call(method, path, body=None, headers=None, raw_body=None):
    """Returns (status, text, lower-case headers)."""
    if raw_body is not None:
        data = raw_body
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
    else:
        data = None
    request_headers = {"Content-Type": "application/json"}
    request_headers.update(headers or {})
    request = urllib.request.Request(BASE + path, data=data, headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status, text, head = response.status, response.read().decode("utf-8"), response.headers
    except urllib.error.HTTPError as error:
        status, text, head = error.code, error.read().decode("utf-8"), error.headers
    if status >= 400:
        error_texts.append((method + " " + path, text))
    return status, text, {key.lower(): value for key, value in head.items()}


def as_json(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def main():
    try:
        call("GET", "/api/health")
    except urllib.error.URLError:
        print(f"Cannot connect to {BASE}. Start Flask first (python app.py).")
        return 2

    print("--- Basic endpoints")
    status, text, _ = call("GET", "/api/health")
    data = as_json(text) or {}
    check("health: 200, status ok, model loaded",
          status == 200 and data.get("status") == "ok" and data.get("model_loaded") is True, text[:120])

    status, text, _ = call("GET", "/api/vehicles/brands")
    data = as_json(text) or {}
    brands = data.get("brands", [])
    check("brands: 200, at least 10 brands, includes TOYOTA",
          status == 200 and len(brands) >= 10 and "TOYOTA" in brands, text[:120])

    status, text, _ = call("GET", "/api/vehicles/models?brand=TOYOTA")
    data = as_json(text) or {}
    aqua = next((m for m in data.get("models", []) if m["name"] == "AQUA"), None)
    check("models?brand=TOYOTA: lists AQUA with supported years",
          status == 200 and aqua is not None and len(aqua.get("supported_years", [])) > 0, text[:120])

    status, text, _ = call("GET", "/api/vehicles/models?brand=toyota")
    check("models: brand name is case-insensitive", status == 200, text[:120])

    status, _, _ = call("GET", "/api/vehicles/models")
    check("models without brand: 400", status == 400)

    status, _, _ = call("GET", "/api/vehicles/models?brand=TESLA")
    check("models with unknown brand: 404", status == 404)

    status, text, _ = call("GET", "/api/model-info")
    data = as_json(text) or {}
    check("model-info: 200 with scores and limitations",
          status == 200 and "evaluation" in data and len(data.get("limitations", [])) > 0, text[:120])

    print("--- Predictions and the database")
    status, text, _ = call("GET", "/api/analytics")
    before = (as_json(text) or {}).get("total_predictions")
    check("analytics: 200 with a prediction count", status == 200 and isinstance(before, int), text[:120])

    status, text, _ = call("POST", "/api/predict", GOOD)
    data = as_json(text) or {}
    price = data.get("predicted_price", 0)
    check("valid prediction: success, LKR, Aqua 2014 between 6M and 9M",
          status == 200 and data.get("success") is True and data.get("currency") == "LKR"
          and 6_000_000 <= price <= 9_000_000, f"status {status}, price {price}")

    status, text, _ = call("POST", "/api/predict", dict(GOOD, brand="toyota", model=" aqua "))
    data2 = as_json(text) or {}
    check("lower-case and spaces give the same price", data2.get("predicted_price") == price,
          f"{data2.get('predicted_price')} vs {price}")

    status, text, _ = call("GET", "/api/analytics")
    after = (as_json(text) or {}).get("total_predictions")
    check("both predictions were saved (count + 2)",
          isinstance(before, int) and after == before + 2, f"before {before}, after {after}")

    print("--- Invalid input must be rejected with a clear message (never a crash)")
    invalid = [
        ("missing fuel_type", {k: v for k, v in GOOD.items() if k != "fuel_type"}),
        ("null brand", dict(GOOD, brand=None)),
        ("empty model", dict(GOOD, model="")),
        ("unknown brand", dict(GOOD, brand="TESLA")),
        ("unknown model (unseen category)", dict(GOOD, model="SOME NEW MODEL")),
        ("5000-character brand name", dict(GOOD, brand="A" * 5000)),
        ("year too new (2023)", dict(GOOD, year=2023)),
        ("year too old (1980)", dict(GOOD, year=1980)),
        ("year as text", dict(GOOD, year="abc")),
        ("year with decimals", dict(GOOD, year=2014.5)),
        ("year as true", dict(GOOD, year=True)),
        ("year as a list", dict(GOOD, year=[2014])),
        ("engine too large (9000)", dict(GOOD, engine_cc=9000)),
        ("engine negative", dict(GOOD, engine_cc=-1500)),
        ("engine as text", dict(GOOD, engine_cc="big")),
        ("engine as an object", dict(GOOD, engine_cc={"a": 1})),
        ("electric Alto", dict(ALTO, fuel_type="ELECTRIC")),
        ("manual Aqua", dict(GOOD, transmission="MANUAL")),
    ]
    for name, payload in invalid:
        status, text, _ = call("POST", "/api/predict", payload)
        data = as_json(text) or {}
        check(f"rejected: {name}",
              status == 422 and data.get("success") is False and len(data.get("details", [])) > 0
              and "predicted_price" not in data, f"status {status}: {text[:100]}")

    print("--- Broken requests")
    status, text, _ = call("POST", "/api/predict", raw_body=b"not json")
    check("body that is not JSON: 400", status == 400, f"status {status}")

    status, _, _ = call("POST", "/api/predict", raw_body=b"")
    check("empty body: 400", status == 400, f"status {status}")

    status, _, _ = call("POST", "/api/predict", raw_body=b"[]")
    check("JSON array instead of an object: 422", status == 422, f"status {status}")

    try:
        status, text, _ = call("POST", "/api/predict", raw_body=b'{"x":"' + b"A" * 20000 + b'"}')
        check("oversized body (20 KB): 413 with a JSON message",
              status == 413 and as_json(text) is not None, f"status {status}")
    except (urllib.error.URLError, ConnectionError, OSError) as error:
        skip("oversized body", f"connection closed by the server: {error}")

    status, text, _ = call("GET", "/api/nothing-here")
    check("unknown URL: 404 as JSON", status == 404 and as_json(text) is not None, f"status {status}")

    status, text, _ = call("GET", "/api/predict")
    check("wrong method (GET on /predict): 405 as JSON",
          status == 405 and as_json(text) is not None, f"status {status}")

    print("--- Safety")
    leaks = [(where, marker) for where, text in error_texts for marker in LEAK_MARKERS if marker in text]
    check(f"no file paths or stack traces in any of the {len(error_texts)} error responses",
          not leaks, str(leaks[:3]))

    _, _, head = call("GET", "/api/health", headers={"Origin": "http://localhost:5173"})
    check("CORS: allowed for http://localhost:5173",
          head.get("access-control-allow-origin") == "http://localhost:5173", str(head.get("access-control-allow-origin")))

    _, _, head = call("GET", "/api/health", headers={"Origin": "http://evil.example"})
    check("CORS: NOT allowed for an unknown website",
          "access-control-allow-origin" not in head, str(head.get("access-control-allow-origin")))

    print()
    print(f"Result: {passed} passed, {failed} failed, {skipped} skipped.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())