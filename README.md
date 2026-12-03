# SEN-D 2: Kidney Stone Triage

AI341 semester project. Extends [SEN-D](https://github.com/Bonevane/SEN-D) (August 2025).

## Steps and checks

Do not start a step until the check before it passes.

| Step | Do | Check |
|---|---|---|
| 1 | `pip install -r requirements.txt` | `python qa.py setup` |
| 2 | Copy the datasets into `data/` | `python qa.py data` |
| 3 | `python make_splits.py` | `python qa.py splits` |
| 4 | `python make_shifted.py` | `python qa.py shifted` |
| 5 | `python pack_data.py`, then upload `data/scans.npz` to Google Drive | The notebook loads 3,504 / 702 / 702 scans |
| 6 | Train the baseline: [open `baseline.ipynb` in Colab](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/baseline.ipynb) | The 5 QA cells in the notebook |
| 7 | Run ablations | Only one setting differs from the baseline; 3 seeds each; validation data only |
| 8 | Shrink the model | Small model gives the same answers after saving and reloading |
| 9 | Test trust | Recall is computed for `Kidney_stone`, not `Normal` |
| 10 | Run the Dhaka test | Run once, after every choice is final |
| 11 | Update the demo | Try a stone, a normal scan and a non-CT photo |

## Data

| Folder | Source |
|---|---|
| `data/raw/send/` | `Backend/Dataset` from SEN-D: [Iraq](https://www.kaggle.com/datasets/orvile/axial-ct-imaging-dataset-kidney-stone-detection) and [Turkey](https://github.com/yildirimozal/Kidney_stone_detection) |
| `data/shifted/dhaka/` | [Dhaka CT](https://www.kaggle.com/datasets/nazmul0087/ct-kidney-dataset-normal-cyst-tumor-and-stone). Never train or tune on this |
| `data/shifted/dhaka_audit.csv` | `kidney_images.csv` from the [Dhaka duplicate audit](https://www.kaggle.com/datasets/rajandasguptaml/ct-kidney-dhaka-duplicate-and-leakage-audit) |
| `data/ood/ultrasound/` | [Kidney ultrasound](https://www.kaggle.com/datasets/gurjeetkaurmangat/kidney-ultrasound-images-stone-and-no-stone) |

Datasets are not stored on GitHub.

## AI use

All the code and this README were written with Claude Code.
