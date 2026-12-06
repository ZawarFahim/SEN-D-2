"""Step 5: prepare the train / val / test scans and pack them into one file for Google Colab.

Run:  python src/pack_data.py        Output: data/scans.npz (upload this to Google Drive)
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from prepare import prepare

ROOT = Path(__file__).parent.parent


def load(path):
    with Image.open(ROOT / path) as image:
        return np.asarray(prepare(image))


paths = pd.read_csv(ROOT / "splits/splits.csv")["path"]
with ThreadPoolExecutor() as pool:
    images = np.stack(list(pool.map(load, paths)))
out = ROOT / "data/scans.npz"
np.savez_compressed(out, paths=paths.to_numpy(dtype=str), images=images)
print(f"Saved {len(images)} scans to {out} ({out.stat().st_size / 1e6:.0f} MB)")
