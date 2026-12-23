"""
Phase 4: Train four models and compare them.
Run from the 'ml' folder:  python src/train.py

Nothing is saved to disk here except a results table and a chart.
In Phase 5 we pick the winner and save it.
"""

import time

import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from features import RANDOM_STATE, build_preprocessor, split_data
from preprocessing import REPORTS_DIR, load_and_clean


def get_models():
    """The four models we compare. random_state makes results repeatable."""
    return {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(
            max_depth=10, min_samples_leaf=5, random_state=RANDOM_STATE
        ),
        "Random Forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=2, n_jobs=-1, random_state=RANDOM_STATE
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=300, learning_rate=0.05, max_depth=4, random_state=RANDOM_STATE
        ),
    }


def build_model_pipeline(estimator):
    """
    One object that does everything:
      raw columns -> encoding and scaling -> model -> price in lakhs.
    The model learns log(price) and exp() turns its answer back into lakhs.
    Phase 6 will load this exact object, so training and prediction match.
    """
    steps = Pipeline([
        ("preprocess", build_preprocessor()),
        ("model", estimator),
    ])
    return TransformedTargetRegressor(regressor=steps, func=np.log, inverse_func=np.exp)


def evaluate(y_true, y_pred):
    """Return the error numbers for one set of predictions (all in lakhs)."""
    mse = mean_squared_error(y_true, y_pred)
    typical_pct_error = np.median(np.abs(y_true - y_pred) / y_true) * 100
    return {
        "MAE": mean_absolute_error(y_true, y_pred),
        "MSE": mse,
        "RMSE": np.sqrt(mse),
        "R2": r2_score(y_true, y_pred),
        "Typical % error": typical_pct_error,
    }


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")  # Save charts to files, do not open windows
    import matplotlib.pyplot as plt

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)

    clean, _ = load_and_clean()
    X_train, X_test, y_train, y_test = split_data(clean)
    print(f"Training on {len(X_train)} cars, testing on {len(X_test)} unseen cars.\n")

    cv = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    results = []

    for name, estimator in get_models().items():
        print(f"Training: {name} ...", end=" ", flush=True)
        started = time.time()

        pipeline = build_model_pipeline(estimator)

        # 5-fold cross-validation on the TRAINING data only
        cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="r2")

        # Final training, then scoring on both train and test data
        pipeline.fit(X_train, y_train)
        train_scores = evaluate(y_train, pipeline.predict(X_train))
        test_scores = evaluate(y_test, pipeline.predict(X_test))

        results.append({
            "Model": name,
            "Train R2": train_scores["R2"],
            "Test R2": test_scores["R2"],
            "CV R2 mean": cv_scores.mean(),
            "CV R2 std": cv_scores.std(),
            "Test MAE": test_scores["MAE"],
            "Test MSE": test_scores["MSE"],
            "Test RMSE": test_scores["RMSE"],
            "Test typical % error": test_scores["Typical % error"],
        })
        print(f"done in {time.time() - started:.0f} seconds")

    table = pd.DataFrame(results)
    table["Overfit gap (Train R2 - Test R2)"] = table["Train R2"] - table["Test R2"]

    print("\n=== MODEL COMPARISON (errors are in lakhs; 1 lakh = Rs. 100,000) ===")
    print(table.round(3).to_string(index=False))

    print("\n=== TYPICAL ERROR IN RUPEES (test data) ===")
    for _, row in table.iterrows():
        print(f"{row['Model']:<20} MAE = Rs. {row['Test MAE'] * 100_000:,.0f}   "
              f"RMSE = Rs. {row['Test RMSE'] * 100_000:,.0f}")

    REPORTS_DIR.mkdir(exist_ok=True)
    table.to_csv(REPORTS_DIR / "model_comparison.csv", index=False)

    # ---- Chart: compare models ----
    names = table["Model"]
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))

    axes[0].bar(x - 0.2, table["Test MAE"], width=0.4, label="MAE", color="#4C78A8")
    axes[0].bar(x + 0.2, table["Test RMSE"], width=0.4, label="RMSE", color="#F58518")
    axes[0].set_title("Test error (lakhs) - lower is better")
    axes[0].legend()

    axes[1].bar(x - 0.2, table["Train R2"], width=0.4, label="Train", color="#54A24B")
    axes[1].bar(x + 0.2, table["Test R2"], width=0.4, label="Test", color="#B279A2")
    axes[1].set_title("R2 score - higher is better")
    axes[1].set_ylim(0, 1.05)
    axes[1].legend()

    axes[2].bar(x, table["CV R2 mean"], yerr=table["CV R2 std"], capsize=5, color="#72B7B2")
    axes[2].set_title("Cross-validation R2 (5 folds)")
    axes[2].set_ylim(0, 1.05)

    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "05_model_comparison.png", dpi=120)
    plt.close(fig)

    print(f"\nSaved: {REPORTS_DIR / 'model_comparison.csv'}")
    print(f"Saved: {REPORTS_DIR / '05_model_comparison.png'}")