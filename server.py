"""The web app: shows the website and checks the scans people upload.

Run:  python server.py        Then open http://localhost:8000
"""
import base64
import io
import json
import os
import sys
import urllib.request
from pathlib import Path
from threading import Lock

import numpy as np
import torch
import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from torch import nn
from torch.nn.functional import interpolate, normalize
from torchvision.models import get_model

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))  # prepare.py lives in src/
from prepare import prepare

FINAL = "image_size_seed42"
SURE = 0.9
MAX_BYTES = 20_000_000
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)

# Keep PyTorch single-threaded so small cloud containers (512 MB RAM) don't bloat thread arenas.
torch.set_num_threads(1)

app = FastAPI()
lock = Lock()  # the model checks one scan at a time


def ensure_file(path, env_var):
    """Return path if present, or download it from env_var when running in a fresh container."""
    if path.exists():
        return path
    url = os.environ.get(env_var, "").strip()
    if url:
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {path.name} from {env_var}...")
        urllib.request.urlretrieve(url, path)
        return path
    return None


def load_model(run):
    """Load the trained classifier and its input size on CPU."""
    run_file = ROOT / f"results/runs/{run}.json"
    config = json.loads(run_file.read_text())["config"] if run_file.exists() else {"model": "efficientnet_b0", "size": 320}
    weights_file = ensure_file(ROOT / f"models/{run}.pt", "MODEL_URL")
    if weights_file is None:
        raise RuntimeError(f"Missing models/{run}.pt. Add it to models/ or set MODEL_URL.")
    built = get_model(config["model"], weights=None)
    head = built.fc if hasattr(built, "fc") else built.classifier[-1]
    new_head = nn.Linear(head.in_features, 2)
    if hasattr(built, "fc"):
        built.fc = new_head
    else:
        built.classifier[-1] = new_head
    built.load_state_dict(torch.load(weights_file, map_location="cpu", weights_only=True))
    return built.eval(), config


def load_features(run):
    """Load precomputed L2-normalized training features for the familiarity check."""
    features_file = ensure_file(ROOT / f"models/{run}_features.npy", "FEATURES_URL")
    if features_file is not None:
        return np.load(features_file)
    if (ROOT / "data/scans.npz").exists():
        from train import load_data
        from trust import predict_with_features

        print("First start: learning what normal scans look like (about 2 minutes)")
        _, features = predict_with_features(model, load_data()["train"][0], config)
        (ROOT / "models").mkdir(exist_ok=True)
        np.save(ROOT / f"models/{run}_features.npy", features)
        return features
    raise RuntimeError(f"Missing models/{run}_features.npy. Add it to models/ or set FEATURES_URL.")


model, config = load_model(FINAL)
trust = json.loads((ROOT / f"results/trust_{FINAL}.json").read_text())
feature_bank = load_features(FINAL)


def to_tensor(scan):
    """Match train.Scans normalization for one prepared (H, W) uint8 scan."""
    x = torch.from_numpy(np.ascontiguousarray(scan)).to(torch.float32).div_(255.0).expand(3, -1, -1)
    return (x - MEAN) / STD


def predict_one(x):
    """Return logits and L2-normalized penultimate features for one tensor."""
    head = model.fc if hasattr(model, "fc") else model.classifier[-1]
    saved = []
    hook = head.register_forward_pre_hook(lambda module, inputs: saved.append(inputs[0].detach()))
    try:
        with torch.no_grad():
            logits = model(x[None])
    finally:
        hook.remove()
    return logits, normalize(saved[0]).numpy()


def gradcam(x, size):
    """Heatmap (0 to 1) of the areas that push the model towards 'stone'."""
    layer = model.features[-1] if hasattr(model, "features") else model.layer4[-1]
    saved = {}
    hook = layer.register_forward_hook(lambda module, inputs, output: saved.update(maps=output))
    try:
        logits = model(x[None])[0]
    finally:
        hook.remove()
    gradient = torch.autograd.grad(logits[1] - logits[0], saved["maps"])[0]
    weights = gradient.mean((2, 3), keepdim=True)
    heat = (weights * saved["maps"]).sum(1, keepdim=True).clamp(min=0)
    heat = interpolate(heat, size=(size, size), mode="bilinear")[0, 0].detach().numpy()
    return heat / (heat.max() + 1e-9)


def picture(array, kind):
    """Turn an image into text that a web page can show."""
    file = io.BytesIO()
    Image.fromarray(array).save(file, kind)
    return f"data:image/{kind.lower()};base64," + base64.b64encode(file.getvalue()).decode()


def check(image):
    """Return the app's answer for one picture."""
    size = config["size"]
    scan = np.asarray(prepare(image, size))
    x = to_tensor(scan)
    logits, features = predict_one(x)
    stone = (logits / trust["temperature"]).softmax(1)[0, 1].item()
    sure = max(stone, 1 - stone)
    result = {"scan": picture(np.asarray(prepare(image, 640)), "JPEG"), "sure": sure, "heat": None, "spot": None}

    dists = np.linalg.norm(feature_bank - features[0], axis=1)
    if float(np.partition(dists, 10)[:10].mean()) > trust["unfamiliar_limit"]:
        return {**result, "answer": "Not sure", "reason": "This picture looks unlike the scans the model learned from."}
    if sure < SURE:
        return {**result, "answer": "Not sure", "reason": f"The model is only {sure:.0%} sure."}
    result["reason"] = "The model is over 99% sure." if sure > 0.99 else f"The model is {sure:.0%} sure."
    if stone < 0.5:
        return {**result, "answer": "No stone"}

    # Show where the model looked: yellow to red, see-through where it did not look.
    heat = gradcam(x, size)
    glow = np.zeros((*heat.shape, 4), "uint8")
    glow[..., 0], glow[..., 1], glow[..., 3] = 255, 210 * (1 - heat), 190 * heat
    y, x_pos = np.where(heat > 0.7)
    spot = {"x": float(x_pos.mean() / heat.shape[1]), "y": float(y.mean() / heat.shape[0])} if len(x_pos) else None
    return {**result, "answer": "Stone", "heat": picture(glow, "PNG"), "spot": spot}


@app.get("/api/health")
def health():
    return {"status": "ok"}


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
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    port = int(os.environ.get("PORT", 8000))
    print(f"Open http://localhost:{port}")
    uvicorn.run(app, host=host, port=port, log_level="warning")
