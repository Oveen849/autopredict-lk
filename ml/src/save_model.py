"""
Phase 5 (part 2): Train the FINAL model and save everything the API needs.
Run from the 'ml' folder:  python src/save_model.py
"""

import json
import platform
from datetime import date

import joblib
import numpy as np
import pandas as pd
import sklearn

from features import (CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES,
                      RANDOM_STATE, TARGET, TEST_SIZE, split_data)
from predict import engine_support, year_support
from preprocessing import (ML_DIR, MAX_ENGINE_CC, MAX_PRICE_LAKHS, MIN_ADS_PER_MODEL,
                           MIN_ENGINE_CC, MIN_PRICE_LAKHS, MIN_YEAR, REFERENCE_YEAR,
                           load_and_clean)
from train import build_model_pipeline, evaluate, get_models

WINNER = "Random Forest"
MODEL_DIR = ML_DIR / "saved_models"
MODEL_PATH = MODEL_DIR / "price_model.joblib"
METADATA_PATH = MODEL_DIR / "model_metadata.json"
CATALOG_PATH = MODEL_DIR / "vehicle_catalog.json"

# ---- Validation rules (change them here, in one place) ---------------------
RELIABLE_MIN_ADS = 100     # vehicle with fewer adverts = "limited data" warning
MIN_SUPPORT = 3            # fewer matching adverts than this = input REJECTED
WARN_SUPPORT = 10          # fewer than this (but at least MIN_SUPPORT) = WARNING
YEAR_TOLERANCE = 1         # a year counts adverts within +/- 1 year
ENGINE_TOLERANCE = 0.05    # an engine size counts adverts within +/- 5%


def round_scores(scores):
    return {name: round(float(value), 4) for name, value in scores.items()}


def measure_honest_scores(clean):
    """
    Train on 80%, test on the hidden 20%.
    Also score the test cars that have NO identical twin in the training data.
    """
    X_train, X_test, y_train, y_test = split_data(clean)
    pipeline = build_model_pipeline(get_models()[WINNER])
    pipeline.fit(X_train, y_train)
    predicted = pipeline.predict(X_test)

    train_full = X_train.assign(price=y_train).drop_duplicates()
    test_full = X_test.assign(price=y_test)
    merged = test_full.merge(train_full, on=FEATURES + ["price"], how="left", indicator=True)
    has_twin = (merged["_merge"] == "both").to_numpy()

    all_scores = evaluate(y_test, predicted)
    no_twin_scores = evaluate(y_test.to_numpy()[~has_twin], predicted[~has_twin])
    return len(X_train), len(X_test), all_scores, no_twin_scores, int(has_twin.sum())


def build_catalog(clean):
    """
    For every brand and model family: how many adverts support each value.
    Values with fewer than MIN_SUPPORT adverts are NOT offered as supported.
    """
    catalog = {}
    for (brand, model), group in clean.groupby(["brand", "model"]):
        year_counts = {int(k): int(v) for k, v in group["year"].value_counts().items()}
        engine_counts = {float(k): int(v) for k, v in group["engine_cc"].value_counts().items()}
        fuel_counts = {str(k): int(v) for k, v in group["fuel_type"].value_counts().items()}
        transmission_counts = {str(k): int(v) for k, v in group["transmission"].value_counts().items()}

        # Years with enough nearby adverts
        supported_years = [
            year for year in range(min(year_counts), max(year_counts) + 1)
            if year_support(year_counts, year, YEAR_TOLERANCE) >= MIN_SUPPORT
        ] or sorted(year_counts)

        # Most common engine sizes (used as hints in the form)
        by_count = sorted(engine_counts.items(), key=lambda item: -item[1])
        engine_suggestions = [cc for cc, n in by_count if n >= WARN_SUPPORT][:8]
        if not engine_suggestions:
            engine_suggestions = [cc for cc, _ in by_count[:3]]

        catalog.setdefault(brand, {})[model] = {
            "ads": int(len(group)),
            "reliability": "good" if len(group) >= RELIABLE_MIN_ADS else "limited",
            "year_min": supported_years[0],
            "year_max": supported_years[-1],
            "year_counts": {str(k): v for k, v in sorted(year_counts.items())},
            "engine_counts": {str(k): v for k, v in sorted(engine_counts.items())},
            "engine_suggestions": engine_suggestions,
            "fuel_counts": fuel_counts,
            "fuel_types": sorted(k for k, v in fuel_counts.items() if v >= MIN_SUPPORT),
            "transmission_counts": transmission_counts,
            "transmissions": sorted(k for k, v in transmission_counts.items() if v >= MIN_SUPPORT),
        }
    return catalog


