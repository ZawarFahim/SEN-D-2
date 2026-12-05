# Model card: kidney stone triage

## The model

| | |
|---|---|
| What it does | Looks at one kidney CT image and answers "stone", "no stone" or "not sure" |
| Network | EfficientNet-B0, pretrained on ImageNet, 4.0M parameters, 16 MB |
| Input | Grey image, cropped to the body, 320 × 320 pixels |
| Training | 10 epochs, AdamW, learning rate 0.0001, batch size 32, seed 42 |
| Speed | 34 ms per scan on a laptop without a GPU |

## Intended use

Helping a radiologist decide which plain CT scan to read first. A radiologist still reads every scan.

**Do not use it for:**
- diagnosis, or sending a patient home
- scans taken with contrast dye
- very blurry or noisy scans
- cysts, tumours or any other problem
- pictures that are not kidney CT scans

## Data

| Use | Scans | With stones | From |
|---|---|---|---|
| Training | 3,504 | 1,591 | Iraq and Turkey |
| Validation | 702 | 316 | Iraq and Turkey |
| Test | 702 | 317 | Iraq and Turkey |
| Shifted test | 6,362 | 1,360 | Dhaka, Bangladesh |

- We split the images by patient, but the datasets do not give patient numbers. We estimated them from the times in the file names (Turkey) and from how similar the images are (Iraq).
- **Some Iraqi patients may be in both training and test.** We found 347 groups, but the dataset has 201 patients. The Turkish test scans are the safer estimate: stone recall 0.929, macro F1 0.952.
- Images with printed patient details were removed.
- We do not know the patients' ages, sexes or health, so we could not check whether the model works equally well for everyone.

## Results

Average of 3 training runs (± standard deviation). The test and Dhaka scans were scored once, after every choice was final.

| | Target | Test | Dhaka |
|---|---|---|---|
| Stone recall | at least 0.90 | 0.953 ± 0.005 | 0.969 ± 0.003 |
| Macro F1 | at least 0.75 on Dhaka | 0.972 ± 0.001 | **0.633 ± 0.049 (missed)** |
| Calibration error (ECE) | 0.10 or less | 0.021 ± 0.001 | **0.230 ± 0.044 (missed)** |

The app uses the seed 42 model. On the test scans, whole-patient resampling puts its stone recall between 0.90 and 0.98 (95% range).

## Safety checks

The app says "not sure" when the model is less than 90% sure, or when the picture looks unlike the training scans.

| Pictures | Marked "not sure" |
|---|---|
| Test scans | 4% |
| Dhaka scans | 68% |
| Ultrasound | 100% |

These checks do not catch everything. Of 317 stones in the test scans, 16 were missed and 10 of those had no warning.

## Known problems

- Many false alarms on scans with contrast dye.
- Misses small stones, and many more stones when the scan is blurry or noisy.
- Judges one image at a time, not the patient's whole scan.

Examples and fixes are in [failure_cases.md](failure_cases.md).

## Privacy

The app runs on your own computer and does not save or send the scans.
