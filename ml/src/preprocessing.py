"""
Phase 3: Clean the dataset and draw first charts.

Other scripts (train.py later) will import load_and_clean() from here,
so training and prediction always use the SAME cleaning rules.

Run from the 'ml' folder:  python src/preprocessing.py
"""

from pathlib import Path
import pandas as pd

# ---- Settings (change these here, in one place) ---------------------------
ML_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = ML_DIR / "dataset" / "car_price_dataset.csv"
REPORTS_DIR = ML_DIR / "reports"

REFERENCE_YEAR = 2025      # Year the adverts were collected. Age = 2025 - year.
MIN_YEAR = 1995            # Remove very old / classic cars
MIN_PRICE_LAKHS = 5        # Remove unrealistically cheap adverts
MAX_PRICE_LAKHS = 400      # Remove extreme luxury cars (too rare to learn from)
MIN_ENGINE_CC = 500
MAX_ENGINE_CC = 4500
MIN_ADS_PER_MODEL = 30     # A model family needs at least this many ads to be kept

# Model names that are TWO words. Everything else uses its first word as the family.
# Example: 'WAGON R STINGRAY' -> 'WAGON R',  'FIT GP5' -> 'FIT'
TWO_WORD_FAMILIES = (
    "WAGON R", "N BOX", "N WGN", "LAND CRUISER", "RANGE ROVER",
    "FIT SHUTTLE", "FIT ARIA",
)


def get_family(model):
    """Turn a detailed model name into its family name."""
    for name in TWO_WORD_FAMILIES:
        if model == name or model.startswith(name + " "):
            return name
    return model.split(" ")[0]


def load_raw():
    """Read the raw CSV file exactly as downloaded."""
    return pd.read_csv(CSV_PATH)


def load_and_clean(min_ads=MIN_ADS_PER_MODEL):
    """
    Returns (clean_dataframe, log)
    log is a list of (step description, rows left) so we can see what each step removed.
    """
    df = load_raw()
    log = [("Raw data", len(df))]

    # 1. Drop the row-counter column
    df = df.drop(columns=["Unnamed: 0"])

    # 2. Tidy text: remove extra spaces and use UPPER CASE so 'Toyota ' = 'TOYOTA'
    for col in ["Brand", "Model", "Gear", "Fuel Type", "Condition", "Leasing"]:
        df[col] = df[col].str.strip().str.replace(r"\s+", " ", regex=True).str.upper()

    # 3. Remove re-posted adverts (same car, different listing date)
    same_car_columns = [c for c in df.columns if c != "Date"]
    df = df.drop_duplicates(subset=same_car_columns, keep="first")
    log.append(("Removed duplicate adverts", len(df)))

    # 4. Keep used cars without an ongoing lease
    df = df[(df["Condition"] == "USED") & (df["Leasing"] == "NO LEASING")]
    log.append(("Kept USED cars with no lease", len(df)))

    # 5. Rename columns to simple names.
    #    Mileage is NOT kept: it was proven fake (always 11,000 x age).
    df = df.rename(columns={
        "Brand": "brand",
        "Model": "model",
        "YOM": "year",
        "Engine (cc)": "engine_cc",
        "Gear": "transmission",
        "Fuel Type": "fuel_type",
        "Price": "price_lakhs",
    })

    # 5b. Group detailed model names into model families.
    #     'variant' keeps the original detailed name for reference only.
    df["variant"] = df["model"]
    df["model"] = df["model"].apply(get_family)

    df = df[["brand", "model", "variant", "year", "engine_cc",
             "transmission", "fuel_type", "price_lakhs"]]

    # 6. Remove unreasonable values
    df = df[df["year"] >= MIN_YEAR]
    log.append((f"Year >= {MIN_YEAR}", len(df)))

    df = df[df["price_lakhs"].between(MIN_PRICE_LAKHS, MAX_PRICE_LAKHS)]
    log.append((f"Price between {MIN_PRICE_LAKHS} and {MAX_PRICE_LAKHS} lakhs", len(df)))

    df = df[df["engine_cc"].between(MIN_ENGINE_CC, MAX_ENGINE_CC)]
    log.append((f"Engine between {MIN_ENGINE_CC} and {MAX_ENGINE_CC} cc", len(df)))

    # 7. Keep only model families with enough adverts
    ads_per_model = df.groupby(["brand", "model"])["price_lakhs"].transform("size")
    df = df[ads_per_model >= min_ads]
    log.append((f"Model families with >= {min_ads} ads", len(df)))

    # 8. New helpful columns
    df = df.copy()
    df["age"] = REFERENCE_YEAR - df["year"]
    df["price_lkr"] = df["price_lakhs"] * 100_000

    return df.reset_index(drop=True), log


