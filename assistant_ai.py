"""Local retrieval and text generation. No image is sent to the language model."""

import json, re, hashlib, threading, urllib.request
from pathlib import Path
from functools import lru_cache
from llama_cpp import Llama, LlamaGrammar

FOODS = json.loads(Path("foods.json").read_text())
FIELDS = [
    "Energy (kcal)",
    "Fiber (g)",
    "Vitamin C (mg)",
    "Vitamin E (mg)",
    "Carbs (g)",
    "Sugars (g)",
    "Protein (g)",
    "Fat (g)",
    "Potassium (mg)",
    "Calcium (mg)",
]
SOURCE = "https://huggingface.co/bartowski/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-0.5B-Instruct-Q4_K_M.gguf"
DIGEST = "6eb923e7d26e9cea28811e1a8e852009b21242fb157b26149d3b188f3a8c8653"
lock = threading.Lock()


def portion(name, grams):
    if not 1 <= grams <= 1000:
        raise ValueError("Enter 1 to 1000 grams.")
    return {k: round(v * grams / 100, 4) for k, v in zip(FIELDS, FOODS[name][2:])}


@lru_cache(maxsize=1)
def engine():
    file = Path("qwen.gguf")
    if not file.exists():
        temp = file.with_suffix(".part")
        urllib.request.urlretrieve(SOURCE, temp)
        if hashlib.file_digest(temp.open("rb"), "sha256").hexdigest() != DIGEST:
            raise OSError("Incomplete model download")
        temp.replace(file)
    return Llama(
        model_path=str(file),
        n_ctx=1536,
        n_threads=4,
        verbose=False,
        chat_format="chatml",
    )


from time import perf_counter

TOPICS = [
    "energy",
    "fiber",
    "vitamin C",
    "vitamin E",
    "carbs",
    "sugars",
    "protein",
    "fat",
    "potassium",
    "calcium",
]
ALIASES = [
    r"calori|kcal|energy",
    r"fib[er]|roughage",
    r"vitamin\s*c\b|ascorbic",
    r"vitamin\s*e\b|tocopherol",
    r"carb",
    r"sugar",
    r"protein",
    r"\bfats?\b",
    r"potassium",
    r"calcium",
]
MODES = [
    "amount",
    "compare",
    "daily",
    "double",
    "half",
    "weekly",
    "rank",
    "explain",
    "unknown",
]
BANK = {}
for title, mode, template in [
    ("Serving", "amount", "How much {} is in my serving?"),
    ("Compare", "compare", "Which food has more {} at the same weight?"),
    ("Ranking", "rank", "Which of all twenty foods has the most {}?"),
]:
    BANK[title] = [(template.format(t), mode, t) for t in TOPICS]
BANK["Scenarios"] = [
    ("What if I eat this every day?", "daily", "fiber"),
    ("How many calories in half the serving?", "half", "energy"),
    ("What if I double the portion for protein?", "double", "protein"),
    ("How much fiber over a week at one serving a day?", "weekly", "fiber"),
    ("What does vitamin C do?", "explain", "vitamin C"),
    ("Why does vitamin E matter?", "explain", "vitamin E"),
    ("What is the role of fiber?", "explain", "fiber"),
    ("How much potassium in two servings?", "double", "potassium"),
]
NOTES = {
    "fiber": "Fiber and sufficient fluids help keep stools soft.",
    "vitamin C": "The body uses vitamin C to make collagen.",
    "vitamin E": "Vitamin E acts as an antioxidant.",
}


def plan(q):
    """Qwen translates English into a bounded operation and a field. No executable output."""

    def options(items):
        return " | ".join(json.dumps(s) for s in items)

    grammar = LlamaGrammar.from_string(
        'root ::= " " mode "|" field\nmode ::= '
        + options(MODES)
        + "\nfield ::= "
        + options(TOPICS),
        verbose=False,
    )
    prompt = (
        "Translate a question into operation|nutrient. Use amount for a single portion, compare for two foods, "
        "rank for all foods, explain for function, daily for daily intake. Calories means energy.\n"
        "How much protein is in this? -> amount|protein\nHow much fat in half a portion? -> half|fat\nWhich food has more sugar? -> compare|sugars\nWhich food is highest in fiber? -> rank|fiber\nHow many calories? -> amount|energy\nWhich has more vitamin C? -> compare|vitamin C\n"
        "What is the richest source of protein? -> rank|protein\nWhat if I eat it daily? -> daily|fiber\n"
        "What does vitamin E do? -> explain|vitamin E\nHow much sugar for seven days? -> weekly|sugars\n"
        "How much fat in two servings? -> double|fat\n" + q + " ->"
    )
    with lock:
        res = engine().create_completion(
            prompt=prompt, grammar=grammar, temperature=0, max_tokens=20
        )
    return res["choices"][0]["text"].strip()


