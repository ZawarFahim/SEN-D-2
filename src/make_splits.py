"""Step 3: clean the SEN-D images and split them into train / val / test by patient.

Run:  python src/make_splits.py        Output: splits/splits.csv
"""
import hashlib
from pathlib import Path

import pandas as pd
from PIL import Image
from scipy.sparse.csgraph import connected_components
from sklearn.model_selection import StratifiedGroupKFold

from qa import SAME_PATIENT, has_text, thumbnails

ROOT = Path(__file__).parent.parent
SEND = ROOT / "data/raw/send"

rows = []
for path in sorted(SEND.glob("*/*/*")):
    if path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
        with Image.open(path) as image:
            full_frame = image.size == (1275, 737)
        rows.append({
            "path": path.relative_to(ROOT).as_posix(),
            "label": path.parent.name,
            "source": "turkey" if path.name.startswith("1.3.46") else "iraq",
            "full_frame": full_frame,
            "md5": hashlib.md5(path.read_bytes()).hexdigest(),
        })
if not rows:
    raise SystemExit(f"No images found in {SEND}. Run: python src/qa.py data")
df = pd.DataFrame(rows)
print("Images found:", len(df))

# 1. The same image labelled both "stone" and "normal": we can't trust it, so drop every copy.
conflict = df.groupby("md5")["label"].transform("nunique") > 1
df = df[~conflict]
print("Dropped, conflicting labels:", conflict.sum())

# 2. Exact copies: keep one.
before = len(df)
df = df.drop_duplicates("md5")
print("Dropped, exact copies:", before - len(df))

# 3. Drop scans with printed patient details: private, and a shortcut, because only "stone" images have them.
text = df["path"].map(has_text)
df = df[~text].reset_index(drop=True)
print("Dropped, printed patient details:", text.sum())

# 4. Group images from the same patient, so one patient can't be in both training and test.
# Turkish file names contain the save time in seconds: a gap of over 30 seconds is a new patient.
turkey = df[df["source"] == "turkey"]
seconds = turkey["path"].str.extract(r"1\.3\.46\.670589\.33\.1\.(\d{11})")[0].astype("int64").sort_values()
df.loc[seconds.index, "group"] = "turkey_" + (seconds.diff() > 30).cumsum().astype(str)

# Iraqi files have no patient information, but slices from one patient look almost identical.
# Link images whose similarity is above the cutoff; each linked cluster is one patient.
iraq = df[df["source"] == "iraq"]
x = thumbnails(iraq["path"])
_, cluster = connected_components(x @ x.T > SAME_PATIENT)
df.loc[iraq.index, "group"] = [f"iraq_{c}" for c in cluster]
print("Patients (estimated):", df["group"].nunique())

# 5. Split by patient: 1/7 test, 1/7 validation, the rest training. Each part gets a similar mix
# of labels, hospitals and image styles. (SEN-D's old split had most full-size Iraqi images
# labelled "normal" in training but "stone" in test.)
mix = df["label"] + df["source"] + df["full_frame"].astype(str)
folds = StratifiedGroupKFold(n_splits=7).split(df, mix, df["group"])
df["split"] = "train"
for name, (_, rows) in zip(["test", "val"], folds):
    df.loc[rows, "split"] = name

df.sort_values("path").to_csv(ROOT / "splits/splits.csv", index=False)
print("\nSaved splits/splits.csv")
print(pd.crosstab(df["split"], df["label"], margins=True))
