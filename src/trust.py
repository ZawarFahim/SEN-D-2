"""Can we trust the model? Calibration, "not sure" option, stress tests and wrong images.

Run:  python src/trust.py image_size_seed42        Output: results/figures/trust_{run}.png and .json
Uses training and validation scans plus ultrasound pictures. Never the test or Dhaka scans.
"""
import io
import json
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageEnhance, ImageFilter
from scipy.optimize import minimize_scalar
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import NearestNeighbors

from prepare import prepare
from train import ROOT, load_data, load_run, predict, score

CUTOFFS = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]


def ece(chance, correct, bins=10):
    """Expected calibration error: the average gap between confidence and accuracy."""
    which = np.minimum((chance * bins).astype(int), bins - 1)
    return sum(abs(chance[which == b].mean() - correct[which == b].mean()) * (which == b).mean()
               for b in np.unique(which))


def fit_temperature(logits, labels):
    """Temperature scaling: one number that makes the model less (or more) confident."""
    loss = lambda t: torch.nn.functional.cross_entropy(logits / t, labels).item()
    return float(minimize_scalar(loss, bounds=(0.2, 10), method="bounded").x)


def predict_with_features(model, images, config):
    """Return logits and the features the model bases its answer on (scaled to length 1)."""
    head = model.fc if hasattr(model, "fc") else model.classifier[-1]
    saved = []
    hook = head.register_forward_pre_hook(lambda module, inputs: saved.append(inputs[0].cpu()))
    logits, _ = predict(model, (images, np.zeros(len(images), "int64")), config)
    hook.remove()
    return logits, torch.nn.functional.normalize(torch.cat(saved)).numpy()


def jpeg(image, quality):
    file = io.BytesIO()
    image.save(file, "JPEG", quality=quality)
    return Image.open(file).convert("L")


def noise(image, amount):
    grain = np.random.default_rng(0).normal(0, amount, (image.height, image.width))
    return Image.fromarray((np.asarray(image) + grain).clip(0, 255).astype("uint8"))


STRESS = {
    "nothing changed": lambda im: im,
    "light noise": lambda im: noise(im, 10),
    "heavy noise": lambda im: noise(im, 25),
    "slight blur": lambda im: im.filter(ImageFilter.GaussianBlur(1)),
    "strong blur": lambda im: im.filter(ImageFilter.GaussianBlur(2)),
    "half resolution": lambda im: im.resize((160, 160), Image.BILINEAR).resize(im.size, Image.BILINEAR),
    "darker": lambda im: ImageEnhance.Brightness(im).enhance(0.7),
    "brighter": lambda im: ImageEnhance.Brightness(im).enhance(1.3),
    "low contrast": lambda im: ImageEnhance.Contrast(im).enhance(0.6),
    "tilted 10 degrees": lambda im: im.rotate(10, Image.BILINEAR),
    "upside down": lambda im: im.rotate(180),
    "bad JPEG": lambda im: jpeg(im, 20),
}


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else "image_size_seed42"
    model, config = load_run(run)
    data = load_data()
    images, labels = data["val"]
    y = torch.as_tensor(labels)
    groups = pd.read_csv(ROOT / "splits/splits.csv").query("split == 'val'")["group"]
    logits, features = predict_with_features(model, images, config)
    report = {}

    # 1. Calibration. The temperature is fitted on half of the patients and checked on the other half.
    scaled = torch.zeros_like(logits)
    for fit, check in GroupKFold(2).split(images, labels, groups):
        scaled[check] = logits[check] / fit_temperature(logits[fit], y[fit])
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.5))
    left.plot([0.5, 1], [0.5, 1], "k--", label="perfect")
    for name, outputs in {"before": logits, "after": scaled}.items():
        chance, answer = (v.numpy() for v in outputs.softmax(1).max(1))
        correct = answer == labels
        report[f"ece_{name}"] = float(ece(chance, correct))
        bins = np.minimum((chance * 10).astype(int), 9)
        points = [(chance[bins == b].mean(), correct[bins == b].mean()) for b in np.unique(bins)]
        for b, point in zip(np.unique(bins), points):
            if name == "after":
                left.annotate(f"{(bins == b).sum()} scans", point, xytext=(0, 7), textcoords="offset points", fontsize=8)
        left.plot(*zip(*points), "o-", label=f"{name} scaling, ECE {report[f'ece_{name}']:.3f}")
    left.set(xlabel="how sure the model is", ylabel="how often it is right", title="Calibration")
    left.legend(loc="lower left")
    report["temperature"] = fit_temperature(logits, y)
    print(f"\n1. Calibration: ECE {report['ece_before']:.3f} before, {report['ece_after']:.3f} after scaling")

    # 2. "Not sure" option: only answer when the model is sure enough.
    rows = []
    for cutoff in CUTOFFS:
        sure = chance >= cutoff
        rows.append({"cutoff": cutoff, "answered": sure.mean(), "not_sure": int((~sure).sum()),
                     "missed_stones": int((sure & (labels == 1) & (answer == 0)).sum()),
                     "false_alarms": int((sure & (labels == 0) & (answer == 1)).sum())})
    report["not_sure"] = rows
    print("\n2. Not sure option\n" + pd.DataFrame(rows).round(3).to_string(index=False))

    # 3. Wrong images: is this picture unlike every training scan?
    known = NearestNeighbors(n_neighbors=10).fit(predict_with_features(model, data["train"][0], config)[1])
    distance = lambda f: known.kneighbors(f)[0].mean(1)
    val_distance = distance(features)
    limit = float(np.quantile(val_distance, 0.95))  # 5% of real scans are wrongly flagged
    files = pd.read_csv(ROOT / "splits/shifted.csv").query("label == 'Ultrasound'")["path"]
    wrong = np.stack([np.asarray(prepare(Image.open(ROOT / f))) for f in files])
    wrong_logits, wrong_features = predict_with_features(model, wrong, config)
    wrong_chance = (wrong_logits / report["temperature"]).softmax(1).max(1).values.numpy()
    report["unfamiliar_limit"] = limit
    report["ultrasound"] = {"caught_by_low_confidence_0.9": float((wrong_chance < 0.9).mean()),
                            "caught_by_unfamiliar_check": float((distance(wrong_features) > limit).mean())}
    print("\n3. Ultrasound pictures\n" + json.dumps(report["ultrasound"], indent=2))

    # 4. Stress tests
    rows = []
    for name, change in STRESS.items():
        changed = np.stack([np.asarray(change(Image.fromarray(im))) for im in images])
        out, f = predict_with_features(model, changed, config)
        out = (out / report["temperature"]).softmax(1)
        not_sure, unfamiliar = out.max(1).values.numpy() < 0.9, distance(f) > limit
        missed = (labels == 1) & (out.argmax(1).numpy() == 0)
        rows.append({"change": name, **score(out.argmax(1), y), "flagged": float((not_sure | unfamiliar).mean()),
                     "missed_not_flagged": int((missed & ~not_sure & ~unfamiliar).sum())})
    table = pd.DataFrame(rows)
    report["stress"] = rows
    print("\n4. Stress tests\n" + table.round(3).to_string(index=False))
    right.barh(table["change"], table["stone_recall"])
    right.invert_yaxis()
    right.axvline(0.9, color="k", ls="--")
    right.set(xlabel="stone recall (dashed line: 90% target)", xlim=(0, 1), title="Stress tests")

    plt.tight_layout()
    plt.savefig(ROOT / f"results/figures/trust_{run}.png", dpi=120)
    (ROOT / f"results/trust_{run}.json").write_text(json.dumps(report, indent=2))
