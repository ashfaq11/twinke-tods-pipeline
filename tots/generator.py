"""Original short learning rhymes built from templates (colours, numbers, animals, ...).

Every call with a different seed picks different words, so each song is new.
The returned id encodes the picks, so the state file can stop exact repeats.
"""
import random

COLOURS = {
    "red": ["apple", "fire truck", "strawberry", "ladybug"],
    "yellow": ["sun", "banana", "duckling", "lemon"],
    "blue": ["sky", "whale", "blueberry", "ocean"],
    "green": ["frog", "leaf", "turtle", "grass"],
    "orange": ["orange", "carrot", "pumpkin", "goldfish"],
    "purple": ["grapes", "butterfly", "plum", "flower"],
    "pink": ["pig", "flamingo", "cupcake", "balloon"],
    "white": ["cloud", "bunny", "snowman", "sheep"],
}
ANIMALS = {  # name: (sound, emoji, action)
    "cow": ("moo", "🐄", "munching grass"), "duck": ("quack", "🦆", "splashing in the pond"),
    "dog": ("woof", "🐶", "wagging its tail"), "cat": ("meow", "🐱", "chasing a ball"),
    "sheep": ("baa", "🐑", "jumping the fence"), "pig": ("oink", "🐷", "rolling in mud"),
    "horse": ("neigh", "🐴", "running in the field"), "hen": ("cluck", "🐔", "pecking at seeds"),
    "frog": ("ribbit", "🐸", "hopping on lily pads"), "owl": ("hoot", "🦉", "sitting in a tree"),
    "lion": ("roar", "🦁", "napping in the sun"), "bee": ("buzz", "🐝", "visiting flowers"),
}
SHAPES = {  # shape: (fact line, thing)
    "circle": ("It goes round and round with no corners at all!", "a pizza"),
    "square": ("Four sides the same, one, two, three, four!", "a window"),
    "triangle": ("Three sides and three pointy corners!", "a slice of cake"),
    "star": ("Five little points that sparkle and shine!", "the night sky"),
    "heart": ("A happy shape that says I love you!", "a valentine card"),
    "rectangle": ("Two long sides and two short sides!", "a door"),
}
FRUITS = {"apple": "red", "banana": "yellow", "mango": "orange", "grapes": "green",
          "watermelon": "green", "strawberry": "red", "orange": "orange", "kiwi": "brown"}
VEHICLES = {"car": "beep beep", "train": "choo choo", "bus": "honk honk", "bike": "ring ring",
            "boat": "toot toot", "plane": "zoom zoom", "fire truck": "nee naw"}
NUM = ["One", "Two", "Three", "Four", "Five"]


def _colours(r):
    picks = r.sample(list(COLOURS), 4)
    lines = []
    scenes = []
    for c in picks:
        obj = r.choice(COLOURS[c])
        C = c.capitalize()
        lines += [f"{C}, {c}, I can see {c}!", f"A {c} {obj} for you and me!"]
        scenes.append(f"a big bright {c} {obj} with everything around in shades of {c}")
    lines += ["Colours, colours, everywhere,", "Colours here and colours there!"]
    return {"id": "gen-colours-" + "-".join(picks), "title": f"Colours Song: {', '.join(p.capitalize() for p in picks)}",
            "lines": lines, "scenes": scenes, "emoji": ["🎨", "🌈", "🖍️"], "topic": "colours"}


def _counting(r):
    a = r.choice(list(ANIMALS))
    sound, emo, action = ANIMALS[a]
    lines = []
    for i, n in enumerate(NUM):
        noun = a if i == 0 else (a if a in ("sheep",) else a + ("es" if a.endswith("s") else "s"))
        lines.append(f"{n} little {noun} {'is' if i == 0 else 'are'} {action},")
        if i % 2 == 1:
            lines.append(f"{sound.capitalize()}, {sound}, let's count some more!")
    lines += [f"Five little {a if a == 'sheep' else a + 's'}, hip hip hooray!", "Counting is fun, let's count every day!"]
    return {"id": f"gen-count-{a}", "title": f"Five Little {a.title()}{'' if a == 'sheep' else 's'} | Counting Song",
            "lines": lines, "scenes": [f"{k} cute cartoon {a}s {action}" for k in ("one", "three", "five")],
            "emoji": [emo, "🔢", "⭐"], "topic": "numbers"}


