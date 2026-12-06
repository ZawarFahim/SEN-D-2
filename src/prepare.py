"""Turn any CT scan into the same format: cropped to the body, square, 320 x 320, grey.

Why: in the Iraqi data, full-size images were mostly "normal" and cropped ones mostly "stone",
so a model could read the label from the framing without looking at the kidneys.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

SIZE = 320


def prepare(image, size=SIZE):
    image = image.convert("L")
    small = image.copy()
    small.thumbnail((256, 256))
    scale = image.width / small.width

    # The body is the largest area that isn't background. Crop to it.
    mask = ndimage.binary_opening(np.asarray(small) > 6, iterations=2)
    areas, count = ndimage.label(mask)
    if count:
        body = np.bincount(areas.ravel())[1:].argmax() + 1
        y, x = np.where(areas == body)
        image = image.crop([round(v * scale) for v in (x.min(), y.min(), x.max() + 1, y.max() + 1)])

    # Pad to a square so the body is not stretched.
    side = max(image.size)
    square = Image.new("L", (side, side))
    square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    return square.resize((size, size), Image.LANCZOS)
