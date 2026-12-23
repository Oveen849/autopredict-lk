"""
Phase 2 (part 2): Check duplicates, mileage rule, categories and vehicle coverage.
Run from the 'ml' folder:  python src/check_data.py
"""

from pathlib import Path
import pandas as pd

# ---- 1. Load the data ------------------------------------------------------
ML_DIR = Path(__file__).resolve().parent.parent
csv_path = sorted((ML_DIR / "dataset").glob("*.csv"))[0]
df = pd.read_csv(csv_path)

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

# Drop the useless row-counter column. It made every row look unique.
df = df.drop(columns=["Unnamed: 0"])
print(f"Rows: {len(df)}\n")

# ---- 2. Duplicates (now checked properly) ---------------------------------
print("=== DUPLICATES ===")
print("Exact duplicate rows:", df.duplicated().sum())
cols_without_date = [c for c in df.columns if c != "Date"]
print("Duplicates ignoring the Date column (likely re-posted adverts):",
      df.duplicated(subset=cols_without_date).sum(), "\n")

# ---- 3. Mileage rule test --------------------------------------------------
print("=== MILEAGE RULE TEST ===")
expected = 11000 * (2025 - df["YOM"])
matches = (df["Millage(KM)"] - expected).abs() < 1
print(f"Rows where mileage = 11000 x (2025 - YOM): {matches.sum()} "
      f"of {len(df)} ({matches.mean() * 100:.1f}%)\n")

# ---- 4. Category values ----------------------------------------------------
print("=== CATEGORY VALUES ===")
for col in ["Gear", "Fuel Type", "Condition", "Leasing"]:
    print(df[col].value_counts(), "\n")

# ---- 5. Listing dates ------------------------------------------------------
print("=== LISTING DATES ===")
print("From", df["Date"].min(), "to", df["Date"].max(), "\n")

# ---- 6. Are our 10 target vehicles in the data? ---------------------------
print("=== TARGET VEHICLE COVERAGE ===")
targets = [
    ("TOYOTA", "AQUA"), ("TOYOTA", "PRIUS"), ("TOYOTA", "VITZ"),
    ("TOYOTA", "AXIO"), ("HONDA", "VEZEL"), ("SUZUKI", "WAGON R"),
    ("SUZUKI", "ALTO"), ("NISSAN", "LEAF"), ("TOYOTA", "PREMIO"),
    ("HONDA", "FIT"),
]

brand_upper = df["Brand"].str.upper().str.strip()
model_clean = df["Model"].str.upper().str.replace(" ", "", regex=False)

rows = []
for brand, model in targets:
    keyword = model.replace(" ", "")
    subset = df[(brand_upper == brand) & model_clean.str.contains(keyword, regex=False)]
    rows.append({
        "Brand": brand,
        "Model": model,
        "Ads": len(subset),
        "Median price (lakhs)": subset["Price"].median() if len(subset) else None,
        "Year range": f"{subset['YOM'].min()}-{subset['YOM'].max()}" if len(subset) else "-",
    })
print(pd.DataFrame(rows).to_string(index=False), "\n")

# ---- 7. Biggest brands and models overall ---------------------------------
print("=== TOP 10 BRANDS ===")
print(df["Brand"].value_counts().head(10), "\n")

print("=== TOP 15 BRAND + MODEL COMBINATIONS ===")
print(df.groupby(["Brand", "Model"]).size().sort_values(ascending=False).head(15), "\n")

# ---- 8. Price sanity check -------------------------------------------------
print("=== 5 CHEAPEST ADS ===")
print(df.sort_values("Price").head(5)[["Brand", "Model", "YOM", "Condition", "Price"]], "\n")
print("=== 5 MOST EXPENSIVE ADS ===")
print(df.sort_values("Price", ascending=False).head(5)[["Brand", "Model", "YOM", "Condition", "Price"]])