<div align="center">

# Kidney Stone Triage

**Read the urgent CT scan first.**
A deep learning system that finds kidney stones in CT scans, moves them to the front of the reading queue, and says “not sure” when it should not be trusted.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](requirements.txt)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.13-EE4C2C?logo=pytorch&logoColor=white)](src/train.py)
[![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-1.27-005CED?logo=onnx&logoColor=white)](src/shrink.py)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](server.py)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](web/)
[![Three.js](https://img.shields.io/badge/Three.js-0.187-000000?logo=threedotjs&logoColor=white)](web/src/Kidneys.jsx)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)](web/src/index.css)

[![Stone recall](https://img.shields.io/badge/stone_recall-0.953-2ea44f)](#results)
[![Macro F1](https://img.shields.io/badge/macro_F1-0.972-2ea44f)](#results)
[![Macro F1 new hospital](https://img.shields.io/badge/macro_F1_(new_hospital)-0.633-d73a49)](#results)
[![Parameters](https://img.shields.io/badge/parameters-4.0M-blue)](#results)
[![Speed](https://img.shields.io/badge/speed-44_ms%2Fscan_(CPU)-blue)](#results)

[![Report](https://img.shields.io/badge/Report-IEEE_PDF-B31B1B)](report/report.pdf)
[![Model card](https://img.shields.io/badge/Model_card-read-6f42c1)](docs/MODEL_CARD.md)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/notebooks/baseline.ipynb)

<img src="docs/hero.jpg" alt="The website: a headline reading “Read the urgent scan first”, two 3D glass kidneys with glowing spots, and a card showing a CT scan marked “Stone”" width="100%">

</div>

> [!WARNING]
> This is a student project, not a medical device. A radiologist must still read every scan. It works on **plain CT only**: contrast dye makes it see stones that are not there.

## Contents

- [How it works](#how-it-works)
- [Results](#results)
- [Quick start](#quick-start)
- [Reproduce everything](#reproduce-everything)
- [Project structure](#project-structure)
- [Data](#data)
- [Documents](#documents)
- [Team](#team)

## How it works

```mermaid
flowchart LR
    A[CT image] --> B[Crop to the body<br/>resize to 320 × 320]
    B --> C[EfficientNet-B0]
    C --> D{At least 90% sure<br/>and like the<br/>training scans?}
    D -- yes --> E[🔴 Stone: read first<br/>⚪ No stone: normal turn]
    D -- no --> F[🟡 Not sure: a person looks next]
```

| Feature | What it does |
|---|---|
| 🎯 **Triage, not diagnosis** | Changes the reading order. Never sends a patient home |
| 🤔 **“Not sure” option** | Declines to answer when it is under 90% sure, or when the picture looks unlike its training scans |
| 🔥 **Shows where it looked** | Grad-CAM heatmaps, checked with an erase test |
| 🔒 **Private** | Runs on your own computer. Scans are not saved or sent anywhere |
| ⚡ **Fast** | 44 ms per scan on a laptop CPU, 4.0M parameters |

## Results

Mean of 3 training runs. The test and Dhaka scans were scored **once**, after every choice was final.

| Scans | Stone recall | Macro F1 | Calibration error (ECE) |
|---|:---:|:---:|:---:|
| Test (Iraq and Turkey) | **0.953** ✅ | **0.972** | **0.021** ✅ |
| New hospital (Dhaka) | **0.969** ✅ | **0.633** | **0.230** |
| *Target* | *≥ 0.90* | *≥ 0.75 on Dhaka* | *≤ 0.10* |

**What we learned**

- 📏 **Image size mattered most.** Going from 224 to 320 pixels cut missed stones from about 28 to 5 of 316 validation scans.
- 🏥 **A new hospital broke it.** It called 43% of healthy Dhaka scans a stone, probably because of contrast dye. We did not retune on these scans, because they are only for testing.
- 📦 **Smaller is possible.** A ShuffleNetV2 model in 8-bit is 1.6 MB and runs in 4.5 ms, for about 0.01 less macro F1.
- ⚠️ **Confident misses are the real danger.** 16 of 317 test stones were missed, 10 of them without a warning.

<details>
<summary><b>Ablations (validation, 3 seeds)</b></summary>

| Version | Stone recall | Macro F1 |
|---|:---:|:---:|
| Baseline (EfficientNet-B0, 224 px) | 0.912 ± 0.022 | 0.936 ± 0.011 |
| **Input size: 320 px** | **0.985 ± 0.007** | **0.984 ± 0.004** |
| Augmentation | 0.945 ± 0.021 | 0.963 ± 0.003 |
| Label smoothing | 0.923 ± 0.024 | 0.938 ± 0.015 |
| Backbone: MobileNetV3 | 0.851 ± 0.054 | 0.816 ± 0.012 |

</details>

<details>
<summary><b>Failure cases</b></summary>

![Six failure cases with heatmaps](results/figures/failures.png)

Causes and fixes are in [failure_cases.md](docs/failure_cases.md).

</details>

## Quick start

You need Python 3.12 and the trained model files `models/image_size_seed42.pt` and `models/image_size_seed42_features.npy`. They are too big for GitHub, so ask the team for them.

```bash
git clone https://github.com/ZawarFahim/SEN-D-2.git
cd SEN-D-2
pip install -r requirements.txt
python server.py
```

Open **http://localhost:8000**, then drop in CT scans or click **Use 5 examples**.

<details>
<summary><b>Changing the website</b></summary>

The built website is already in `web/dist`. After changing anything in `web/src`:

```bash
cd web
npm install
npm run build
```

</details>

## Reproduce everything

Do not start a step until the check before it passes.

| Step | Do | Check |
|:---:|---|---|
| 1 | `pip install -r requirements.txt` | `python src/qa.py setup` |
| 2 | Copy the datasets into `data/` | `python src/qa.py data` |
| 3 | `python src/make_splits.py` | `python src/qa.py splits` |
| 4 | `python src/make_shifted.py` | `python src/qa.py shifted` |
| 5 | `python src/pack_data.py`, then upload `data/scans.npz` to Google Drive | The notebook loads 3,504 / 702 / 702 scans |
| 6 | Train the baseline in [![Colab](https://img.shields.io/badge/-baseline.ipynb-F9AB00?logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/notebooks/baseline.ipynb) | The 5 QA cells in the notebook |
| 7 | Run the ablations in [![Colab](https://img.shields.io/badge/-ablations.ipynb-F9AB00?logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/notebooks/ablations.ipynb) | One setting changed at a time; 3 seeds; validation data only |
| 8 | Train the small models in [![Colab](https://img.shields.io/badge/-shrink.ipynb-F9AB00?logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/ZawarFahim/SEN-D-2/blob/main/notebooks/shrink.ipynb), then `python src/shrink.py` | Stone recall stays close to the full model |
| 9 | `python src/trust.py`, `python src/occlusion.py` and `python src/gradcam.py image_size_seed42` | Wrong images are flagged, and the model looks at the stones |
| 10 | `python src/final_test.py practice`, then `python src/final_test.py` | Run once, after every choice is final |
| 11 | `python src/failures.py` and `python report/figures.py` | Figures appear in `results/figures/` and `report/figures/` |
| 12 | `python src/speed.py` | Both models are under 100 ms per scan |
| 13 | `python server.py`, then open http://localhost:8000 | Try a stone, a normal scan and a non-CT photo |

Seeds are fixed and every run saves its settings in `results/runs/`. To see the analysis without retraining, open [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb): it reads only the saved results and checks them.

## Project structure

```text
├── server.py              runs the model and serves the website
├── requirements.txt
├── src/                   project code
│   ├── train.py           training code used by every experiment
│   ├── prepare.py         crops each scan to the body and resizes it
│   ├── qa.py              checks to run between steps
│   ├── make_splits.py     cleans the data and splits it by patient
│   ├── make_shifted.py    lists the Dhaka and ultrasound test images
│   ├── pack_data.py       packs the scans into one file for Colab
│   ├── trust.py           calibration, "not sure" option, stress tests
│   ├── occlusion.py       stress test with parts of the scan covered
│   ├── gradcam.py         heatmaps and the erase test
│   ├── shrink.py          small, distilled and 8-bit models
│   ├── final_test.py      the one-time final test
│   ├── speed.py           times the models on the CPU
│   └── failures.py        draws the failure cases
├── notebooks/             Colab notebooks for training, and analysis.ipynb
├── splits/                which scan is in train, validation and test
├── results/
│   ├── runs/              settings and scores of every training run
│   ├── figures/           figures from the scripts
│   └── *.csv, *.json      summary tables and final test results
├── docs/                  model card, failure cases, requirements
├── report/                IEEE report and the script that draws its figures
└── web/                   the website (React, Tailwind CSS, Motion, Three.js)
```

## Data

| Folder | Source |
|---|---|
| `data/raw/send/` | [Iraq](https://www.kaggle.com/datasets/orvile/axial-ct-imaging-dataset-kidney-stone-detection) and [Turkey](https://github.com/yildirimozal/Kidney_stone_detection) |
| `data/shifted/dhaka/` | [Dhaka CT](https://www.kaggle.com/datasets/nazmul0087/ct-kidney-dataset-normal-cyst-tumor-and-stone). Never train or tune on this |
| `data/shifted/dhaka_audit.csv` | `kidney_images.csv` from the [Dhaka duplicate audit](https://www.kaggle.com/datasets/rajandasguptaml/ct-kidney-dhaka-duplicate-and-leakage-audit) |
| `data/ood/ultrasound/` | [Kidney ultrasound](https://www.kaggle.com/datasets/gurjeetkaurmangat/kidney-ultrasound-images-stone-and-no-stone) |

Datasets and trained models are not stored on GitHub.

## Documents

| | |
|---|---|
| 📄 [Report](report/report.pdf) | The full project in IEEE format |
| 🎯 [Requirements](docs/project_requirements.md) | Who it is for and what it must achieve |
| 🗂 [Model card](docs/MODEL_CARD.md) | What the model can and cannot do |
| 📊 [Analysis notebook](notebooks/analysis.ipynb) | Data, baseline against shifted test, calibration, “not sure”, stress tests, failure cases |
| 🔍 [Failure cases](docs/failure_cases.md) | Where it goes wrong, why, and how to fix it |

## Team

**Zawar Fahim** · **Asad Akmal** · **Ahmad Sajid**

AI341 Deep Neural Networks, Fall 2026, GIK Institute

