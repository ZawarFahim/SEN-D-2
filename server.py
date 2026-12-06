"""The web app: shows the website and checks the scans people upload.

Run:  python server.py        Then open http://localhost:8000
"""
import base64
import io
import json
import sys
from pathlib import Path
from threading import Lock

import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from sklearn.neighbors import NearestNeighbors

sys.path.insert(0, str(Path(__file__).parent / "src"))  # the project code lives in src/
from final_test import FINAL, SURE
from gradcam import gradcam
from prepare import prepare
from train import ROOT, Scans, load_data, load_run
from trust import predict_with_features

MAX_BYTES = 20_000_000
app = FastAPI()
lock = Lock()  # the model checks one scan at a time

model, config = load_run(FINAL)
trust = json.loads((ROOT / f"results/trust_{FINAL}.json").read_text())
features_file = ROOT / f"models/{FINAL}_features.npy"  # what the training scans look like to the model
if not features_file.exists():
    print("First start: learning what normal scans look like (about 2 minutes)")
    np.save(features_file, predict_with_features(model, load_data()["train"][0], config)[1])
known = NearestNeighbors(n_neighbors=10).fit(np.load(features_file))


def picture(array, kind):
    """Turn an image into text that a web page can show."""
    file = io.BytesIO()
    Image.fromarray(array).save(file, kind)
    return f"data:image/{kind.lower()};base64," + base64.b64encode(file.getvalue()).decode()


def check(image):
    """Return the app's answer for one picture."""
    scan = np.asarray(prepare(image))
    logits, features = predict_with_features(model, scan[None], config)
    stone = (logits / trust["temperature"]).softmax(1)[0, 1].item()
    sure = max(stone, 1 - stone)
    result = {"scan": picture(np.asarray(prepare(image, 640)), "JPEG"), "sure": sure, "heat": None, "spot": None}
    if known.kneighbors(features)[0].mean() > trust["unfamiliar_limit"]:
        return {**result, "answer": "Not sure", "reason": "This picture looks unlike the scans the model learned from."}
    if sure < SURE:
        return {**result, "answer": "Not sure", "reason": f"The model is only {sure:.0%} sure."}
    result["reason"] = "The model is over 99% sure." if sure > 0.99 else f"The model is {sure:.0%} sure."
    if stone < 0.5:
        return {**result, "answer": "No stone"}

    # Show where the model looked: yellow to red, see-through where it did not look.
    heat = gradcam(model, Scans(scan[None], [0], config["size"])[0][0])
    glow = np.zeros((*heat.shape, 4), "uint8")
    glow[..., 0], glow[..., 1], glow[..., 3] = 255, 210 * (1 - heat), 190 * heat
    y, x = np.where(heat > 0.7)
    spot = {"x": float(x.mean() / heat.shape[1]), "y": float(y.mean() / heat.shape[0])}
    return {**result, "answer": "Stone", "heat": picture(glow, "PNG"), "spot": spot}


@app.post("/api/check")
def check_upload(file: UploadFile):
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "This file is larger than 20 MB.")
    try:
        image = Image.open(io.BytesIO(content))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(400, "This file could not be opened as a picture.")
    with lock:
        return check(image)


app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True, check_dir=False))

if __name__ == "__main__":
    print("Open http://localhost:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")  # only this computer can open it