def _animal_sounds(r):
    picks = r.sample(list(ANIMALS), 4)
    lines, scenes = [], []
    for a in picks:
        s = ANIMALS[a][0]
        lines += [f"The {a} on the farm says {s}, {s}!", f"{s.capitalize()}, {s} here, and {s}, {s} there!"]
        scenes.append(f"a happy cartoon {a} {ANIMALS[a][2]} on a sunny farm")
    lines += ["All the animals sing along,", "Thank you for singing our animal song!"]
    return {"id": "gen-sounds-" + "-".join(sorted(picks)), "title": "Animal Sounds Song: " + ", ".join(p.title() for p in picks),
            "lines": lines, "scenes": scenes, "emoji": [ANIMALS[p][1] for p in picks[:3]], "topic": "animals"}


def _shapes(r):
    picks = r.sample(list(SHAPES), 3)
    lines, scenes = [], []
    for s in picks:
        fact, thing = SHAPES[s]
        lines += [f"This is a {s}, a {s}, a {s},", fact, f"I see a {s} in {thing}!"]
        scenes.append(f"a giant friendly {s} character next to {thing}")
    lines += ["Shapes, shapes, I know my shapes!"]
    return {"id": "gen-shapes-" + "-".join(sorted(picks)), "title": "Shapes Song: " + ", ".join(p.title() for p in picks),
            "lines": lines, "scenes": scenes, "emoji": ["🔺", "⭕", "⭐"], "topic": "shapes"}


def _fruits(r):
    picks = r.sample(list(FRUITS), 4)
    lines, scenes = [], []
    for f in picks:
        lines += [f"Yummy, yummy, {f}, {f}!", f"{FRUITS[f].capitalize()} and sweet, a healthy treat!"]
        scenes.append(f"a smiling cartoon {f} in a fruit basket")
    lines += ["Eat your fruits every day,", "Then we'll all go out and play!"]
    return {"id": "gen-fruits-" + "-".join(sorted(picks)), "title": "Yummy Fruits Song: " + ", ".join(p.title() for p in picks),
            "lines": lines, "scenes": scenes, "emoji": ["🍎", "🍌", "🍇"], "topic": "fruits"}


def _vehicles(r):
    picks = r.sample(list(VEHICLES), 4)
    lines, scenes = [], []
    for v in picks:
        s = VEHICLES[v]
        lines += [f"The {v} goes {s}, {s}, {s}!", f"The {v} goes {s}, all through the town!"]
        scenes.append(f"a cute smiling {v} driving through a colourful toy town")
    lines += ["Vroom, vroom, off we go,", "Fast and fast and then go slow!"]
    return {"id": "gen-vehicles-" + "-".join(sorted(picks)), "title": "Vehicles Sounds Song: " + ", ".join(p.title() for p in picks),
            "lines": lines, "scenes": scenes, "emoji": ["🚗", "🚂", "✈️"], "topic": "vehicles"}


def _abc(r):
    words = {"A": "apple", "B": "ball", "C": "cat", "D": "dog", "E": "elephant", "F": "fish", "G": "giraffe",
             "H": "hat", "I": "ice cream", "J": "jelly", "K": "kite", "L": "lion", "M": "monkey", "N": "nest",
             "O": "owl", "P": "panda", "Q": "queen", "R": "rabbit", "S": "sun", "T": "tiger", "U": "umbrella",
             "V": "violin", "W": "whale", "X": "xylophone", "Y": "yo-yo", "Z": "zebra"}
    start = r.randrange(0, 23)
    letters = list(words)[start:start + 4]
    lines, scenes = [], []
    for L in letters:
        w = words[L]
        lines += [f"{L} is for {w}, {L}, {L}, {L}!", f"{w.capitalize()} starts with letter {L}!"]
        scenes.append(f"a giant colourful letter {L} next to a cute {w}")
    lines += ["A, B, C, learn with me,", "Letters are fun as fun can be!"]
    return {"id": "gen-abc-" + "".join(letters), "title": f"Phonics Song: Letters {letters[0]} to {letters[-1]}",
            "lines": lines, "scenes": scenes, "emoji": ["🔤", "📚", "✏️"], "topic": "letters"}


THEMES = [_colours, _counting, _animal_sounds, _shapes, _fruits, _vehicles, _abc]


def generate(seed, avoid_topics=(), used_ids=()):
    r = random.Random(seed)
    themes = [t for t in THEMES if t.__name__.strip("_") not in avoid_topics] or THEMES
    for _ in range(200):
        song = r.choice(themes)(r)
        if song["id"] not in used_ids:
            return song
    return song
