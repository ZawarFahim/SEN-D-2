"""Show where a trained model looks when it decides "stone" (Grad-CAM), on validation scans.

Run:  python src/gradcam.py baseline_seed42        Output: results/figures/gradcam_baseline_seed42.png
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from scipy.ndimage import binary_dilation
from torch.nn.functional import interpolate

from train import DEVICE, ROOT, Scans, load_data, load_run, predict


def gradcam(model, x):
    """Heatmap (0 to 1) of the areas that push the model towards "stone"."""
    layer = model.features[-1] if hasattr(model, "features") else model.layer4[-1]
    saved = {}
    hook = layer.register_forward_hook(lambda module, inputs, output: saved.update(maps=output))
    logits = model(x[None].to(DEVICE))[0]
    hook.remove()
    # How much does each feature map raise "stone" over "normal"?
    gradient = torch.autograd.grad(logits[1] - logits[0], saved["maps"])[0]
    weights = gradient.mean((2, 3), keepdim=True)
    heat = (weights * saved["maps"]).sum(1, keepdim=True).clamp(min=0)
    heat = interpolate(heat, size=(320, 320), mode="bilinear")[0, 0].detach().cpu().numpy()
    return heat / (heat.max() + 1e-9)


def erase(image, where):
    """Replace very bright pixels (stones, bone) in an area with ordinary soft-tissue grey."""
    tissue = np.median(image[(image > 60) & (image < 150)])
    out = image.copy()
    out[binary_dilation((image > 170) & where, iterations=2)] = tissue
    return out


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else "baseline_seed42"
    model, config = load_run(run)
    data = load_data()["val"]
    df = pd.read_csv(ROOT / "splits/splits.csv").query("split == 'val'").reset_index(drop=True)
    logits, labels = predict(model, data, config)
    df["stone"], df["chance"] = labels.numpy() == 1, logits.softmax(1)[:, 1].numpy()
    said_stone = df["chance"] > 0.5

    cases = {
        "found stone": df["stone"] & said_stone,
        "MISSED stone": df["stone"] & ~said_stone,
        "false alarm": ~df["stone"] & said_stone,
        "correct normal": ~df["stone"] & ~said_stone,
    }
    scans = Scans(*data, config["size"])
    fig, axes = plt.subplots(8, 6, figsize=(15, 20))
    for row, (title, match) in enumerate(cases.items()):
        # One scan per patient, so a single patient can't fill the row.
        picks = df[match].sample(frac=1, random_state=0).drop_duplicates("group").index[:6]
        for column in range(6):
            top, bottom = axes[2 * row, column], axes[2 * row + 1, column]
            top.axis("off"), bottom.axis("off")
            if column < len(picks):
                i = picks[column]
                top.imshow(data[0][i], cmap="gray")
                top.set_title(f"{title}\n{df['group'][i]}, stone {df['chance'][i]:.0%}", fontsize=9)
                bottom.imshow(data[0][i], cmap="gray")
                bottom.imshow(gradcam(model, scans[i][0]), cmap="jet", alpha=0.4, vmin=0, vmax=1)
    plt.tight_layout()
    out = ROOT / f"results/figures/gradcam_{run}.png"
    out.parent.mkdir(exist_ok=True)
    plt.savefig(out, dpi=80)
    print("Saved", out)

    # Erase test: if the model really uses the stone, erasing it should change the answer,
    # and erasing bone elsewhere should not.
    found = np.where(cases["found stone"])[0]
    heats = [gradcam(model, scans[i][0]) for i in found]
    edits = {
        "nothing erased": data[0][found],
        "bright spot it looked at": np.stack([erase(data[0][i], h > 0.5) for i, h in zip(found, heats)]),
        "bright areas elsewhere": np.stack([erase(data[0][i], h < 0.2) for i, h in zip(found, heats)]),
    }
    print(f"Erase test on {len(found)} scans where it found the stone:")
    for name, images in edits.items():
        chance = predict(model, (images, data[1][found]), config)[0].softmax(1)[:, 1]
        print(f"  {name:26} still says stone: {(chance > 0.5).float().mean():.0%}")
