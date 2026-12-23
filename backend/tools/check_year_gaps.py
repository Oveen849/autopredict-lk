"""
Finds years that lie INSIDE a vehicle's supported year range but would still be rejected.
Does not change the database.

Run from the 'backend' folder:
    python tools/check_year_gaps.py
"""

import sys
from pathlib import Path

# Let Python find the backend files (config, services, ...)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.predictor_service import PredictionInputError, get_predictor  # noqa: E402

predictor = get_predictor()
gaps = {}
checked = 0

for brand, models in predictor.catalog.items():
    for model, info in models.items():
        for year in range(info["year_min"], info["year_max"] + 1):
            checked += 1
            payload = {
                "brand": brand,
                "model": model,
                "year": year,
                "engine_cc": info["engine_suggestions"][0],
                "transmission": info["transmissions"][0],
                "fuel_type": info["fuel_types"][0],
            }
            try:
                predictor.validate(payload)
            except PredictionInputError as error:
                if any(message.startswith("Year ") for message in error.errors):
                    gaps.setdefault(f"{brand} {model}", []).append(year)

print(f"Checked {checked} vehicle-year combinations.")
if gaps:
    print(f"{len(gaps)} vehicles have rejected years inside their range:")
    for name, years in sorted(gaps.items()):
        print(f"  {name}: {years}")
else:
    print("No gaps found: every year in each range is accepted.")