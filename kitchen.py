"""Small curated recipe catalog. Weights refer to washed, edible raw portions."""

import json, re
from pathlib import Path
from time import perf_counter

FOODS = json.loads(Path("foods.json").read_text())
CATALOG = [
    (
        "Orchard crunch",
        {"Apple": 100, "Carrot": 60, "Lemon": 10},
        "Grate the carrot. Cut the apple into matchsticks and toss both with fresh lemon juice.",
    ),
    (
        "Apple & grape bowl",
        {"Apple": 100, "Grapes": 60, "Pear": 60},
        "Core and dice the apple and pear. Quarter the grapes lengthwise and mix gently.",
    ),
    (
        "Citrus banana cup",
        {"Banana": 100, "Orange": 100, "Pineapple": 50},
        "Cut the orange segments and pineapple into small pieces. Fold in banana rounds just before serving.",
    ),
    (
        "Banana & pear salad",
        {"Banana": 90, "Pear": 100, "Lemon": 5},
        "Dice the pear and toss with lemon juice. Add the banana in thin half-moons.",
    ),
    (
        "Garden ribbons",
        {"Carrot": 80, "Cucumber": 90, "Lemon": 10},
        "Shave the carrot and cucumber into ribbons. Squeeze lemon over them and toss.",
    ),
    (
        "Sunshine slaw",
        {"Carrot": 80, "Orange": 90, "Apple": 50},
        "Grate the carrot and apple. Chop the orange and mix in the segments and their juice.",
    ),
    (
        "Chopped garden salad",
        {"Cucumber": 100, "Tomato": 100, "Lemon": 10},
        "Dice the cucumber and tomato. Toss with lemon juice and let the salad rest for two minutes.",
    ),
    (
        "Cucumber & grape crunch",
        {"Cucumber": 100, "Grapes": 60, "Apple": 50},
        "Slice the cucumber, quarter the grapes lengthwise and mix with diced apple.",
    ),
    (
        "Grape & citrus cup",
        {"Grapes": 70, "Orange": 90, "Pear": 60},
        "Quarter grapes lengthwise. Add orange segments and thin slices of pear.",
    ),
    (
        "Pineapple grape salad",
        {"Grapes": 70, "Pineapple": 100, "Banana": 50},
        "Cut grapes into quarters lengthwise. Add pineapple cubes and banana slices.",
    ),
    (
        "Lemon tomato salad",
        {"Lemon": 12, "Tomato": 130, "Carrot": 50},
        "Juice the lemon. Toss sliced tomato and finely grated carrot in the juice.",
    ),
    (
        "Lemon pear slaw",
        {"Lemon": 10, "Pear": 100, "Cucumber": 80},
        "Cut pear and cucumber into fine strips and dress with freshly squeezed lemon.",
    ),
    (
        "Orange & tomato plate",
        {"Orange": 110, "Tomato": 110, "Cucumber": 50},
        "Layer orange and tomato rounds. Scatter diced cucumber on top.",
    ),
    (
        "Orange orchard cup",
        {"Orange": 100, "Apple": 90, "Grapes": 40},
        "Cut the orange and apple into cubes. Fold in grapes quartered lengthwise.",
    ),
    (
        "Pear garden salad",
        {"Pear": 100, "Carrot": 60, "Cucumber": 60},
        "Slice the pear, shred the carrot and mix with diced cucumber.",
    ),
    (
        "Pear & pineapple bowl",
        {"Pear": 100, "Pineapple": 80, "Orange": 60},
        "Dice the pear and pineapple. Cut orange segments in half and stir through.",
    ),
    (
        "Pineapple cucumber salad",
        {"Pineapple": 110, "Cucumber": 100, "Lemon": 10},
        "Cut pineapple and cucumber into small cubes. Add lemon juice and serve chilled.",
    ),
    (
        "Tropical fruit cup",
        {"Pineapple": 100, "Banana": 70, "Apple": 60},
        "Combine diced pineapple and apple. Add sliced banana just before serving.",
    ),
    (
        "Tomato carrot crunch",
        {"Tomato": 120, "Carrot": 60, "Cucumber": 60},
        "Chop the tomato and cucumber. Fold in grated carrot and the tomato juices.",
    ),
    (
        "Tomato pineapple salsa",
        {"Tomato": 120, "Pineapple": 70, "Lemon": 8},
        "Dice tomato and pineapple finely. Mix with lemon juice and spoon into a small bowl.",
    ),
    ('Kiwi sunrise', {'Kiwi': 75, 'Orange': 80, 'Banana': 50}, 'Peel the kiwi and orange. Slice the kiwi and banana over the orange segments.'),
    ('Green orchard', {'Kiwi': 70, 'Cucumber': 90, 'Apple': 60}, 'Dice the peeled kiwi and cucumber. Toss with thin apple slices.'),
    ('Mango ribbons', {'Mango': 90, 'Carrot': 60, 'Lemon': 8}, 'Peel and pit the mango. Combine strips of mango with grated carrot and lemon juice.'),
    ('Tropical duo', {'Mango': 80, 'Pineapple': 90, 'Coconut': 12}, 'Cube the peeled mango and pineapple. Top with grated coconut.'),
    ('Ruby pear', {'Pomegranate': 50, 'Pear': 90, 'Orange': 60}, 'Scatter pomegranate arils over thin pear slices and orange segments.'),
    ('Ruby garden', {'Pomegranate': 45, 'Tomato': 90, 'Cucumber': 70}, 'Fold the arils into diced tomato and cucumber.'),
    ('Watermelon cooler', {'Watermelon': 150, 'Cucumber': 60, 'Lemon': 8}, 'Chill seedless melon cubes. Add cucumber slices and lemon juice.'),
    ('Pink summer cup', {'Watermelon': 120, 'Strawberry': 70, 'Kiwi': 40}, 'Slice hulled berries and peeled kiwi. Fold into seedless melon cubes.'),
    ('Strawberry citrus salad', {'Strawberry': 100, 'Orange': 75, 'Apple': 50}, 'Slice hulled berries and apple. Toss with orange segments and their juice.'),
    ('Berry banana bowl', {'Strawberry': 100, 'Banana': 70, 'Coconut': 8}, 'Layer sliced berries and banana. Sprinkle with grated coconut.'),
    ('Cherry orchard', {'Cherry': 85, 'Apple': 65, 'Pear': 60}, 'Pit and halve the cherries. Mix with diced apple and pear.'),
    ('Cherry citrus cup', {'Cherry': 80, 'Orange': 90, 'Lemon': 5}, 'Pit cherries and quarter them. Add orange segments and lemon juice.'),
    ('Grapefruit sunrise', {'Grapefruit': 100, 'Orange': 70, 'Pomegranate': 25}, 'Remove the citrus membranes. Serve the segments with pomegranate arils.'),
    ('Grapefruit crunch', {'Grapefruit': 90, 'Carrot': 50, 'Apple': 60}, 'Peel and segment grapefruit. Combine with grated carrot and apple.'),
    ('Coconut pineapple cup', {'Coconut': 20, 'Pineapple': 100, 'Banana': 50}, 'Grate fresh coconut meat over pineapple chunks and sliced banana.'),
    ('Coconut mango salad', {'Coconut': 18, 'Mango': 95, 'Kiwi': 55}, 'Dice peeled kiwi and mango. Fold in thin shavings of coconut meat.'),
    ('Two melon bowl', {'Cantaloupe': 110, 'Watermelon': 100, 'Lemon': 6}, 'Remove seeds and rind. Cube both melons and add lemon juice.'),
    ('Cantaloupe ribbons', {'Cantaloupe': 110, 'Cucumber': 70, 'Grapes': 40}, 'Scoop out melon balls. Mix with cucumber ribbons and quartered grapes.'),
    ('Lychee island cup', {'Lychee': 75, 'Pineapple': 80, 'Mango': 60}, 'Peel and pit the lychees. Halve them and add diced pineapple and mango.'),
    ('Lychee berry salad', {'Lychee': 70, 'Strawberry': 90, 'Orange': 40}, 'Peel and pit the lychees. Mix with sliced berries and orange segments.'),
]