if __name__ == "__main__":
    MODEL_DIR.mkdir(exist_ok=True)

    clean, _ = load_and_clean()
    print(f"Clean data: {len(clean)} cars\n")

    # ---- 1. Honest scores from a hidden test set ----
    print("Measuring honest scores on hidden test cars ...")
    n_train, n_test, all_scores, no_twin_scores, twin_count = measure_honest_scores(clean)
    print(f"  All test cars:     R2 = {all_scores['R2']:.3f} | MAE = {all_scores['MAE']:.2f} lakhs")
    print(f"  Without twins:     R2 = {no_twin_scores['R2']:.3f} | MAE = {no_twin_scores['MAE']:.2f} lakhs\n")

    # ---- 2. Train the FINAL model on all cars ----
    print("Training the final model on all cars ...")
    final_model = build_model_pipeline(get_models()[WINNER])
    final_model.fit(clean[FEATURES], clean[TARGET])

    # ---- 3. Save the model ----
    joblib.dump(final_model, MODEL_PATH, compress=3)
    size_mb = MODEL_PATH.stat().st_size / (1024 * 1024)
    print(f"Saved model:    {MODEL_PATH.name} ({size_mb:.1f} MB)")

    # ---- 4. Save the catalog of supported vehicles ----
    catalog = build_catalog(clean)
    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=1, ensure_ascii=False)
    families = sum(len(models) for models in catalog.values())
    print(f"Saved catalog:  {CATALOG_PATH.name} ({len(catalog)} brands, {families} model families)")

    excluded = sum(
        (len(info["fuel_counts"]) - len(info["fuel_types"]))
        + (len(info["transmission_counts"]) - len(info["transmissions"]))
        for models in catalog.values() for info in models.values()
    )
    print(f"Rare fuel/transmission values excluded as unsupported: {excluded}")

    # ---- 5. Save the metadata ----
    metadata = {
        "model_name": WINNER,
        "trained_on": date.today().isoformat(),
        "random_state": RANDOM_STATE,
        "currency": "LKR",
        "target": {
            "column": TARGET,
            "unit": "lakhs (1 lakh = Rs. 100,000)",
            "model_learns_log_of_price": True,
        },
        "reference_year": REFERENCE_YEAR,
        "features": {
            "categorical": CATEGORICAL_FEATURES,
            "numeric": NUMERIC_FEATURES,
            "all": FEATURES,
        },
        "training_data": {
            "source_file": "car_price_dataset.csv",
            "price_type": "asking prices from online adverts, not confirmed sale prices",
            "listing_period": "2024-12-03 to 2025-02-05",
            "rows_used": int(len(clean)),
            "model_families": families,
        },
        "cleaning_rules": {
            "removed_duplicate_adverts": True,
            "used_cars_without_lease_only": True,
            "min_year": MIN_YEAR,
            "price_range_lakhs": [MIN_PRICE_LAKHS, MAX_PRICE_LAKHS],
            "engine_range_cc": [MIN_ENGINE_CC, MAX_ENGINE_CC],
            "min_ads_per_model_family": MIN_ADS_PER_MODEL,
        },
        "validation_rules": {
            "min_support": MIN_SUPPORT,
            "warn_support": WARN_SUPPORT,
            "year_tolerance_years": YEAR_TOLERANCE,
            "engine_tolerance": ENGINE_TOLERANCE,
            "reliable_min_family_ads": RELIABLE_MIN_ADS,
        },
        "evaluation": {
            "train_rows": n_train,
            "test_rows": n_test,
            "test_split": TEST_SIZE,
            "all_test_cars": round_scores(all_scores),
            "test_cars_without_twin_in_training": round_scores(no_twin_scores),
            "test_cars_with_twin": twin_count,
            "note": "Quote the 'without twin' scores as the cautious accuracy figure.",
        },
        "limitations": [
            "Mileage is not used: the dataset's mileage column was found to be calculated from age.",
            "Vehicle condition, trim level and options are not known to the model.",
            "Learned from asking prices in adverts from Dec 2024 to Feb 2025; the market has changed since.",
            "Model variants are grouped into families (for example all Wagon R variants).",
            "Families with fewer than 100 adverts are marked 'limited' and are less reliable.",
            "A fuel type, transmission, year or engine size needs at least 3 supporting adverts to be accepted.",
        ],
        "library_versions": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
    }
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"Saved metadata: {METADATA_PATH.name}")

    # ---- 6. Safety check: load from disk and compare ----
    reloaded = joblib.load(MODEL_PATH)
    sample = clean[FEATURES].head(5)
    same = np.allclose(final_model.predict(sample), reloaded.predict(sample))
    print(f"\nReloaded model gives identical predictions to the one in memory: {same}")