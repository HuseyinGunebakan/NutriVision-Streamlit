"""One bounded frame in the browser. No user identifiers or global chat state."""

import re
from assistant_ai import answer, TOPICS, ALIASES, FIELDS, FOODS
from kitchen import recipes

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "1": 1, "2": 2, "3": 3, "4": 4}


def reply(name, grams, q, other, previous=None):
    if not 1 <= grams <= 1000 or not 1 <= len(q.strip()) <= 220:
        raise ValueError("Check your serving and enter a short question.")
    base = dict(food=name, other=other, grams=grams)
    old = (
        previous
        if isinstance(previous, dict)
        and all(previous.get(k) == v for k, v in base.items())
        else {}
    )
    mode = old.get("mode")
    topic = old.get("topic")
    amount = old.get("weight")
    if (
        mode
        not in ("amount", "compare", "daily", "recipe", "weekly", "rank", "explain")
        or type(amount) not in (int, float)
        or not 0.5 <= amount <= 3000
        or topic not in TOPICS
    ):
        mode = None
    clean = q.lower().strip(" ?.!,")
    count = re.fullmatch(
        r"(?:(?:and|what about|how about|make it|for) )?(?:for )?(one|two|three|four|[1-4])(?: servings?| portions?| people| persons?)?",
        clean,
    )
    change = re.fullmatch(r"(?:and|how about|what about) (.+)", clean)
    switch = next(
        (
            t
            for t, pat in zip(TOPICS, ALIASES)
            if change
            and re.fullmatch(
                "(?:" + pat + r")(?:s|ories|ohydrates|er|re)?", change[1], re.I
            )
        ),
        None,
    )
    week = clean in (
        "and per week",
        "over a week",
        "what about a week",
        "and for a week",
        "per week",
        "and over a week",
        "for a week",
    )
    compare = clean in (
        "compare them",
        "which has more",
        "compare both",
        "and the other one",
    )
    if count or week or compare or switch:
        if not mode:
            raise ValueError("Start with a food question, then ask a follow-up.")
        if mode == "recipe":
            if not count or old.get("choice") not in ["A", "B"]:
                raise ValueError(
                    "Ask for a recipe serving count, for example “For two people?”"
                )
            r = recipes(name)[int(old["choice"] == "B")]
            n = NUMBERS[count[1]]
            ingredients = ", ".join(
                f"{v*n} g {k.lower()}" for k, v in r["items"].items()
            )
            return dict(
                text=f"For {n} {'person' if n==1 else 'people'}, use {ingredients}. "
                + r["method"],
                raw="previous recipe",
                route="scale recipe",
                proof=f"{r['title']} · {r['values'][0]:g} kcal per person",
                ms=0,
                context={
                    **base,
                    "choice": old["choice"],
                    "mode": "recipe",
                    "topic": "energy",
                    "weight": grams,
                },
                follow=True,
            )
        if count:
            amount = grams * NUMBERS[count[1]]
        if switch:
            topic = switch
        if compare:
            mode = "compare"
        if week:
            mode = "weekly"
        if mode in ["rank", "explain"]:
            mode = "amount"
        # Resolve pronouns first, then ask Qwen for the operation on the explicit topic.
        prompts = {
            "compare": f"Which has more {topic}?",
            "daily": f"How much {topic} every day?",
            "weekly": f"How much {topic} over a week?",
            "amount": f"How much {topic} is in this serving?",
        }
        if amount > 3000:
            raise ValueError("Use a smaller portion for this calculation.")
        result = answer(name, grams, prompts[mode], other)
        idx = TOPICS.index(topic)
        unit = FIELDS[idx].split("(")[1][:-1]
        a = FOODS[name][idx + 2] * amount / 100

        def fmt(x):
            return f"{x:.2f}".rstrip("0").rstrip(".")

        result["proof"] = (
            f"{FOODS[name][idx+2]:g} {unit} × {amount} / 100 = {fmt(a)} {unit}"
        )
        if mode == "weekly":
            text = f"At {amount} g of {name.lower()} each day, seven days add up to {fmt(a*7)} {unit} of {topic}."
            result["proof"] += f" per day × 7 ≈ {fmt(a*7)} {unit}"
        elif mode == "compare":
            b = FOODS[other][idx + 2] * amount / 100
            text = (
                f"Both foods have the same amount of {topic}."
                if a == b
                else f"{name if a>b else other} has more {topic}."
            )
            text += f" For {amount} g each, {name.lower()} provides {fmt(a)} {unit} and {other.lower()} provides {fmt(b)} {unit}."
            result["proof"] = (
                f"Absolute difference at {amount} g = {fmt(abs(a-b))} {unit}"
            )
        else:
            text = (
                f"That comes to {fmt(a)} {unit}"
                + ("" if topic == "energy" else " of " + topic)
                + f" for {amount} g of {name.lower()}"
                + (" per day." if mode == "daily" else ".")
            )
        result.update(text=text, follow=True, route=mode + "|" + topic)
    else:
        result = answer(name, grams, q, other)
        amount = grams
        if result["route"].startswith("recipe"):
            result["context"] = {
                **base,
                "choice": result["route"][-1],
                "mode": "recipe",
                "topic": "energy",
                "weight": grams,
            }
            return result
        mode, topic = result["route"].split("|")
        if mode == "double":
            mode = "amount"
            amount = grams * 2
        if mode == "half":
            mode = "amount"
            amount = grams / 2
        apple = re.search(r"\b(one|two|three|[1-3]) (?:medium )?apples?\b", clean)
        if apple and name == "Apple":
            amount = 182 * NUMBERS[apple[1]]
        if mode == "daily" and topic == "fiber":
            result["text"] = (
                f"A daily serving of {amount} g of {name.lower()} adds {FOODS[name][3]*amount/100:.2f} g of fiber. The overall effect depends on the rest of your diet."
            )
    result["context"] = {**base, "mode": mode, "topic": topic, "weight": amount}
    return result
