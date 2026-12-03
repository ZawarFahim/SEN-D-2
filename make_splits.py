"""Step 2: clean the SEN-D images and split them into train / val / test.

Run:  python make_splits.py        Output: splits.csv
"""
import hashlib
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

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

# 3. Group images from the same scan session. Turkish file names contain the save time in
#    seconds, so a gap of over 30 seconds starts a new group. Iraqi names have no such
#    information, so each image is its own group (a limitation to state in the report).
df["group"] = df["md5"]
turkey = df[df["source"] == "turkey"]
seconds = turkey["path"].str.extract(r"1\.3\.46\.670589\.33\.1\.(\d{11})")[0].astype("int64").sort_values()
df.loc[seconds.index, "group"] = "turkey_" + (seconds.diff() > 30).cumsum().astype(str)

# 4. Drop test images whose scan session also appears in training.
train_groups = set(df.loc[df["split"] == "train", "group"])
leaked = (df["split"] == "test") & df["group"].isin(train_groups)
df = df[~leaked].reset_index(drop=True)
print("Dropped, same scan session as a training image:", leaked.sum())

# 5. Take about 1/7 of the training images for validation, keeping each group together.
train = df[df["split"] == "train"]
folds = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=SEED)
_, val = next(folds.split(train, train["label"] + train["source"], train["group"]))
df.loc[train.index[val], "split"] = "val"

df.sort_values("path").to_csv(ROOT / "splits.csv", index=False)
print("\nSaved splits.csv")
print(pd.crosstab(df["split"], df["label"], margins=True))
