"""Compare the full model with smaller and 8-bit versions: recall, size and speed on validation scans.

Run:  python src/shrink.py        Output: results/shrink.csv and results/figures/shrink.png
"""
import time

import matplotlib.pyplot as plt
import numpy as np
import onnxruntime as ort
import pandas as pd
import torch
from onnxruntime.quantization import CalibrationDataReader, QuantType, quantize_static
from onnxruntime.quantization.shape_inference import quant_pre_process

from train import ROOT, Scans, load_data, load_run, score

VERSIONS = {"image_size": "Full model", "small": "Small model", "distilled": "Small model, distilled"}
SEEDS = [42, 43, 44]


def export(run):
    """Save a trained model as a 32-bit ONNX file and return (file, config)."""
    model, config = load_run(run)
    file = ROOT / f"models/{run}.onnx"
    torch.onnx.export(model.cpu(), torch.zeros(1, 3, config["size"], config["size"]), file,
                      input_names=["scan"], output_names=["logits"], dynamo=False)
    return file, config


class Calibration(CalibrationDataReader):
    """Training scans that show the quantizer which range of values to expect."""
    def __init__(self, scans, count=200):
        picks = np.random.default_rng(0).choice(len(scans), count, replace=False)
        self.batches = iter([{"scan": scans[i][0][None].numpy()} for i in picks])

    def get_next(self):
        return next(self.batches, None)


def quantize(file, scans):
    """Make an 8-bit copy of an ONNX model."""
    ready, out = file.with_suffix(".ready.onnx"), file.with_suffix(".int8.onnx")
    quant_pre_process(file, ready)
    quantize_static(ready, out, Calibration(scans), per_channel=True, reduce_range=True,
                    activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8)
    ready.unlink()
    return out


def measure(file, scans):
    """Score a model one scan at a time, the way the demo will use it."""
    session = ort.InferenceSession(file, providers=["CPUExecutionProvider"])
    logits, times = [], []
    for x, _ in scans:
        start = time.perf_counter()
        logits.append(session.run(None, {"scan": x[None].numpy()})[0][0])
        times.append(time.perf_counter() - start)
    result = score(np.array(logits).argmax(1), scans.labels)
    return {**result, "size (MB)": file.stat().st_size / 1e6, "ms per scan": 1000 * np.median(times)}


if __name__ == "__main__":
    data = load_data()
    rows = []
    for name, title in VERSIONS.items():
        for seed in SEEDS:
            file, config = export(f"{name}_seed{seed}")
            train_scans, val_scans = (Scans(*data[s], config["size"]) for s in ["train", "val"])
            for bits, version in [("32-bit", file), ("8-bit", quantize(file, train_scans))]:
                rows.append({"version": f"{title}, {bits}", "seed": seed, **measure(version, val_scans)})
                print(rows[-1])

    df = pd.DataFrame(rows)
    groups = df.groupby("version", sort=False)
    metrics = ["stone_recall", "macro_f1", "size (MB)", "ms per scan"]
    mean, std = groups[metrics].mean(), groups[metrics].std()
    table = pd.DataFrame({m: mean[m].map("{:.3f}".format) + " ± " + std[m].map("{:.3f}".format) for m in metrics[:2]})
    table[metrics[2:]] = mean[metrics[2:]].round(1)
    table.to_csv(ROOT / "results/shrink.csv", encoding="utf8")
    print(table.to_string())

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, cost in zip(axes, metrics[2:]):
        for version in mean.index:
            ax.errorbar(mean[cost][version], mean["macro_f1"][version], yerr=std["macro_f1"][version],
                        fmt="o", capsize=3, label=version)
        ax.set_xlabel(cost)
        ax.set_xlim(left=0)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("macro F1 on validation (mean ± std, 3 seeds)")
    axes[1].legend(fontsize=8, loc="lower left")
    plt.tight_layout()
    plt.savefig(ROOT / "results/figures/shrink.png", dpi=120)