def answer(name, grams, question, other=None):
    start = perf_counter()
    q = question.strip()
    if not 1 <= len(q) <= 220 or "<|" in q:
        raise ValueError("Enter an English question of 1–220 characters.")
    if re.search(
        r"diagnos|treat|medic|allerg|diabet|disease|cure|pregnan|dosage|cancer|blood pressure|weight loss|safe for|symptom",
        q,
        re.I,
    ):
        raise ValueError(
            "Medical decisions are outside this lab. Ask a qualified clinician."
        )
    if re.search(r"\d+\s*(?:g\b|grams?|kg)", q, re.I):
        raise ValueError(
            "Set the weight in the serving control, then ask without a weight."
        )
    mentioned = [
        n for n in FOODS if re.search(r"\b" + n.rstrip("s") + r"s?\b", q, re.I)
    ]
    if any(n not in (name, other) for n in mentioned):
        raise ValueError("Select the foods mentioned in your question first.")
    if (
        len(mentioned) == 1
        and mentioned[0] != name
        and not re.search("compar|more|less|than|versus|vs", q, re.I)
    ):
        raise ValueError("Select that food as the main item first.")
    vals = portion(name, grams)
    from kitchen import suggest

    if re.search(
        r"how many (apples|servings) should|improve my|blood sugar|cholesterol|lab results|blood test",
        q,
        re.I,
    ):
        raise ValueError(
            "A serving estimate cannot predict blood results or prescribe how much to eat."
        )
    if re.search(r"salad|recipe|snack idea", q, re.I):
        return suggest(name, q, engine, lock, LlamaGrammar)
    apples = re.search(r"\b(one|two|three|[0-9]+) (?:medium )?apples?\b", q, re.I)
    if apples and name == "Apple":
        count = int(
            {"one": "1", "two": "2", "three": "3"}.get(apples[1].lower(), apples[1])
        )
        if count not in (1, 2, 3):
            raise ValueError("This example supports one to three medium apples.")
        grams = 182 * count
        vals = portion(name, grams)
    if re.search(r"benefit|good for|why eat", q, re.I):
        q = "What if I eat this every day?"
    hits = [t for t, p in zip(TOPICS, ALIASES) if re.search(p, q, re.I)]
    if len(hits) > 1:
        raise ValueError("Ask about one nutrient at a time.")
    if re.search(
        "vitamin (?:a|b|d|k)\\b|sodium|iron|magnesium|zinc|recipe|variety|cultivar|cholesterol|vitamin b12",
        q,
        re.I,
    ):
        raise ValueError("That information is outside the ten stored nutrient fields.")
    raw = plan(q)
    mode, topic = raw.split("|")
    if hits:
        topic = hits[0]
    elif "collagen" in q.lower():
        topic = "vitamin C"
    rules = [
        ("rank", "all twenty|all 20|highest|richest|rank|most |lowest|least |top twenty"),
        (
            "compare",
            "compar|which (?:one |food )?(?:has|contains|is)|versus|\\bvs\\b|than |difference|more |less ",
        ),
        ("weekly", "week|seven days"),
        ("double", "double|two servings|twice"),
        ("half", "half"),
        ("daily", "daily|every day|each day"),
        ("explain", "collagen|role|what does|why |function|what is .* for"),
    ]
    explicit = next((m for m, p in rules if re.search(p, q, re.I)), None)
    if explicit:
        mode = explicit
    elif hits and re.search(
        r"how much|how many|contain|amount|provide|give me", q, re.I
    ):
        mode = "amount"
    if not hits and explicit == "daily":
        topic = "fiber"
    if not hits and not re.search(
        r"daily|every day|each day|digestion|collagen|antioxidant|nutri|bowel|muscle|fuel|sweet|regularity|kilojoule",
        q,
        re.I,
    ):
        mode = "unknown"
    if mode == "unknown":
        raise ValueError(
            "Try one of the ten nutrient fields or ask about daily intake."
        )
    field = FIELDS[TOPICS.index(topic)]
    unit = field.split("(")[1][:-1]
    a = vals[field]
    proof = (
        f"{FOODS[name][TOPICS.index(topic)+2]:g} {unit} × {grams} / 100 = {a:g} {unit}"
    )
    line = f"{name} provides {a:g} {unit} of {topic} per {grams} g."
    if mode == "compare":
        if not other or other == name:
            raise ValueError("Choose a second food for comparison.")
        b = portion(other, grams)[field]
        high, low = (name, other) if a > b else (other, name)
        if re.search("less|lower|fewer", q, re.I):
            high, low = low, high
        word = "less" if re.search("less|lower|fewer", q, re.I) else "more"
        line = (
            f"Both provide {a:g} {unit} of {topic} per {grams} g."
            if a == b
            else f"{high} has {word} {topic} than {low}. {name} has {a:g} {unit} and {other.lower()} has {b:g} {unit} per {grams} g."
        )
        proof = f"Absolute difference at {grams} g: {abs(a-b):g} {unit}"
    elif mode == "rank":
        low = bool(re.search("least|lowest", q, re.I))
        data = sorted(((portion(f, grams)[field], f) for f in FOODS), reverse=not low)
        line = (
            f'{"Lowest" if low else "Highest"} {topic} per {grams} g among the twenty foods: '
            + ", ".join(f for x, f in data if x == data[0][0])
            + f" ({data[0][0]:g} {unit})."
        )
        proof = "Top three in this order: " + " · ".join(
            f"{f} {x:g} {unit}" for x, f in data[:3]
        )
    elif mode in ["double", "half", "weekly"]:
        factor = {"double": 2, "half": 0.5, "weekly": 7}[mode]
        line = f"{factor:g} × {grams} g of {name.lower()} provides {a*factor:g} {unit} of {topic} in total."
        proof = f"{a:g} {unit} × {factor:g} = {a*factor:g} {unit}"
    elif mode == "daily":
        line = f"A daily {grams} g portion of {name.lower()} contributes {a:g} {unit} of {topic}. Individual effects depend on the whole diet."
    elif mode == "explain" and topic not in NOTES:
        raise ValueError("Function notes cover fiber and vitamins C and E.")
    if mode in ("explain", "daily", "amount") and topic in NOTES:
        line += " " + NOTES[topic]
    if apples and name == "Apple":
        line = f"Assuming {count} medium apple(s) at 182 g each. " + line
    return dict(
        text=line,
        proof=proof,
        raw=raw,
        route=mode + "|" + topic,
        ms=round(1000 * (perf_counter() - start)),
    )


def explain(*args):
    return answer(*args)["text"]


if __name__ == "__main__":
    print(answer("Apple", 100, "Which food has more vitamin C?", "Orange"))
