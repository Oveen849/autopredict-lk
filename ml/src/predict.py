"""
Load the saved model and make SAFE predictions.

The checks below make sure unsupported or unreasonable inputs are rejected
with a clear message instead of silently giving a misleading price.

Run a demo:  python src/predict.py
"""

import json
import math
from pathlib import Path

import joblib
import pandas as pd

ML_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = ML_DIR / "saved_models"
MODEL_PATH = MODEL_DIR / "price_model.joblib"
METADATA_PATH = MODEL_DIR / "model_metadata.json"
CATALOG_PATH = MODEL_DIR / "vehicle_catalog.json"

REQUIRED_FIELDS = ["brand", "model", "year", "engine_cc", "transmission", "fuel_type"]


class PredictionInputError(ValueError):
    """Raised when the user's input is missing, invalid or unsupported."""

    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


# ---- Small helper functions --------------------------------------------------
def _clean_text(value):
    """' toyota  aqua ' -> 'TOYOTA AQUA'"""
    return " ".join(str(value).strip().upper().split())


def _to_whole_number(value):
    """Accepts 2015 or '2015'. Rejects 'abc', 2015.5, True, NaN."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or not number.is_integer():
        return None
    return int(number)


def _to_number(value):
    """Accepts 1500 or '1500'. Rejects text, True, NaN, infinity."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _format_years(years):
    """[2012, 2013, 2014, 2016] -> '2012-2014, 2016'"""
    if not years:
        return "none"
    years = sorted(years)
    parts, start, previous = [], years[0], years[0]
    for year in years[1:]:
        if year == previous + 1:
            previous = year
            continue
        parts.append(str(start) if start == previous else f"{start}-{previous}")
        start = previous = year
    parts.append(str(start) if start == previous else f"{start}-{previous}")
    return ", ".join(parts)


def year_support(year_counts, year, tolerance):
    """How many adverts of this vehicle are within +/- tolerance years of 'year'."""
    return sum(n for y, n in year_counts.items() if abs(int(y) - year) <= tolerance)


def engine_support(engine_counts, engine_cc, tolerance):
    """How many adverts of this vehicle have an engine within +/- tolerance (%) of engine_cc."""
    return sum(
        n for cc, n in engine_counts.items()
        if abs(float(cc) - engine_cc) <= tolerance * engine_cc
    )


# ---- The predictor -----------------------------------------------------------
class VehiclePredictor:
    def __init__(self):
        # The model is loaded ONCE here, not on every request.
        self.model = joblib.load(MODEL_PATH)
        with open(METADATA_PATH, encoding="utf-8") as f:
            self.metadata = json.load(f)
        with open(CATALOG_PATH, encoding="utf-8") as f:
            self.catalog = json.load(f)
        self.features = self.metadata["features"]["all"]
        self.reference_year = self.metadata["reference_year"]
        self.rules = self.metadata["validation_rules"]

    # ---- Lists for the website dropdowns ----
    def brands(self):
        return sorted(self.catalog)

    def supported_years(self, family):
        """Years that pass the year check for this vehicle (family = its catalog entry)."""
        rules = self.rules
        return [
            year
            for year in range(family["year_min"], family["year_max"] + 1)
            if year_support(family["year_counts"], year, rules["year_tolerance_years"])
            >= rules["min_support"]
        ]

    def models_for(self, brand):
        return sorted(self.catalog.get(_clean_text(brand), {}))

    # ---- Input checking ----
    def validate(self, data):
        """Returns (clean_vehicle_dict, warnings). Raises PredictionInputError."""
        if not isinstance(data, dict):
            raise PredictionInputError(["The request must be a JSON object."])

        missing = [name for name in REQUIRED_FIELDS if data.get(name) in (None, "")]
        if missing:
            raise PredictionInputError([f"'{name}' is required." for name in missing])

        rules = self.rules
        min_support = rules["min_support"]
        warn_support = rules["warn_support"]

        errors, warnings = [], []
        brand = _clean_text(data["brand"])
        model = _clean_text(data["model"])
        transmission = _clean_text(data["transmission"])
        fuel_type = _clean_text(data["fuel_type"])

        # Brand and model must be ones the model has learned
        family = None
        if brand not in self.catalog:
            errors.append(f"Brand '{brand}' is not supported.")
        elif model not in self.catalog[brand]:
            errors.append(f"Model '{model}' is not supported for brand '{brand}'.")
        else:
            family = self.catalog[brand][model]

        # Year
        year = _to_whole_number(data["year"])
        if year is None:
            errors.append("'year' must be a whole number such as 2015.")
        elif family:
            support = year_support(family["year_counts"], year, rules["year_tolerance_years"])
            if support < min_support:
                errors.append(
                    f"Year {year} is not supported for {brand} {model}. "
                    f"Supported years: {_format_years(self.supported_years(family))}."
                )
            elif support < warn_support:
                warnings.append(
                    f"Only {support} adverts were found for {brand} {model} around the year "
                    f"{year}, so this estimate is less reliable."
                )

        # Engine size
        engine_cc = _to_number(data["engine_cc"])
        if engine_cc is None:
            errors.append("'engine_cc' must be a number such as 1500.")
        elif family:
            support = engine_support(family["engine_counts"], engine_cc, rules["engine_tolerance"])
            if support < min_support:
                common = ", ".join(f"{cc:g}" for cc in family["engine_suggestions"])
                errors.append(
                    f"Engine size {engine_cc:g} cc is not supported for {brand} {model}. "
                    f"Common sizes: {common} cc."
                )
            elif support < warn_support:
                warnings.append(
                    f"Only {support} adverts were found for {brand} {model} with an engine "
                    f"close to {engine_cc:g} cc, so this estimate is less reliable."
                )

        # Transmission and fuel type: need enough adverts for this exact vehicle
        if family:
            checks = (
                ("Transmission", transmission, family["transmission_counts"], family["transmissions"]),
                ("Fuel type", fuel_type, family["fuel_counts"], family["fuel_types"]),
            )
            for label, value, counts, allowed in checks:
                support = counts.get(value, 0)
                if support < min_support:
                    errors.append(
                        f"{label} '{value}' is not supported for {brand} {model}. "
                        f"Supported: {', '.join(allowed)}."
                    )
                elif support < warn_support:
                    warnings.append(
                        f"{label} '{value}' is uncommon for {brand} {model} "
                        f"(only {support} adverts), so this estimate is less reliable."
                    )

        if errors:
            raise PredictionInputError(errors)

        if family["reliability"] == "limited":
            warnings.append(
                f"Limited data: this model was learned from only {family['ads']} adverts "
                f"for {brand} {model}, so this estimate is less reliable."
            )

        vehicle = {
            "brand": brand, "model": model, "year": year,
            "engine_cc": engine_cc, "transmission": transmission, "fuel_type": fuel_type,
        }
        return vehicle, warnings

    # ---- Prediction ----
    def predict(self, data):
        vehicle, warnings = self.validate(data)
        age = self.reference_year - vehicle["year"]

        row = pd.DataFrame([{
            "brand": vehicle["brand"],
            "model": vehicle["model"],
            "transmission": vehicle["transmission"],
            "fuel_type": vehicle["fuel_type"],
            "age": age,
            "engine_cc": vehicle["engine_cc"],
        }])[self.features]

        price_lakhs = float(self.model.predict(row)[0])
        price_lkr = int(round(price_lakhs * 100_000, -4))   # nearest Rs. 10,000

        return {
            "success": True,
            "predicted_price": price_lkr,
            "currency": "LKR",
            "message": "Estimated vehicle market price",
            "warnings": warnings,
            "vehicle": vehicle,
            "note": ("This is an estimate based on asking prices in online adverts from "
                     "Dec 2024 to Feb 2025. It is not a guaranteed selling price."),
        }


