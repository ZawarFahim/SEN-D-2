"""Occlusion stress test: cover part of each validation scan with a black square.

Run after trust.py:  python src/occlusion.py        Adds rows to results/trust_image_size_seed42.json
Uses the temperature and "unfamiliar" limit that trust.py saved, so the "not sure" rule is the app's.
Validation scans only. Never the test or Dhaka scans.
"""
import json

import numpy as np
import torch
from sklearn.neighbors import NearestNeighbors

from train import ROOT, load_data, load_run, score
from trust import predict_with_features

RUN = "image_size_seed42"
SIZES = {"nothing changed": 0, "small black square": 64, "large black square": 128}  # side in pixels, of 320


def cover(images, side, seed=0):
    """Put one black square of this size at a random place in each image."""
    rng, out = np.random.default_rng(seed), images.copy()
    for image in out:
        if side:
            y, x = rng.integers(0, image.shape[0] - side, 2)
            image[y:y + side, x:x + side] = 0
    return out


if __name__ == "__main__":
    model, config = load_run(RUN)
    data = load_data()
    images, labels = data["val"]
    file = ROOT / f"results/trust_{RUN}.json"
    report = json.loads(file.read_text())
    known = NearestNeighbors(n_neighbors=10).fit(predict_with_features(model, data["train"][0], config)[1])

    rows = []
    for name, side in SIZES.items():
        logits, features = predict_with_features(model, cover(images, side), config)
        out = (logits / report["temperature"]).softmax(1)
        not_sure = out.max(1).values.numpy() < 0.9
        unfamiliar = known.kneighbors(features)[0].mean(1) > report["unfamiliar_limit"]
        missed = (labels == 1) & (out.argmax(1).numpy() == 0)
        rows.append({"change": name, **score(out.argmax(1), torch.as_tensor(labels)),
                     "flagged": float((not_sure | unfamiliar).mean()),
                     "missed_not_flagged": int((missed & ~not_sure & ~unfamiliar).sum())})
        print(rows[-1])

    # QA: with nothing covered, this must match what trust.py saved.
    saved = next(r for r in report["stress"] if r["change"] == "nothing changed")
    assert rows[0]["missed_stones"] == saved["missed_stones"] and rows[0]["false_alarms"] == saved["false_alarms"], \
        "results differ from trust.py: run trust.py again first"
    print("PASS  matches trust.py when nothing is covered")

    report["stress"] = [r for r in report["stress"] if r["change"] not in SIZES or r["change"] == "nothing changed"] + rows[1:]
    file.write_text(json.dumps(report, indent=2))
    print("Saved", file)
