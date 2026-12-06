"""Time the baseline (224 px) and the final model (320 px) in PyTorch on the CPU, one scan at a time.

Run:  python src/speed.py        Output: results/speed.json
The ONNX times of the full, small and 8-bit models are in results/shrink.csv (src/shrink.py).
Close other programs first: the time depends on how busy the computer is.
"""
import json
import os
import platform
import time
from datetime import datetime

import numpy as np
import torch

from train import ROOT, Scans, load_data, load_run

RUNS = ["baseline_seed42", "image_size_seed42"]
COUNT, WARMUP = 200, 20  # validation scans timed, and runs thrown away first


def measure(run, images):
    """Median milliseconds for one scan, from the prepared image to the answer."""
    model, config = load_run(run)
    model = model.cpu().eval()
    scans = Scans(images, np.zeros(len(images), dtype="int64"), config["size"])
    times = []
    with torch.inference_mode():
        for i in range(WARMUP + COUNT):
            start = time.perf_counter()
            model(scans[i % len(scans)][0][None])
            times.append(time.perf_counter() - start)
    times = np.array(times[WARMUP:]) * 1000
    return {"size": config["size"], "ms_median": float(np.median(times)),
            "ms_10th_percentile": float(np.percentile(times, 10)), "ms_90th_percentile": float(np.percentile(times, 90))}


if __name__ == "__main__":
    images = load_data()["val"][0][:COUNT]
    report = {"time": datetime.now().isoformat(), "cpu": platform.processor(), "cores": os.cpu_count(),
              "torch_threads": torch.get_num_threads(), "torch": torch.__version__, "scans": COUNT}
    for run in RUNS:
        report[run] = measure(run, images)
        print(run, report[run])
    assert all(report[run]["ms_median"] <= 100 for run in RUNS), "slower than the 100 ms target"
    (ROOT / "results/speed.json").write_text(json.dumps(report, indent=2))
    print("PASS  both models are under 100 ms per scan. Saved results/speed.json")