# ---------------------------------------------------------------------------
# Everything below only runs when you type:  python src/preprocessing.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")  # Save charts to files, do not open windows
    import matplotlib.pyplot as plt

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.max_rows", 300)

    REPORTS_DIR.mkdir(exist_ok=True)

    # ---- Near misses: families that were removed for having too few ads ----
    everything, _ = load_and_clean(min_ads=1)
    family_counts = everything.groupby(["brand", "model"]).size()
    near_misses = family_counts[(family_counts >= 10) & (family_counts < MIN_ADS_PER_MODEL)]
    print(f"=== NEAR MISSES: families with 10 to {MIN_ADS_PER_MODEL - 1} ads (removed) ===")
    print(near_misses.sort_values(ascending=False), "\n")

    # ---- The real clean data ----
    clean, log = load_and_clean()

    print("=== CLEANING LOG ===")
    for step, rows in log:
        print(f"{step:<45} -> {rows} rows")

    print(f"\nFinal shape: {clean.shape}")
    print(f"Different brands: {clean['brand'].nunique()}")
    print(f"Different model families: {clean.groupby(['brand', 'model']).ngroups}\n")

    print("=== CLEAN DATA SAMPLE ===")
    print(clean.head(), "\n")

    # ---- Coverage of target vehicles after cleaning ----
    targets = [
        ("TOYOTA", "AQUA"), ("TOYOTA", "PRIUS"), ("TOYOTA", "VITZ"),
        ("TOYOTA", "AXIO"), ("HONDA", "VEZEL"), ("SUZUKI", "WAGON R"),
        ("SUZUKI", "ALTO"), ("NISSAN", "LEAF"), ("TOYOTA", "PREMIO"),
        ("HONDA", "FIT"), ("HONDA", "GRACE"),
    ]
    print("=== TARGET VEHICLES AFTER CLEANING ===")
    for brand, model in targets:
        subset = clean[(clean["brand"] == brand) & (clean["model"] == model)]
        print(f"{brand:<8} {model:<10} ads: {len(subset)}")
    print()

    print("=== ALL MODEL FAMILIES KEPT (brand, model, ads) ===")
    print(clean.groupby(["brand", "model"]).size().sort_values(ascending=False), "\n")

    print("=== PRICE SUMMARY AFTER CLEANING (lakhs) ===")
    print(clean["price_lakhs"].describe(), "\n")

    # ---- Chart 1: price distribution ----
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].hist(clean["price_lakhs"], bins=50, color="#4C78A8")
    axes[0].set_title("Price distribution (lakhs)")
    axes[0].set_xlabel("Price (lakhs)")
    axes[0].set_ylabel("Number of cars")
    axes[1].hist(np.log(clean["price_lakhs"]), bins=50, color="#F58518")
    axes[1].set_title("Same prices on a log scale")
    axes[1].set_xlabel("log(price)")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "01_price_distribution.png", dpi=120)
    plt.close(fig)

    # ---- Chart 2: price falls as cars get older ----
    median_by_age = clean.groupby("age")["price_lakhs"].median()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(median_by_age.index, median_by_age.values, marker="o", color="#54A24B")
    ax.set_title("Median price by vehicle age")
    ax.set_xlabel("Age (years)")
    ax.set_ylabel("Median price (lakhs)")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "02_price_by_age.png", dpi=120)
    plt.close(fig)

    # ---- Chart 3: price by fuel type ----
    fuels = sorted(clean["fuel_type"].unique())
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.boxplot([clean.loc[clean["fuel_type"] == f, "price_lakhs"] for f in fuels], tick_labels=fuels)
    ax.set_title("Price by fuel type")
    ax.set_ylabel("Price (lakhs)")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "03_price_by_fuel.png", dpi=120)
    plt.close(fig)

    # ---- Chart 4: most common brands ----
    top_brands = clean["brand"].value_counts().head(15).sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top_brands.index, top_brands.values, color="#B279A2")
    ax.set_title("Top 15 brands (number of adverts)")
    ax.set_xlabel("Adverts")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "04_top_brands.png", dpi=120)
    plt.close(fig)

    print(f"Charts saved in: {REPORTS_DIR}")