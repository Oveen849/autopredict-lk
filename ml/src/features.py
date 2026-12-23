"""
Phase 3 (part 2): Choose features, split the data, build the preprocessing pipeline.

train.py and predict.py will import from here, so training and prediction
always use the SAME features and the SAME preprocessing.

Run from the 'ml' folder:  python src/features.py
"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from preprocessing import load_and_clean

# ---- Settings --------------------------------------------------------------
RANDOM_STATE = 42    # Same random split every time we run (reproducible)
TEST_SIZE = 0.2      # 20% of cars are kept hidden for testing

CATEGORICAL_FEATURES = ["brand", "model", "transmission", "fuel_type"]
NUMERIC_FEATURES = ["age", "engine_cc"]
FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES
TARGET = "price_lakhs"


def split_data(df):
    """Split into training and test sets. Returns X_train, X_test, y_train, y_test."""
    X = df[FEATURES]
    y = df[TARGET]

    # 'stratify' makes sure every model family appears in BOTH train and test
    # in the same proportion (so Leaf is not accidentally all in one set).
    strata = df["brand"] + "|" + df["model"]

    return train_test_split(
        X, y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=strata,
    )


def build_preprocessor():
    """
    Turns raw feature columns into numbers:
      - text columns  -> one-hot encoding (0/1 columns)
      - number columns -> scaled to similar sizes
    handle_unknown='ignore' means an unseen category will not crash the program.
    """
    return ColumnTransformer(
        transformers=[
            ("categories", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
             CATEGORICAL_FEATURES),
            ("numbers", StandardScaler(), NUMERIC_FEATURES),
        ]
    )


# ---------------------------------------------------------------------------
# Test run:  python src/features.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pd.set_option("display.width", 200)

    clean, _ = load_and_clean()
    X_train, X_test, y_train, y_test = split_data(clean)

    print("=== SPLIT ===")
    print("Total rows:    ", len(clean))
    print("Training rows: ", len(X_train))
    print("Test rows:     ", len(X_test))
    print(f"Average price (lakhs) - train: {y_train.mean():.2f} | test: {y_test.mean():.2f}")

    families_train = set(zip(X_train["brand"], X_train["model"]))
    families_test = set(zip(X_test["brand"], X_test["model"]))
    print("Model families in test but NOT in train:", families_test - families_train, "\n")

    # Learn from TRAINING data only, then apply to both
    preprocessor = build_preprocessor()
    X_train_ready = preprocessor.fit_transform(X_train)
    X_test_ready = preprocessor.transform(X_test)

    names = preprocessor.get_feature_names_out()
    print("=== AFTER ENCODING AND SCALING ===")
    print("Train shape:", X_train_ready.shape)
    print("Test shape: ", X_test_ready.shape)
    print("Total number columns the model will see:", len(names))
    print("First 8 columns:", list(names[:8]))
    print("Last 4 columns: ", list(names[-4:]))
    print("Any missing numbers in train?", bool(np.isnan(X_train_ready).any()), "\n")

    # ---- Unseen category test: must not crash ----
    unseen = pd.DataFrame([{
        "brand": "TOYOTA", "model": "SOME NEW MODEL", "transmission": "AUTOMATIC",
        "fuel_type": "PETROL", "age": 5, "engine_cc": 1500,
    }])
    row = preprocessor.transform(unseen)
    model_cols = [i for i, n in enumerate(names) if n.startswith("categories__model_")]
    print("=== UNSEEN MODEL TEST ===")
    print("Did not crash. Model columns switched on:", row[0, model_cols].sum())