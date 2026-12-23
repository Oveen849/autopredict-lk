"""
Phase 5 (part 1): Look closely at the winning model (Random Forest).
Run from the 'ml' folder:  python src/evaluate.py

Nothing is saved except charts. We save the final model in part 2.
"""

import numpy as np
import pandas as pd

from features import FEATURES, split_data
from preprocessing import REPORTS_DIR, load_and_clean
from train import build_model_pipeline, evaluate, get_models

WINNER = "Random Forest"


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")  # Save charts to files, do not open windows
    import matplotlib.pyplot as plt

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.max_rows", 300)

    REPORTS_DIR.mkdir(exist_ok=True)

    clean, _ = load_and_clean()
    X_train, X_test, y_train, y_test = split_data(clean)

    pipeline = build_model_pipeline(get_models()[WINNER])
    pipeline.fit(X_train, y_train)
    predicted = pipeline.predict(X_test)

    # One table with everything about each test car
    results = X_test.copy()
    results["variant"] = clean.loc[X_test.index, "variant"]
    results["year"] = clean.loc[X_test.index, "year"]
    results["actual"] = y_test
    results["predicted"] = predicted
    results["abs_error"] = (results["predicted"] - results["actual"]).abs()
    results["pct_error"] = results["abs_error"] / results["actual"] * 100

    # ---- 1. Overall ---------------------------------------------------------
    scores = evaluate(y_test, predicted)
    print(f"=== OVERALL ({WINNER}, {len(results)} unseen test cars) ===")
    for name, value in scores.items():
        print(f"{name:<18} {value:.3f}")
    print()
    for limit in (5, 10, 20):
        share = (results["pct_error"] <= limit).mean() * 100
        print(f"Predictions within {limit:>2}% of the real asking price: {share:.1f}%")
    print()

    # ---- 2. By model family (weakest first) --------------------------------
    by_family = (
        results.groupby(["brand", "model"])
        .agg(test_cars=("actual", "size"),
             MAE_lakhs=("abs_error", "mean"),
             median_pct_error=("pct_error", "median"))
        .round(2)
        .sort_values("median_pct_error", ascending=False)
    )
    print("=== ERROR BY MODEL FAMILY (weakest first) ===")
    print(by_family, "\n")

    # ---- 3. By age ------------------------------------------------------------
    results["age_group"] = pd.cut(
        results["age"], bins=[0, 5, 10, 15, 20, 40],
        labels=["1-5 yrs", "6-10 yrs", "11-15 yrs", "16-20 yrs", "21+ yrs"],
    )
    by_age = (
        results.groupby("age_group", observed=True)
        .agg(test_cars=("actual", "size"),
             MAE_lakhs=("abs_error", "mean"),
             median_pct_error=("pct_error", "median"))
        .round(2)
    )
    print("=== ERROR BY VEHICLE AGE ===")
    print(by_age, "\n")

    # ---- 4. Worst predictions -----------------------------------------------
    worst = results.sort_values("pct_error", ascending=False).head(10)
    print("=== 10 WORST PREDICTIONS (lakhs) ===")
    print(worst[["brand", "model", "variant", "year", "engine_cc", "fuel_type",
                 "actual", "predicted", "pct_error"]].round(1).to_string(index=False), "\n")

    # ---- 5. Twin-advert check (is the score too good to be true?) -----------
    train_full = X_train.assign(price=y_train).drop_duplicates()
    test_full = X_test.assign(price=y_test)
    merged = test_full.merge(train_full, on=FEATURES + ["price"], how="left", indicator=True)
    has_twin = (merged["_merge"] == "both").to_numpy()

    print("=== TWIN-ADVERT CHECK ===")
    print(f"Test cars with an identical twin in the training data "
          f"(same details AND same price): {has_twin.sum()} of {len(has_twin)} "
          f"({has_twin.mean() * 100:.1f}%)")
    if (~has_twin).sum() > 0:
        no_twin = evaluate(y_test.to_numpy()[~has_twin], predicted[~has_twin])
        print(f"Score on test cars WITHOUT a twin ({(~has_twin).sum()} cars):")
        print(f"  R2 = {no_twin['R2']:.3f} | MAE = {no_twin['MAE']:.2f} lakhs | "
              f"typical % error = {no_twin['Typical % error']:.2f}")
    print()

    # ---- Chart 6: predicted vs actual + error spread ------------------------
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].scatter(results["actual"], results["predicted"], s=8, alpha=0.4, color="#4C78A8")
    top = max(results["actual"].max(), results["predicted"].max())
    axes[0].plot([0, top], [0, top], color="#E45756", linestyle="--", label="Perfect prediction")
    axes[0].set_xlabel("Actual asking price (lakhs)")
    axes[0].set_ylabel("Predicted price (lakhs)")
    axes[0].set_title("Predicted vs actual (test cars)")
    axes[0].legend()

    axes[1].hist(results["predicted"] - results["actual"], bins=60, color="#54A24B")
    axes[1].axvline(0, color="#E45756", linestyle="--")
    axes[1].set_xlabel("Prediction minus actual (lakhs)")
    axes[1].set_ylabel("Number of cars")
    axes[1].set_title("Spread of mistakes")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "06_predicted_vs_actual.png", dpi=120)
    plt.close(fig)

    # ---- Chart 7: what the forest relies on ---------------------------------
    fitted = pipeline.regressor_
    names = fitted.named_steps["preprocess"].get_feature_names_out()
    importance = pd.Series(fitted.named_steps["model"].feature_importances_, index=names)
    importance.index = [n.replace("categories__", "").replace("numbers__", "") for n in importance.index]
    top15 = importance.sort_values(ascending=False).head(15).sort_values()

    print("=== TOP 15 INPUT COLUMNS THE FOREST RELIES ON ===")
    print(top15.sort_values(ascending=False).round(3), "\n")

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(top15.index, top15.values, color="#B279A2")
    ax.set_title("What the Random Forest relies on most")
    ax.set_xlabel("Importance")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "07_feature_importance.png", dpi=120)
    plt.close(fig)

    print(f"Charts saved in: {REPORTS_DIR}")