def example_input(predictor, brand, model):
    """Build a realistic example from the MOST COMMON values in the data."""
    family = predictor.catalog[brand][model]

    def most_common(counts):
        return max(counts, key=counts.get)

    return {
        "brand": brand,
        "model": model,
        "year": int(most_common(family["year_counts"])),
        "engine_cc": family["engine_suggestions"][0],
        "transmission": most_common(family["transmission_counts"]),
        "fuel_type": most_common(family["fuel_counts"]),
    }


# ---------------------------------------------------------------------------
# Demo:  python src/predict.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    predictor = VehiclePredictor()

    aqua = example_input(predictor, "TOYOTA", "AQUA")
    alto = example_input(predictor, "SUZUKI", "ALTO")
    wagon = example_input(predictor, "SUZUKI", "WAGON R")
    premio = example_input(predictor, "TOYOTA", "PREMIO")
    vitz = example_input(predictor, "TOYOTA", "VITZ")

    cases = [
        ("Valid: Toyota Aqua", aqua),
        ("Valid: Suzuki Alto", alto),
        ("Valid: Premio", premio),
        ("Valid: Wagon R", wagon),
        ("Valid but limited data: Nissan Leaf", example_input(predictor, "NISSAN", "LEAF")),
        ("Valid, lower-case text", dict(aqua, brand="toyota", model="aqua")),
        ("EXPECT WARNING: Premio diesel (rare)", dict(premio, fuel_type="DIESEL")),
        ("EXPECT WARNING: Premio 2000 cc (rare)", dict(premio, engine_cc=2000)),
        ("EXPECT WARNING: Vitz manual (rare)", dict(vitz, transmission="MANUAL")),
        ("INVALID: missing fuel_type", {k: v for k, v in aqua.items() if k != "fuel_type"}),
        ("INVALID: unknown brand", dict(aqua, brand="TESLA")),
        ("INVALID: unknown model", dict(aqua, model="SOME NEW MODEL")),
        ("INVALID: Aqua from 2023", dict(aqua, year=2023)),
        ("INVALID: Aqua from 2019", dict(aqua, year=2019)),
        ("INVALID: year is text", dict(aqua, year="abc")),
        ("INVALID: engine 9000 cc", dict(aqua, engine_cc=9000)),
        ("INVALID: Aqua 1000 cc", dict(aqua, engine_cc=1000)),
        ("INVALID: Wagon R 1300 cc", dict(wagon, engine_cc=1300)),
        ("INVALID: electric Alto", dict(alto, fuel_type="ELECTRIC")),
        ("INVALID: electric Aqua", dict(aqua, fuel_type="ELECTRIC")),
        ("INVALID: manual Aqua", dict(aqua, transmission="MANUAL")),
        ("INVALID: not a JSON object", "hello"),
    ]

    for title, payload in cases:
        print(f"--- {title}")
        try:
            result = predictor.predict(payload)
            vehicle = result["vehicle"]
            print(f"    {vehicle['brand']} {vehicle['model']} {vehicle['year']}, "
                  f"{vehicle['engine_cc']:g} cc, {vehicle['fuel_type']}, {vehicle['transmission']}")
            print(f"    Estimated price: Rs. {result['predicted_price']:,}")
            for warning in result["warnings"]:
                print(f"    Warning: {warning}")
        except PredictionInputError as error:
            for message in error.errors:
                print(f"    REJECTED: {message}")
        print()