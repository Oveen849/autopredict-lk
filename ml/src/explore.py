"""
Phase 2: First look at the dataset.
Run from the 'ml' folder:  python src/explore.py
"""

from pathlib import Path
import pandas as pd

# ---- 1. Find the CSV file -------------------------------------------------
# __file__ is this script. parent.parent is the 'ml' folder.
ML_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = ML_DIR / "dataset"

csv_files = sorted(DATASET_DIR.glob("*.csv"))
if not csv_files:
    raise SystemExit(f"No CSV file found in {DATASET_DIR}. Put your dataset there.")

csv_path = csv_files[0]
print(f"Reading file: {csv_path.name}\n")

# ---- 2. Load it ------------------------------------------------------------
df = pd.read_csv(csv_path)

# Make the output easier to read in the terminal
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

# ---- 3. Basic information --------------------------------------------------
print("=== SHAPE (rows, columns) ===")
print(df.shape, "\n")

print("=== COLUMN NAMES AND TYPES ===")
print(df.dtypes, "\n")

print("=== FIRST 5 ROWS ===")
print(df.head(), "\n")

# ---- 4. Missing values and duplicates --------------------------------------
print("=== MISSING VALUES PER COLUMN ===")
print(df.isnull().sum(), "\n")

print("=== DUPLICATE ROWS ===")
print(df.duplicated().sum(), "\n")

# ---- 5. Summary of number columns ------------------------------------------
print("=== NUMBER COLUMNS SUMMARY ===")
print(df.describe().T, "\n")

# ---- 6. Categories (text columns) ------------------------------------------
print("=== TEXT COLUMNS: how many different values? ===")
for col in df.select_dtypes(exclude="number").columns:
     print(f"{col}: {df[col].nunique()} different values")
print()

# ---- 7. Mileage test -------------------------------------------------------
# We suspect the mileage column is fake: it may equal 11,000 x age.
# We look for column names that contain 'mil' and 'yom' / 'year'.
mileage_cols = [c for c in df.columns if "mil" in c.lower()]
year_cols = [c for c in df.columns if c.lower() in ("yom", "year", "manufacture year")]

print("=== MILEAGE TEST ===")
if mileage_cols and year_cols:
    mileage_col, year_col = mileage_cols[0], year_cols[0]

    # Clean mileage to a number (removes text like ' km' or commas)
    mileage = pd.to_numeric(
        df[mileage_col].astype(str).str.replace(r"[^0-9.]", "", regex=True),
        errors="coerce",
    )
    year = pd.to_numeric(df[year_col], errors="coerce")

    # Use the newest year in the data as "now" to calculate age
    age = year.max() - year
    ratio = (mileage / age).replace([float("inf")], float("nan"))

    print(f"Mileage column: {mileage_col} | Year column: {year_col}")
    print("Mileage divided by age (should vary a lot if mileage is real):")
    print(ratio.describe())
    print("Most common values of that ratio:")
    print(ratio.round(0).value_counts().head(5))
else:
    print("Could not find mileage or year column automatically.")
    print("Look at the column names above and tell me what they are.")