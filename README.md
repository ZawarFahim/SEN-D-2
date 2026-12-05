# SEN-D 2: Kidney Stone Triage

AI341 semester project.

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
| 7 | Run ablations: [open `ablations.ipynb` in Colab](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/ablations.ipynb) | Only one setting differs from the baseline; 3 seeds each; validation data only |
| 8 | Train the small models: [open `shrink.ipynb` in Colab](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/shrink.ipynb), then run `python shrink.py` | Stone recall stays close to the full model after shrinking |
| 9 | `python trust.py` and `python gradcam.py image_size_seed42` | Wrong images are flagged, and the model looks at the stones |
| 10 | `python final_test.py practice`, then `python final_test.py` | Run once, after every choice is final |
| 11 | `python server.py`, then open http://localhost:8000 | Try a stone, a normal scan and a non-CT photo |

## The website

`server.py` runs the model and shows the website in `web/`. The website is built with React, Tailwind CSS, Motion and Three.js. After changing it, run `npm install` once and then `npm run build` inside `web/`.

## Documents

- [Report](report/report.pdf): the full project in IEEE format
- [Requirements](project_requirements.md): who it is for and what it must achieve
- [Model card](MODEL_CARD.md): what the model can and cannot do
- [Failure cases](failure_cases.md): where it goes wrong, why, and how to fix it

## Data

| Folder | Source |
|---|---|
| `data/raw/send/` | [Iraq](https://www.kaggle.com/datasets/orvile/axial-ct-imaging-dataset-kidney-stone-detection) and [Turkey](https://github.com/yildirimozal/Kidney_stone_detection) |
| `data/shifted/dhaka/` | [Dhaka CT](https://www.kaggle.com/datasets/nazmul0087/ct-kidney-dataset-normal-cyst-tumor-and-stone). Never train or tune on this |
| `data/shifted/dhaka_audit.csv` | `kidney_images.csv` from the [Dhaka duplicate audit](https://www.kaggle.com/datasets/rajandasguptaml/ct-kidney-dhaka-duplicate-and-leakage-audit) |
| `data/ood/ultrasound/` | [Kidney ultrasound](https://www.kaggle.com/datasets/gurjeetkaurmangat/kidney-ultrasound-images-stone-and-no-stone) |

Datasets are not stored on GitHub.
