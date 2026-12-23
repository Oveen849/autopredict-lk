"""
Sends test predictions to the REAL running API so the dashboard has something to show.
These are test predictions made by this script, not real users. The vehicles are chosen
in proportion to how common they are in the training data.

Run (Flask must be running), from the 'backend' folder:
    python tools\make_test_predictions.py 80
"""

import json
import random
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:5000/api"


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=15) as response:
        return json.load(response)


def post(path, payload):
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 60

    families = []
    for brand in get("/vehicles/brands")["brands"]:
        data = get("/vehicles/models?brand=" + urllib.parse.quote(brand))
        for item in data["models"]:
            families.append((brand, item))

    weights = [item["ads"] for _, item in families]
    accepted = rejected = 0
    for _ in range(count):
        brand, item = random.choices(families, weights=weights)[0]
        payload = {
            "brand": brand,
            "model": item["name"],
            "year": random.randint(item["year_min"], item["year_max"]),
            "engine_cc": random.choice(item["engine_suggestions"]),
            "transmission": random.choice(item["transmissions"]),
            "fuel_type": random.choice(item["fuel_types"]),
        }
        if post("/predict", payload) == 200:
            accepted += 1
        else:
            rejected += 1

    print(f"Sent {count} test predictions: {accepted} accepted, {rejected} rejected.")


if __name__ == "__main__":
    main()