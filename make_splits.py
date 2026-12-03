"""Step 2: clean the SEN-D images and split them into train / val / test.

Run:  python make_splits.py        Output: splits.csv
"""
import hashlib
from pathlib import Path

import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.model_selection import StratifiedGroupKFold

from qa import SAME_PATIENT, has_text, thumbnails

ROOT = Path(__file__).parent
SEND = ROOT / "data/raw/send"
SEED = 42

rows = []
for path in sorted(SEND.glob("*/*/*")):
    if path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
        old_split, label = path.parts[-3], path.parts[-2]
        rows.append({
            "path": path.relative_to(ROOT).as_posix(),
            "label": label,
            "split": old_split.lower(),
            "source": "turkey" if path.name.startswith("1.3.46") else "iraq",
            "md5": hashlib.md5(path.read_bytes()).hexdigest(),
        })
if not rows:
    raise SystemExit(f"No images found in {SEND}. Run: python qa.py data")
df = pd.DataFrame(rows)
print("Images found:", len(df))

# 1. The same image labelled both "stone" and "normal": we can't trust it, so drop every copy.
conflict = df.groupby("md5")["label"].transform("nunique") > 1
df = df[~conflict]
print("Dropped, conflicting labels:", conflict.sum())

# 2. Exact copies: keep one. If a copy is in train and test, keep the train one,
#    because the old ensemble has already learned from it.
before = len(df)
df = df.sort_values("split", ascending=False).drop_duplicates("md5")  # "train" sorts before "test"
print("Dropped, exact copies:", before - len(df))

# 3. Drop scans with printed patient details: private, and a shortcut, because only "stone" images have them.
text = df["path"].map(has_text)
print("Dropped, printed patient details:", text.sum(), df[text].groupby(["split", "label"]).size().to_dict())
df = df[~text]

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

# 5. Drop test images whose patient also appears in training.
train_groups = set(df.loc[df["split"] == "train", "group"])
leaked = (df["split"] == "test") & df["group"].isin(train_groups)
df = df[~leaked].reset_index(drop=True)
print("Dropped, same patient as a training image:", leaked.sum())

# 6. Take about 1/7 of the training images for validation, keeping each group together.
train = df[df["split"] == "train"]
folds = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=SEED)
_, val = next(folds.split(train, train["label"] + train["source"], train["group"]))
df.loc[train.index[val], "split"] = "val"

df.sort_values("path").to_csv(ROOT / "splits.csv", index=False)
print("\nSaved splits.csv")
print(pd.crosstab(df["split"], df["label"], margins=True))
