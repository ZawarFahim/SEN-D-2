# Requirements

Written before any final test result was seen.

## 1. The problem

A radiologist has many CT scans to read, usually in the order they arrive. A patient with a kidney stone may be in pain and waiting behind scans that show nothing. Small stones are also easy to overlook.

## 2. The decision

Our app helps the **radiologist** decide **which CT scan to read first**.

| The app says | What happens next |
|---|---|
| Stone | The scan moves to the front of the queue |
| Not sure | The scan is read next, after the "stone" scans |
| No stone | The scan is read in its normal turn |

A radiologist still reads every scan. The app changes the order, never the diagnosis.

## 3. Stakeholders, most important first

| Rank | Stakeholder | What they want most | How we measure it |
|---|---|---|---|
| 1 | Patient | No missed stones, and honest confidence | Stone recall, calibration error |
| 2 | Radiologist | Few false alarms and few "not sure" scans | Macro F1, share of scans marked "not sure" |
| 3 | Hospital | Works on the computers it already has | Time per scan, number of parameters |

## 4. Conflicts

- **Patient and radiologist:** a stricter "not sure" rule misses fewer stones but gives the radiologist more scans to check early. On 702 validation scans, asking for 99% confidence instead of 90% cut missed stones from 3 to 1, but raised "not sure" scans from 21 to 129.
- **Patient and hospital:** larger images find more stones but take longer. Going from 224 to 320 pixels raised stone recall from 91% to 98.5%, and the time from 19 ms to 34 ms per scan.

When they disagree, **the patient comes first**, because a missed stone can harm someone and a false alarm costs a few minutes. The limit is the radiologist's time: if too many scans are marked urgent, the queue is no longer useful. That is why we chose 90% confidence and not 99%.

## 5. Which mistake is worse?

- **A missed stone** leaves the patient waiting in pain, and the stone could cause an infection or block the kidney.
- **A false alarm** means a healthy scan is read a little early.

A missed stone is worse, so stone recall is our first target and the app says "not sure" when it has doubts.

## 6. Targets

| What | Brief's target | Our target |
|---|---|---|
| Stone recall | at least 90% | at least 90% |
| Macro F1 on scans from another hospital (Dhaka) | at least 75% | at least 75% |
| Parameters | 25M or fewer | 25M or fewer |
| Time per scan | 100 ms or less | 100 ms or less |
| Calibration error (ECE) | 0.10 or less | 0.10 or less |

We kept all of the brief's targets.

## 7. What the app must not be used for

- Sending a patient home without a radiologist reading the scan.
- Finding other problems, such as cysts or tumours.
- Pictures that are not kidney CT scans, such as ultrasound or X-ray.
- Very blurry or noisy scans. Our stress tests show that it misses many more stones on them.
