"""
Find rare (probably mistaken) values in the vehicle catalog.
Run from the 'ml' folder:  python src/inspect_combos.py
"""

import pandas as pd

from preprocessing import load_and_clean

RARE = 5   # a value seen fewer times than this is "rare"

pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 300)

clean, _ = load_and_clean()
family_totals = clean.groupby(["brand", "model"]).size().rename("family_ads").reset_index()


def rare_values(column):
    counts = clean.groupby(["brand", "model", column]).size().rename("ads").reset_index()
    table = counts.merge(family_totals, on=["brand", "model"])
    table["share_%"] = (table["ads"] / table["family_ads"] * 100).round(1)
    return table[table["ads"] < RARE].sort_values("ads")


for column in ["fuel_type", "transmission"]:
    print(f"=== RARE {column.upper()} VALUES (fewer than {RARE} adverts) ===")
    table = rare_values(column)
    print(table.to_string(index=False) if not table.empty else "None found", "\n")

for brand, model in [("TOYOTA", "AQUA"), ("SUZUKI", "ALTO"),
                     ("SUZUKI", "WAGON R"), ("TOYOTA", "PREMIO")]:
    group = clean[(clean["brand"] == brand) & (clean["model"] == model)]
    print(f"--- {brand} {model} ({len(group)} adverts)")
    print("Fuel types:       ", group["fuel_type"].value_counts().to_dict())
    print("Transmissions:    ", group["transmission"].value_counts().to_dict())
    print("Engine cc, common:", group["engine_cc"].value_counts().head(6).to_dict())
    print("Engine cc, rarest:", group["engine_cc"].value_counts().tail(6).to_dict())
    print("Years:            ", group["year"].value_counts().sort_index().to_dict())
    print()