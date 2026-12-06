"""The final test: test scans and Dhaka scans, scored ONCE after every choice is final.

Practice on validation scans:  python src/final_test.py practice
The real thing:                python src/final_test.py
Output: results/final_test.json, .csv and raw answers in results/final_test.npz
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.neighbors import NearestNeighbors

from prepare import prepare
from train import ROOT, load_data, load_run, score
from trust import ece, predict_with_features

# Fixed before the test was run: the course brief's suggested targets, unchanged.
TARGETS = {"stone_recall": 0.90, "shifted_macro_f1": 0.75, "parameters": 25e6, "ms_per_scan": 100, "ece": 0.10}
FINAL = "image_size_seed42"  # the model used in the app
MODELS = {"baseline": "Baseline (224 pixels)", "image_size": "Final model (320 pixels)", "small": "Small model"}
SEEDS = [42, 43, 44]
SURE = 0.9  # below this the app says "not sure"


def load_images(paths):
    def load(path):
        with Image.open(ROOT / path) as image:
            return np.asarray(prepare(image))
    with ThreadPoolExecutor() as pool:
        return np.stack(list(pool.map(load, paths)))


def interval(predicted, labels, groups, metric, rounds=1000):
    """95% range when whole patients are resampled: scans of one patient are not independent."""
    rng, rows = np.random.default_rng(0), pd.Series(range(len(labels))).groupby(np.asarray(groups)).apply(list)
    stone = np.array([labels[r].max() for r in rows])
    values = []
    for _ in range(rounds):
        # Resample stone patients and normal patients separately, so both are always present.
        picks = np.concatenate([rng.choice(np.where(stone == s)[0], (stone == s).sum()) for s in [0, 1]])
        scans = np.concatenate([rows.iloc[p] for p in picks])
        values.append(score(predicted[scans], labels[scans])[metric])
    return [float(v) for v in np.percentile(values, [2.5, 97.5])]


if __name__ == "__main__":
    practice = sys.argv[1:] == ["practice"]
    out = ROOT / "results/final_test"
    if not practice and out.with_suffix(".json").exists():
        sys.exit("The final test has already been run. Its results are in results/final_test.json")

    data, splits = load_data(), pd.read_csv(ROOT / "splits/splits.csv")
    shifted = pd.read_csv(ROOT / "splits/shifted.csv")
    if practice:
        val = splits[splits["split"] == "val"]
        sets = {"test": (*data["val"], val["group"]), "dhaka": (*data["val"], val["group"])}
        other = {"Ultrasound": load_images(shifted.query("label == 'Ultrasound'")["path"][:100])}
    else:
        dhaka = shifted[shifted["use"] == "shifted_test"]
        sets = {"test": (*data["test"], splits[splits["split"] == "test"]["group"]),
                "dhaka": (load_images(dhaka["path"]), (dhaka["label"] == "Kidney_stone").to_numpy().astype("int64"),
                          dhaka["group"])}
        other = {name: load_images(shifted[shifted["label"] == name]["path"]) for name in ["Cyst", "Tumor"]}

    trust = json.loads((ROOT / f"results/trust_{FINAL}.json").read_text())
    rows, raw, report = [], {}, {"time": datetime.now().isoformat(), "targets": TARGETS, "final_model": FINAL}
    for name, title in MODELS.items():
        for seed in SEEDS:
            run = f"{name}_seed{seed}"
            model, config = load_run(run)
            if run == FINAL:
                known = NearestNeighbors(n_neighbors=10).fit(predict_with_features(model, data["train"][0], config)[1])
            for where, (images, labels, groups) in sets.items():
                logits, features = predict_with_features(model, images, config)
                raw[f"{run}_{where}"] = logits.numpy()
                chance, answer = (v.numpy() for v in logits.softmax(1).max(1))
                rows.append({"model": title, "seed": seed, "scans": where, **score(answer, labels),
                             "ece": float(ece(chance, answer == labels))})
                print(rows[-1], flush=True)
                if run == FINAL:
                    sure = (logits / trust["temperature"]).softmax(1).max(1).values.numpy() >= SURE
                    familiar = known.kneighbors(features)[0].mean(1) <= trust["unfamiliar_limit"]
                    raw[f"answered_{where}"] = sure & familiar
                    missed = (labels == 1) & (answer == 0)
                    report[f"app_{where}"] = {
                        "recall_95%": interval(answer, labels, groups, "stone_recall"),
                        "macro_f1_95%": interval(answer, labels, groups, "macro_f1"),
                        "share_flagged": float((~(sure & familiar)).mean()),
                        "missed_stones": int(missed.sum()),
                        "missed_not_flagged": int((missed & sure & familiar).sum())}
            if run == FINAL:
                for kind, images in other.items():
                    logits, features = predict_with_features(model, images, config)
                    sure = (logits / trust["temperature"]).softmax(1).max(1).values.numpy() >= SURE
                    familiar = known.kneighbors(features)[0].mean(1) <= trust["unfamiliar_limit"]
                    report[f"other_{kind}"] = {"called_stone": float((logits.argmax(1) == 1).float().mean()),
                                               "flagged": float((~(sure & familiar)).mean())}

    df = pd.DataFrame(rows)
    groups = df.groupby(["scans", "model"], sort=False)
    metrics = ["stone_recall", "macro_f1", "accuracy", "ece"]
    mean, std = groups[metrics].mean(), groups[metrics].std()
    table = pd.DataFrame({m: mean[m].map("{:.3f}".format) + " ± " + std[m].map("{:.3f}".format) for m in metrics})
    report["rows"] = rows
    print(table.to_string())
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))
    if not practice:
        table.to_csv(out.with_suffix(".csv"), encoding="utf8")
        np.savez_compressed(out.with_suffix(".npz"), **raw)
        out.with_suffix(".json").write_text(json.dumps(report, indent=2))
