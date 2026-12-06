"""Training code used by the baseline and every ablation. Change CONFIG values, not this file."""
import copy
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, f1_score
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision.models import get_model
from torchvision.transforms import v2

ROOT = Path(__file__).parent.parent
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
STONE = 1  # kidney stone is the positive class (the old SEN-D notebook measured "normal" by mistake)

CONFIG = {
    "name": "baseline",
    "model": "efficientnet_b0",   # any torchvision classifier, e.g. mobilenet_v3_large, resnet18
    "pretrained": True,           # start from ImageNet weights
    "size": 224,                  # input size, up to 320
    "augment": False,             # small random flips, rotations and zooms
    "class_weights": False,       # make mistakes on the rarer class cost more
    "label_smoothing": 0.0,
    "weight_decay": 0.01,
    "learning_rate": 1e-4,
    "batch_size": 32,
    "epochs": 10,
    "seed": 42,
}


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


class Scans(Dataset):
    def __init__(self, images, labels, size, augment=False):
        self.images, self.labels = images, labels
        steps = [v2.Resize((size, size), antialias=True)]
        if augment:
            steps += [v2.RandomHorizontalFlip(), v2.RandomAffine(10, translate=(0.05, 0.05), scale=(0.9, 1.1))]
        steps += [v2.ToDtype(torch.float32, scale=True), v2.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])]
        self.transform = v2.Compose(steps)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        image = torch.from_numpy(self.images[i]).expand(3, -1, -1)
        return self.transform(image), self.labels[i]


def load_data(file=ROOT / "data/scans.npz"):
    """Return {"train": (images, labels), "val": ..., "test": ...}."""
    packed = np.load(file)
    df = pd.read_csv(ROOT / "splits/splits.csv")
    if list(packed["paths"]) != list(df["path"]):
        raise ValueError("scans.npz does not match splits.csv. Run pack_data.py again.")
    images, labels = packed["images"], (df["label"] == "Kidney_stone").to_numpy().astype("int64")
    return {s: (images[df["split"] == s], labels[df["split"] == s]) for s in ["train", "val", "test"]}


def build_model(config):
    model = get_model(config["model"], weights="DEFAULT" if config["pretrained"] else None)
    head = model.fc if hasattr(model, "fc") else model.classifier[-1]
    new_head = nn.Linear(head.in_features, 2)
    if hasattr(model, "fc"):
        model.fc = new_head
    else:
        model.classifier[-1] = new_head
    return model.to(DEVICE)


def load_run(run):
    """Load a trained model and its settings."""
    file = ROOT / f"results/runs/{run}.json"
    config = json.loads(file.read_text())["config"] if file.exists() else CONFIG
    model = build_model({**config, "pretrained": False})
    model.load_state_dict(torch.load(ROOT / f"models/{run}.pt", map_location=DEVICE, weights_only=True))
    return model.eval(), config


def copy_teacher(student, teacher, temperature=4):
    """Distillation loss: small when the student gives the same probabilities as the teacher."""
    student, teacher = (nn.functional.log_softmax(logits / temperature, 1) for logits in [student, teacher])
    return nn.functional.kl_div(student, teacher, reduction="batchmean", log_target=True) * temperature ** 2


@torch.no_grad()
def predict(model, data, config):
    """Return the model's raw outputs (logits) and the true labels."""
    model.eval()
    loader = DataLoader(Scans(*data, config["size"]), batch_size=64)
    logits = torch.cat([model(x.to(DEVICE)).cpu() for x, _ in loader])
    return logits, torch.as_tensor(data[1])


def score(predicted, labels):
    (true_normal, false_alarms), (missed, found) = confusion_matrix(labels, predicted, labels=[0, STONE])
    return {
        "stone_recall": float(found / (found + missed)),
        "macro_f1": float(f1_score(labels, predicted, average="macro")),
        "accuracy": float((found + true_normal) / len(labels)),
        "missed_stones": int(missed),
        "false_alarms": int(false_alarms),
    }


def train(config, data, save=True):
    """Train on "train", keep the epoch with the lowest validation loss, return (model, results)."""
    set_seed(config["seed"])
    model = build_model(config)
    images, labels = data["train"]
    loader = DataLoader(Scans(images, labels, config["size"], config["augment"]),
                        batch_size=config["batch_size"], shuffle=True, drop_last=True)
    weights = None
    if config["class_weights"]:
        counts = np.bincount(labels)
        weights = torch.tensor(len(labels) / (2 * counts), dtype=torch.float32, device=DEVICE)
    loss_function = nn.CrossEntropyLoss(weights, label_smoothing=config["label_smoothing"])
    optimizer = torch.optim.AdamW(model.parameters(), config["learning_rate"], weight_decay=config["weight_decay"])

    # Distillation: with config["teacher"] set, half of the loss is copying that model (same input size).
    teacher = load_run(config["teacher"])[0] if config.get("teacher") else None

    history, best = [], None
    for epoch in range(config["epochs"]):
        model.train()
        total = 0
        for x, y in loader:
            x = x.to(DEVICE)
            logits = model(x)
            loss = loss_function(logits, y.to(DEVICE))
            if teacher:
                with torch.no_grad():
                    target = teacher(x)
                loss = (loss + copy_teacher(logits, target)) / 2
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item()
        logits, y = predict(model, data["val"], config)
        row = {"epoch": epoch + 1, "train_loss": total / len(loader),
               "val_loss": nn.functional.cross_entropy(logits, y).item(), **score(logits.argmax(1), y)}
        history.append(row)
        print("  ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items()))
        if best is None or row["val_loss"] < best["val_loss"]:
            best, best_weights = row, copy.deepcopy(model.state_dict())
    model.load_state_dict(best_weights)

    results = {"config": config, "best": best, "history": history, "torch": torch.__version__,
               "parameters": sum(p.numel() for p in model.parameters())}
    if save:
        run = f"{config['name']}_seed{config['seed']}"
        (ROOT / "models").mkdir(exist_ok=True)
        (ROOT / "results/runs").mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), ROOT / f"models/{run}.pt")
        (ROOT / f"results/runs/{run}.json").write_text(json.dumps(results, indent=2))
    return model, results
