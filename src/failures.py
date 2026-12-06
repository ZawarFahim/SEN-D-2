"""Show one real example of each way the final model fails.

Run after final_test.py:  python src/failures.py        Output: results/figures/failures.png
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from final_test import FINAL, load_images
from gradcam import gradcam
from train import ROOT, Scans, load_data, load_run, predict
from trust import STRESS

model, config = load_run(FINAL)
data = load_data()
splits, shifted = pd.read_csv(ROOT / "splits/splits.csv"), pd.read_csv(ROOT / "splits/shifted.csv")
raw = np.load(ROOT / "results/final_test.npz")


def stone_chance(images):
    return predict(model, (images, np.zeros(len(images), "int64")), config)[0].softmax(1)[:, 1].numpy()


def worst(patient, label):
    """The test scan of this patient where the model was most wrong."""
    test = splits[splits["split"] == "test"].reset_index(drop=True)
    rows = test[(test["group"] == patient) & (test["label"] == label)].index
    chance = stone_chance(data["test"][0][rows])
    return data["test"][0][rows[chance.argmin() if label == "Kidney_stone" else chance.argmax()]]


# 4. A normal Dhaka scan that the model is sure has a stone (picked at random)
dhaka = shifted[shifted["use"] == "shifted_test"].reset_index(drop=True)
logits = raw[f"{FINAL}_dhaka"]
sure = raw["answered_dhaka"] & (logits[:, 1] > logits[:, 0]) & (dhaka["label"] == "Normal")
dye = load_images(dhaka[sure].sample(1, random_state=0)["path"])[0]

# 5. A validation stone that is found in the clear scan and missed in the blurred one
stones = data["val"][0][data["val"][1] == 1][::6]
blurred = np.stack([np.asarray(STRESS["strong blur"](Image.fromarray(im))) for im in stones])
blur = blurred[(stone_chance(stones) > 0.9) & (stone_chance(blurred) < 0.1)][0]

# 6. A scan with a tumour that the model calls a stone
tumours = load_images(shifted[shifted["label"] == "Tumor"].sample(40, random_state=0)["path"])
tumour = tumours[stone_chance(tumours).argmax()]

cases = {
    "1. Barely visible stone": worst("turkey_184", "Kidney_stone"),
    "2. Stone in a noisy scan": worst("iraq_165", "Kidney_stone"),
    "3. Bright spots near the kidney": worst("turkey_313", "Normal"),
    "4. Contrast dye (Dhaka)": dye,
    "5. Blurred scan": blur,
    "6. Tumour": tumour,
}
truth = ["stone", "stone", "no stone", "no stone", "stone", "tumour"]
fig, axes = plt.subplots(2, 6, figsize=(18, 7.2))
for column, (title, image) in enumerate(cases.items()):
    chance = stone_chance(image[None])[0]
    print(f"{title}: truth {truth[column]}, stone chance {chance:.3f}")
    top, bottom = axes[:, column]
    top.imshow(image, cmap="gray", vmin=0, vmax=255)
    top.set_title(f"{title[0]}. Truth: {truth[column]}\nModel: {'stone' if chance > 0.5 else 'no stone'}", fontsize=19)
    bottom.imshow(image, cmap="gray", vmin=0, vmax=255)
    bottom.imshow(gradcam(model, Scans(image[None], [0], config["size"])[0][0]), cmap="jet", alpha=0.35, vmin=0, vmax=1)
    top.axis("off"), bottom.axis("off")
plt.tight_layout()
plt.savefig(ROOT / "results/figures/failures.png", dpi=110, bbox_inches="tight")
