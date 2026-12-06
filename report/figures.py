"""Draw the report's figures from the saved results. Nothing is trained or tested again.

Run:  python report/figures.py        Output: report/figures/*.png
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from PIL import Image

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from gradcam import gradcam
from prepare import prepare
from train import Scans, load_data, load_run, predict

OUT = ROOT / "report/figures"
OUT.mkdir(exist_ok=True)
ONE, TWO = 3.45, 7.1  # width of one and two columns, in inches
BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#c9ced1", "#191919"
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#8a8f92", "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})

splits, shifted = pd.read_csv(ROOT / "splits/splits.csv"), pd.read_csv(ROOT / "splits/shifted.csv")
raw = np.load(ROOT / "results/final_test.npz")


def save(name):
    plt.savefig(OUT / f"{name}.png", dpi=400, bbox_inches="tight", pad_inches=0.02)
    plt.close()


def pipeline():
    fig, ax = plt.subplots(figsize=(TWO, 1.25))
    ax.set(xlim=(0, 100), ylim=(0, 18))
    ax.axis("off")

    def box(x, y, w, text, colour="#eef2f3", height=7):
        ax.add_patch(plt.matplotlib.patches.FancyBboxPatch((x, y - height / 2), w, height, boxstyle="round,pad=0,rounding_size=1",
                                                           facecolor=colour, edgecolor="#8a8f92", linewidth=0.6))
        ax.text(x + w / 2, y, text, ha="center", va="center", color=INK, fontsize=7.3)

    def arrow(x1, y1, x2, y2, text="", dy=1.1):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops={"arrowstyle": "-|>", "color": INK, "linewidth": 0.8, "shrinkA": 0, "shrinkB": 0})
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, text, ha="center", va="bottom", fontsize=7.5)

    box(0, 9, 10, "CT image")
    arrow(10, 9, 13.5, 9)
    box(13.5, 9, 18, "Crop to the body,\nresize to 320 × 320")
    arrow(31.5, 9, 35, 9)
    box(35, 9, 15, "EfficientNet-B0")
    arrow(50, 9, 53.5, 9)
    box(53.5, 9, 22, "At least 90% sure, and\nlike the training scans?")
    arrow(75.5, 10.5, 84, 15, "yes", 0.9)
    arrow(75.5, 7.5, 84, 3, "no", -3.6)
    box(84, 14.5, 16, "Stone / No stone", "#dcebfb", 5.5)
    box(84, 3.5, 16, "Not sure", "#fde6d9", 5.5)
    save("pipeline")


def sources():
    """A healthy scan from each source, prepared the same way."""
    healthy = splits[(splits["label"] == "Normal") & (splits["split"] == "train")]
    dye = shifted[(shifted["use"] == "shifted_test") & (shifted["label"] == "Normal")]
    paths = [healthy[healthy["source"] == s]["path"].sample(1, random_state=3).item() for s in ["iraq", "turkey"]]
    logits, sure = raw["image_size_seed42_dhaka"], raw["answered_dhaka"]
    dhaka = shifted[shifted["use"] == "shifted_test"].reset_index(drop=True)
    wrong = dhaka[sure & (logits[:, 1] > logits[:, 0]) & (dhaka["label"] == "Normal")]
    paths.append(wrong["path"].sample(1, random_state=0).item())
    assert paths[-1] in set(dye["path"])
    fig, axes = plt.subplots(1, 3, figsize=(ONE, 1.35))
    for ax, path, title in zip(axes, paths, ["Iraq", "Turkey", "Dhaka"]):
        ax.imshow(prepare(Image.open(ROOT / path)), cmap="gray", vmin=0, vmax=255)
        ax.set_title(title, fontsize=8, pad=3)
        ax.axis("off")
    plt.subplots_adjust(wspace=0.04)
    save("sources")


def pareto():
    """Speed against macro F1. A design is dominated if another is at least as fast and at least as good."""
    df = pd.read_csv(ROOT / "results/shrink.csv")
    df["f1"], df["std"] = df["macro_f1"].str.split(" ± ", expand=True).astype(float).to_numpy().T
    ms = df["ms per scan"]
    df["dominated"] = [bool(((ms <= ms[i]) & (df["f1"] >= df["f1"][i]) & ((ms < ms[i]) | (df["f1"] > df["f1"][i]))).any())
                       for i in df.index]
    print(df[["version", "ms per scan", "f1", "dominated"]].to_string())
    fig, ax = plt.subplots(figsize=(ONE, 2.4))
    front = df[~df["dominated"]].sort_values("ms per scan")
    ax.plot(front["ms per scan"], front["f1"], color=BLUE, linewidth=1, alpha=0.5, zorder=1)
    for dominated, colour, marker, label in [(False, BLUE, "o", "best trade-offs"), (True, ORANGE, "s", "dominated")]:
        part = df[(df["dominated"] == dominated) & (df["f1"] > 0.9)]
        ax.errorbar(part["ms per scan"], part["f1"], yerr=part["std"], fmt=marker, color=colour, markersize=5,
                    elinewidth=0.8, capsize=2, label=label)
    place = {"Full model, 32-bit": (-5, 8, "right"), "Small model, 32-bit": (3, 17, "left"), "Small model, 8-bit": (-4, 10, "right"),
             "Small model, distilled, 32-bit": (6, -7, "left"), "Small model, distilled, 8-bit": (5, -15, "left")}
    for _, row in df[df["f1"] > 0.9].iterrows():
        dx, dy, side = place[row["version"]]
        name = row["version"].replace("Small model, distilled", "Distilled").replace(" model", "")
        ax.annotate(name, (row["ms per scan"], row["f1"]), (dx, dy), textcoords="offset points", ha=side, fontsize=7)
    broken = df[df["f1"] < 0.9].iloc[0]
    ax.annotate(f"Full, 8-bit: {broken['f1']:.2f}\n(below the chart)", (broken["ms per scan"], 0.9605), (0, 15),
                textcoords="offset points", ha="center", fontsize=7, arrowprops={"arrowstyle": "-|>", "color": ORANGE})
    ax.set(xlabel="Time per scan (ms, laptop CPU)", ylabel="Macro F1 (validation)", xlim=(0, 20), ylim=(0.96, 0.992))
    ax.legend(frameon=False, fontsize=7, loc="upper left", ncols=2, borderaxespad=0, handletextpad=0.3)
    save("pareto")


def reliability():
    """How sure the final model is, against how often it is right, on the test and Dhaka scans."""
    labels = {"test": splits[splits["split"] == "test"]["label"], "dhaka": shifted[shifted["use"] == "shifted_test"]["label"]}
    fig, ax = plt.subplots(figsize=(ONE, 2.3))
    ax.plot([0.5, 1], [0.5, 1], "--", color="#8a8f92", linewidth=1)
    ax.text(0.71, 0.735, "perfect", rotation=33, color="#555", fontsize=7, ha="center")
    for where, name, colour, marker in [("test", "Test", BLUE, "o"), ("dhaka", "Dhaka", ORANGE, "s")]:
        chance, answer = (v.numpy() for v in torch.tensor(raw[f"image_size_seed42_{where}"]).softmax(1).max(1))
        right = answer == (labels[where] == "Kidney_stone").to_numpy()
        bins = np.minimum((chance * 10).astype(int), 9)
        use = [b for b in np.unique(bins) if (bins == b).sum() >= 5]
        x, y = [chance[bins == b].mean() for b in use], [right[bins == b].mean() for b in use]
        print(where, [(int((bins == b).sum()), round(v, 2)) for b, v in zip(use, y)])
        ax.plot(x, y, marker=marker, color=colour, markersize=5, linewidth=1.5, label=f"{name} scans")
    ax.set(xlabel="How sure the model is", ylabel="How often it is right", xlim=(0.5, 1.02), ylim=(0, 1.03))
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    save("reliability")


def stress():
    """Missed stones after changing the validation scans: with and without a "not sure" warning."""
    df = pd.DataFrame(json.loads((ROOT / "results/trust_image_size_seed42.json").read_text())["stress"])
    df = df.sort_values("missed_stones")
    silent, warned = df["missed_not_flagged"], df["missed_stones"] - df["missed_not_flagged"]
    fig, ax = plt.subplots(figsize=(ONE, 2.95))
    names = df["change"].str.capitalize().replace({"Bad jpeg": "Bad JPEG"})
    ax.barh(names, silent, color=ORANGE, height=0.65, label="no warning")
    ax.barh(names, warned, left=silent, color=GREY, height=0.65, label="marked “not sure”", edgecolor="white", linewidth=0.5)
    for i, (total, quiet) in enumerate(zip(df["missed_stones"], silent)):
        ax.text(total + 4, i, f"{total}  ({quiet} without warning)", va="center", fontsize=7) if total < 200 else \
            ax.text(total - 4, i, f"{total}  ({quiet} without warning)", va="center", ha="right", fontsize=7)
    ax.set(xlabel="Missed stones (of 316)", xlim=(0, 320))
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, fontsize=7, loc="center right")
    save("stress")


def heatmaps():
    """Where the final model looked in three validation scans with stones, one per patient."""
    model, config = load_run("image_size_seed42")
    images, labels = load_data()["val"]
    rows = splits[splits["split"] == "val"].reset_index(drop=True)
    stones = rows[rows["label"] == "Kidney_stone"].sample(frac=1, random_state=1).drop_duplicates("group").index[:12]
    logits, _ = predict(model, (images[stones], labels[stones]), config)
    picks = [i for i, said in zip(stones, logits.argmax(1)) if said == 1][:3]
    fig, axes = plt.subplots(2, 3, figsize=(ONE, 2.35))
    for column, i in enumerate(picks):
        for ax in axes[:, column]:
            ax.imshow(images[i], cmap="gray", vmin=0, vmax=255)
            ax.axis("off")
        axes[1, column].imshow(gradcam(model, Scans(images[[i]], [1], config["size"])[0][0]), cmap="jet", alpha=0.4, vmin=0, vmax=1)
    plt.subplots_adjust(wspace=0.04, hspace=0.04)
    save("heatmaps")


if __name__ == "__main__":
    for draw in [pipeline, sources, pareto, reliability, stress, heatmaps]:
        draw()
        print("Saved", draw.__name__)
