"""Step 4: list the shifted-test and unfamiliar images, without duplicates.

Run:  python src/make_shifted.py        Output: splits/shifted.csv
Never train or tune on these images.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent.parent
SEED = 42

# The audit lists every Dhaka image, its scan (group_id) and whether it is a repeated copy.
dhaka = pd.read_csv(ROOT / "data/shifted/dhaka_audit.csv")
dhaka = dhaka[dhaka["first_copy"]]
dhaka = pd.DataFrame({
    "path": "data/shifted/dhaka/" + dhaka["image_id"],
    "label": dhaka["label"].replace("Stone", "Kidney_stone"),
    "group": dhaka["group_id"],
})
dhaka["use"] = dhaka["label"].isin(["Kidney_stone", "Normal"]).map({True: "shifted_test", False: "unfamiliar"})

# 1,000 ultrasound images are enough to test whether the model says "not sure".
files = sorted((ROOT / "data/ood/ultrasound").rglob("*.JPG"))
ultrasound = pd.DataFrame({"path": [p.relative_to(ROOT).as_posix() for p in files]}).sample(1000, random_state=SEED)
ultrasound = ultrasound.assign(label="Ultrasound", group="ultrasound", use="unfamiliar")

df = pd.concat([dhaka, ultrasound]).sort_values("path")
df.to_csv(ROOT / "splits/shifted.csv", index=False)
print(df.groupby(["use", "label"]).agg(images=("path", "size"), scans=("group", "nunique")))