def recipes(name):
    result = []
    for title, items, method in CATALOG:
        if next(iter(items)) != name:
            continue
        nutrients = [
            round(sum(FOODS[k][j] * g / 100 for k, g in items.items()), 2)
            for j in range(2, 12)
        ]
        result.append(dict(title=title, items=items, method=method, values=nutrients))
    return result


def suggest(name, q, engine, lock, grammar_type):
    """Retrieve two verified candidates and let Qwen choose based on the request."""
    start = perf_counter()
    a, b = recipes(name)
    if re.search(r"without|avoid|exclude|allerg|free of|no |instead of", q, re.I):
        raise ValueError(
            "This catalog cannot check exclusions. Review all ingredients before use."
        )

    def describe(r):
        return r["title"] + " with " + ", ".join(r["items"])

    prompt = (
        "Choose a recipe matching the request. Return A or B.\nA: "
        + describe(a)
        + "\nB: "
        + describe(b)
        + "\nRequest: "
        + q
        + "\nChoice:"
    )
    with lock:
        raw = (
            engine()
            .create_completion(
                prompt=prompt,
                grammar=grammar_type.from_string('root ::= " A" | " B"', verbose=False),
                temperature=0,
                max_tokens=4,
            )["choices"][0]["text"]
            .strip()
        )
    if raw not in ["A", "B"]:
        raise ValueError("Please rephrase your recipe request.")
    pick = 0 if raw == "A" else 1
    if re.search("fewer calories|lower calorie|less energy", q, re.I):
        pick = int(b["values"][0] < a["values"][0])
    elif re.search("more fib|higher fib", q, re.I):
        pick = int(b["values"][1] > a["values"][1])
    r = [a, b][pick]
    text = (
        r["title"]
        + ". "
        + ", ".join(f"{v} g {k.lower()}" for k, v in r["items"].items())
        + ". "
        + r["method"]
    )
    return dict(
        text=text,
        proof=f"One recipe serving · {r['values'][0]:g} kcal · {r['values'][1]:g} g fiber",
        raw="recipe " + raw,
        route="recipe " + "AB"[pick],
        ms=round(1000 * (perf_counter() - start)),
    )
