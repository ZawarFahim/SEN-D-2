"""Quality checks. Run the matching check after each step and fix every FAIL before moving on.

python src/qa.py setup    after step 1 (also creates the data folders)
python src/qa.py data     after step 2 (datasets copied in)
python src/qa.py splits   after step 3 (make_splits.py)
python src/qa.py shifted  after step 4 (make_shifted.py)
"""
import hashlib
import importlib.metadata
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
IMAGES = {".png", ".jpg", ".jpeg"}

# folder -> number of images it should contain
SEND = {
    "data/raw/send/Train/Kidney_stone": 1626,
    "data/raw/send/Train/Normal": 2029,
    "data/raw/send/Test/Kidney_stone": 741,
    "data/raw/send/Test/Normal": 767,
}
DHAKA = {
    "data/shifted/dhaka/Stone": 1377,
    "data/shifted/dhaka/Normal": 5077,
    "data/shifted/dhaka/Cyst": 3709,
    "data/shifted/dhaka/Tumor": 2283,
}
ULTRASOUND = {
    "data/ood/ultrasound/Stone": 5002,
    "data/ood/ultrasound/Normal": 4414,
}
# Two Iraqi slices more similar than this are treated as the same patient. Chosen by looking at
# image pairs: too low a value links different people into one huge group.
SAME_PATIENT = 0.91
failures = 0


def check(name, ok, hint=""):
    global failures
    failures += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok or not hint else f"\n      -> {hint}"))


def images(folder):
    return [p for p in (ROOT / folder).rglob("*") if p.suffix.lower() in IMAGES]


def thumbnails(paths):
    """Small normalised copies of the body; the dot product of two rows is their similarity."""
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from PIL import Image
    from prepare import prepare

    def one(path):
        with Image.open(ROOT / path) as im:
            x = np.asarray(prepare(im).resize((64, 64), Image.BILINEAR), dtype="float32").ravel()
        x = x - x.mean()
        return x / (np.linalg.norm(x) + 1e-9)

    with ThreadPoolExecutor() as pool:
        return np.stack(list(pool.map(one, paths)))


def has_text(path):
    """True if the scan has printed text (such as patient details) in a corner."""
    import numpy as np
    from PIL import Image
    with Image.open(ROOT / path) as im:
        x = np.asarray(im.convert("L").resize((512, 512)), dtype="float32")
    corners = [x[:90, :110], x[:90, -110:], x[-90:, :110]]
    # Text has many sharp edges: images with text score over 1100, clean ones under 400.
    return max((abs(np.diff(c, axis=1)) > 60).sum() for c in corners) > 700


def setup():
    for folder in [*SEND, *DHAKA, *ULTRASOUND]:
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    for line in (ROOT / "requirements.txt").read_text().split():
        package = line.split("==")[0]
        try:
            importlib.metadata.version(package)
            ok = True
        except importlib.metadata.PackageNotFoundError:
            ok = False
        check(f"{package} installed", ok, "pip install -r requirements.txt")
    ignored = subprocess.run(["git", "check-ignore", "-q", "data/x.png"], cwd=ROOT).returncode == 0
    check("datasets are kept out of GitHub", ignored, "add data/ to .gitignore")


def data():
    from PIL import Image
    for folder, expected in {**SEND, **DHAKA, **ULTRASOUND}.items():
        files = images(folder)
        check(f"{folder}: {len(files)} of {expected} images", len(files) == expected,
              "copy the images directly into this folder")
        broken = []
        for path in files:
            try:
                with Image.open(path) as im:
                    im.load()
            except Exception:
                broken.append(path.name)
        if files:
            check(f"{folder}: every image opens", not broken, f"broken: {broken[:5]}")


def splits():
    import pandas as pd
    if not (ROOT / "splits/splits.csv").exists():
        return check("splits.csv exists", False, "run: python src/make_splits.py")
    df = pd.read_csv(ROOT / "splits/splits.csv")
    missing = [p for p in df["path"] if not (ROOT / p).exists()]
    check("every listed image exists", not missing, f"missing: {missing[:3]}")
    if missing:
        return
    # Hash the files again instead of trusting the CSV.
    df["hash"] = [hashlib.md5((ROOT / p).read_bytes()).hexdigest() for p in df["path"]]
    check("no image appears twice", df["hash"].is_unique)
    check("no patient is in two splits", (df.groupby("group")["split"].nunique() == 1).all())
    iraq = df[df["source"] == "iraq"]  # Turkish patients are known from their file names
    x = thumbnails(iraq["path"])
    split = iraq["split"].to_numpy()
    closest = max((x[split == a] @ x[split == b].T).max()
                  for a, b in [("train", "val"), ("train", "test"), ("val", "test")])
    check(f"no near-identical images across splits (closest {closest:.3f})", closest <= SAME_PATIENT + 1e-4)
    check("train, val and test all exist", set(df["split"]) == {"train", "val", "test"})
    check("both classes are in every split", (df.groupby("split")["label"].nunique() == 2).all())
    style = iraq.groupby(["label", "split"])["full_frame"].mean().unstack()
    gap = (style.max(axis=1) - style.min(axis=1)).max()
    check(f"image styles are balanced across splits (largest gap {gap:.0%})", gap < 0.15)
    check("labels match the folders", (df["path"].str.split("/").str[-2] == df["label"]).all())
    check("no printed patient details on images", not any(has_text(p) for p in df["path"]))
    check("shifted test (Dhaka) is not used", not df["path"].str.contains("shifted").any())


def shifted():
    import pandas as pd
    if not (ROOT / "splits/shifted.csv").exists():
        return check("shifted.csv exists", False, "run: python src/make_shifted.py")
    df = pd.read_csv(ROOT / "splits/shifted.csv")
    missing = [p for p in df["path"] if not (ROOT / p).exists()]
    check("every listed image exists", not missing, f"missing: {missing[:3]}")
    if missing:
        return
    test = df[df["use"] == "shifted_test"]
    hashes = pd.Series([hashlib.md5((ROOT / p).read_bytes()).hexdigest() for p in test["path"]])
    check("no image appears twice", hashes.is_unique)
    check("only stone and normal scans are in the shifted test", set(test["label"]) == {"Kidney_stone", "Normal"})
    check("no scan has both labels", (test.groupby("group")["label"].nunique() == 1).all())
    known = thumbnails(pd.read_csv(ROOT / "splits/splits.csv")["path"])
    closest = (thumbnails(test["path"]) @ known.T).max()
    check(f"no patients shared with the training data (closest {closest:.3f})", closest <= SAME_PATIENT)
    check("no printed patient details on images", not any(has_text(p) for p in test["path"]))


if __name__ == "__main__":
    steps = {"setup": setup, "data": data, "splits": splits, "shifted": shifted}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        raise SystemExit(__doc__)
    steps[sys.argv[1]]()
    print("\nAll checks passed." if not failures else f"\n{failures} check(s) failed. Fix them before the next step.")
    sys.exit(failures > 0)
