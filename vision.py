from PIL import Image, ImageOps, ImageStat
from torchvision.models import mobilenet_v2, MobileNet_V2_Weights
import torch
from torch import nn

LABELS = {
    0: "Apple",
    1: "Banana",
    6: "Carrot",
    10: "Cucumber",
    14: "Grapes",
    17: "Lemon",
    21: "Orange",
    23: "Pear",
    25: "Pineapple",
    33: "Tomato",
    16: "Kiwi", 19: "Mango", 26: "Pomegranate", 35: "Watermelon",
    100: "Strawberry", 101: "Cherry", 102: "Grapefruit", 103: "Coconut",
    104: "Cantaloupe", 105: "Lychee",
}
NAMES = list(LABELS.values())
weights = MobileNet_V2_Weights.DEFAULT
transform = weights.transforms()
torch.set_num_threads(4)


def network(pretrained=False):
    net = mobilenet_v2(weights=weights if pretrained else None)
    net.classifier = nn.Linear(1280, len(NAMES))
    return net.eval()


def decode(file):
    image = Image.open(file, formats=["JPEG", "PNG", "WEBP"])
    if min(image.size) < 48 or image.width * image.height > 16000000:
        raise ValueError("Use at least 48 pixels per side and at most 16 MP.")
    image = ImageOps.exif_transpose(image).convert("RGB")
    if max(ImageStat.Stat(image.resize((64, 64))).stddev) < 5:
        raise ValueError("Image has too little detail.")
    return image


def load():
    model = network()
    model.load_state_dict(
        torch.load("produce.pt", map_location="cpu", weights_only=True)
    )
    return model.eval()


@torch.inference_mode()
def predict(net, image):
    scores = net(transform(image).unsqueeze(0)).softmax(1)[0]
    return [(NAMES[i], float(scores[i])) for i in scores.argsort(descending=True)[:3]]
