# Failure cases

One real example of each way the final model fails. Top: the scan. Bottom: where the model looked for a stone.

![Failure cases](../results/figures/failures.png)

| # | What went wrong | Likely cause | How to fix it |
|---|---|---|---|
| 1 | **Barely visible stone.** Missed, and the model was sure. It missed 3 of this patient's 6 stone scans | At 320 × 320 pixels a tiny stone is only a few pixels wide, or not visible at all | Crop to the kidneys first, so small stones stay large. Check the label with a radiologist |
| 2 | **Stone in a noisy scan.** Missed, although the stone can be seen. It missed 3 of this patient's 5 stone scans | Grainy scans are rare in training. In our stress test, light noise raised missed stones from 4 to 28 of 316 | Add noise to the training scans |
| 3 | **Bright spots near the kidney.** A healthy scan was called a stone, with 98% confidence | The heatmap covers the kidney and the speckled bowel or stomach next to it, which can look like small stones | Train on more healthy scans like this one |
| 4 | **Contrast dye.** On average, 43% of the healthy Dhaka scans were called a stone | Dye makes kidneys and blood vessels bright, like stones. The training scans are mostly plain CT | Train on healthy scans with dye. Until then, the app asks for plain CT only |
| 5 | **Blurred scan.** In the stress test, strong blur raised missed stones from 4 to 128 of 316 | Blur spreads a small bright stone into the grey around it | Add blur to the training scans, and reject blurry scans |
| 6 | **Tumour.** Half of the tumour scans were called a stone | The model only knows "stone" and "no stone", and many of these scans also have dye | Add a class for other problems. The "not sure" checks already flag 81% of tumour scans |

The causes come from looking at the scans and heatmaps. They are likely, not proven.

## What we learned

- **The most dangerous mistake is a confident miss.** On the test scans, the app missed 16 of 317 stones, and 10 of them had no "not sure" warning. This is why a radiologist must still read every scan.
- **The model depends on brightness.** Cases 3, 4 and 6 are bright areas that are not stones. Cases 1, 2 and 5 are stones that do not stand out.
- **Good results on one hospital's scans do not guarantee good results on another's.** Macro F1 fell from 0.97 to 0.63 on the Dhaka scans.
