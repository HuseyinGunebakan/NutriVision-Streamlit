from conversation import reply

"""Local web app. Only the static directory and named samples are served."""

from flask import Flask, request, jsonify, send_file
from vision import *
from assistant_ai import answer, BANK, FOODS, FIELDS
from pathlib import Path
import io, base64, json, csv, os, webbrowser, threading

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=11_000_000, TRUSTED_HOSTS=["localhost", "127.0.0.1"]
)
from guard import classify, reason
from kitchen import recipes

model = load()


def as_jpeg(x):
    buf = io.BytesIO()
    Image.fromarray((x.clamp(0, 1) * 255).byte().permute(1, 2, 0).numpy()).save(
        buf, "JPEG", quality=92
    )
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def inspect_image(image):
    x = transform(image).unsqueeze(0)
    with torch.no_grad():
        fmap = model.features(x)
    fmap.requires_grad_(True)
    logits = model.classifier(fmap.mean((2, 3)))[0]
    scores = logits.detach().softmax(0)
    winner = scores.argmax()
    (grad,) = torch.autograd.grad(logits[winner], fmap)
    # Spatial mean gradient gives each channel's weight for the predicted class.
    cam = (grad.mean((2, 3), keepdim=True) * fmap.detach()).sum(1, keepdim=True).relu()
    h = nn.functional.interpolate(
        cam, (224, 224), mode="bilinear", align_corners=False
    )[0]
    h = h / h.max().clamp(min=1e-8)
    rgb = (
        x[0] * torch.tensor(transform.std)[:, None, None]
        + torch.tensor(transform.mean)[:, None, None]
    )
    color = torch.cat([h * 2, 1 - (2 * h - 1).abs(), 1 - h]).clamp(0, 1)
    return dict(
        crop=as_jpeg(rgb),
        heat=as_jpeg(0.48 * rgb + 0.52 * color),
        scores=[
            [NAMES[i], float(scores[i])] for i in scores.argsort(descending=True)[:3]
        ],
    )


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/api/info")
def info():
    with open("qa.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return jsonify(
        foods=FOODS,
        recipes={name: recipes(name) for name in FOODS},
        guard=json.loads(Path("screening.json").read_text()),
        fields=FIELDS,
        bank={
            **{k: [r[0] for r in v] for k, v in BANK.items()},
            "Kitchen": [
                "Suggest a simple salad.",
                "Which recipe has more fiber?",
                "Which salad has fewer calories?",
                "What are the benefits of this food?",
            ],
        },
        metrics=json.loads(Path("metrics.json").read_text()),
        stress=json.loads(Path("stress.json").read_text()),
        qa=rows,
    )


@app.post("/api/scan")
def scan():
    sample = request.args.get("sample")
    try:
        if sample in ("apple", "banana"):
            src = "samples/" + sample + ".jpg"
        else:
            src = request.files["image"].stream
            if src.seek(0, 2) > 10000000:
                raise ValueError("File exceeds 10 MB.")
            src.seek(0)
        image = decode(src)
        result = inspect_image(image)
        try:
            screen = classify(image)
            decision = reason(screen, result["scores"])
        except Exception:
            app.logger.exception("Screening unavailable")
            return (
                jsonify(
                    error="Image check unavailable. Check the CLIP download and retry."
                ),
                503,
            )
        if decision not in ("accepted", "review"):
            message = (
                "No supported food detected. Use a single raw item from the supported list."
                if decision == "outside"
                else "Identification is uncertain. Try a sharp, centered photo of one supported food."
            )
            return jsonify(error=message, decision=decision), 422
        return jsonify(**result, decision=decision, screening_label=screen[0])
    except (OSError, ValueError, KeyError, Image.DecompressionBombError) as e:
        return (
            jsonify(
                error=(
                    str(e)
                    if isinstance(e, ValueError)
                    else "Invalid image. Try JPEG, PNG or WebP."
                )
            ),
            400,
        )


@app.post("/api/ask")
def ask():
    try:
        d = request.get_json()
        if (
            d["food"] not in FOODS
            or d.get("other") not in FOODS
            or type(d["grams"]) != int
            or not isinstance(d["q"], str)
        ):
            raise ValueError("Check the food, weight and question.")
        return jsonify(
            reply(d["food"], d["grams"], d["q"], d["other"], d.get("context"))
        )
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except (TypeError, KeyError):
        return jsonify(error="Invalid request."), 400
    except Exception:
        app.logger.exception("Inference failed")
        return (
            jsonify(
                error="Local model unavailable. Run python assistant_ai.py to check the download."
            ),
            503,
        )


if __name__ == "__main__":
    from waitress import serve

    if not os.getenv("NO_BROWSER"):
        threading.Timer(1, webbrowser.open, args=["http://127.0.0.1:8501"]).start()
    print("NutriVision at http://127.0.0.1:8501", flush=True)
    serve(app, host="127.0.0.1", port=8501, threads=4)
