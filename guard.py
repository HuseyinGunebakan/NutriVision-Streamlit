"""Independent CLIP gate. A negative decision never exposes a proposed food."""

import numpy as np
from PIL import Image, ImageOps
from functools import lru_cache
import onnxruntime as ort
from pathlib import Path
import threading, hashlib, urllib.request

URL = "https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/onnx/vision_model_quantized.onnx"
SHA = "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299"
LOCK = threading.Lock()
with np.load("labels.npz") as data:
    names = data["labels"].tolist()
    bank = data["vectors"]


@lru_cache(maxsize=1)
def clip():
    path = Path("models/vision.onnx")
    path.parent.mkdir(exist_ok=True)
    file = path if path.exists() else path.with_suffix(".part")
    if not path.exists():
        urllib.request.urlretrieve(URL, file)
    with file.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise OSError("Invalid CLIP download")
    if path != file:
        file.replace(path)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


from vision import NAMES
assert names[:len(NAMES)] == NAMES

def classify(image):
    crop = ImageOps.fit(
        image.convert("RGB"), (224, 224), method=Image.Resampling.BICUBIC
    )
    x = np.asarray(crop, dtype=np.float32) / 255
    x = (x - [0.48145466, 0.4578275, 0.40821073]) / [0.26862954, 0.26130258, 0.27577711]
    with LOCK:
        v = clip().run(
            ["image_embeds"],
            {"pixel_values": x.transpose(2, 0, 1)[None].astype("float32")},
        )[0][0]
    scores = bank @ (v / np.linalg.norm(v))
    k = int(scores.argmax())
    return names[k], float(scores[k]), float(scores[:len(NAMES)].max() - scores[len(NAMES):].max())


def reason(clip_result, predictions):
    label, similarity, gap = clip_result
    first, confidence = predictions[0]
    if gap <= 0 or similarity < 0.20:
        return "outside"
    if first == label and 0.70 <= confidence < 0.80 and gap >= 0.025 and similarity >= 0.25:
        return "review"
    if first != label and confidence >= 0.80 and gap >= 0.009 and label in NAMES:
        return "review"
    if first != label or confidence < 0.80 or gap < 0.009:
        return "uncertain"
    return "accepted"
