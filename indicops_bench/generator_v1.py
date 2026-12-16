"""Rebuild the frozen synthetic test sets. No model or network required."""

import json
from pathlib import Path
from random import Random

from .normalization import normalized

OUT = Path(__file__).resolve().parents[1] / "data/synthetic"
SEED = 36171
PRODUCTS = [
    ("arbi", "अरबी", 56),
    ("karela", "करेला", 51),
    ("kaddu", "कद्दू", 33),
    ("shakarkand", "शकरकंद", 74),
    ("mooli", "मूली", 26),
    ("kheera", "खीरा", 48),
    ("kala chana", "काला चना", 104),
    ("lobia", "लोबिया", 134),
    ("ragi", "रागी", 72),
    ("safed matar", "सफेद मटर", 97),
    ("makka", "मक्का", 41),
    ("jau", "जौ", 54),
    ("amrood", "अमरूद", 93),
    ("santara", "संतरा", 82),
    ("chikoo", "चीकू", 112),
    ("nashpati", "नाशपाती", 159),
    ("jamun", "जामुन", 187),
    ("kharbooja", "खरबूजा", 63),
]
CITIES = [
    "Pune",
    "Meerut",
    "Ludhiana",
    "Bikaner",
    "Jammu",
    "Panipat",
    "Gaya",
    "Ajmer",
    "Hubballi",
    "Kolhapur",
]
SLOTS = {"subah": "morning", "dopahar": "afternoon", "shaam": "evening"}
OPS = ("cancel", "add_and_cancel", "delta_edit", "price_distractor")
SYSTEM = (
    "Track the wholesale order. Later explicit changes override earlier requests. "
    'Use kg and INR per kg. Return exactly {"order_id":str,"city":str,'
    '"delivery_slot":"morning"|"afternoon"|"evening","items":[{"name":str,'
    '"qty":int,"unit_price":int}],"total_inr":int}. Sort by Roman product name. '
    "Use each product once. Set total_inr (a single plain integer only, "
    "never write a math formula or expression) to the final bill in rupees."
)


def state_row(i, rng, op):
    order = f"WH-{4000 + i}"
    city, other_city = rng.sample(CITIES, 2)
    slot, other_slot = rng.sample(list(SLOTS), 2)
    products = rng.sample(PRODUCTS, 4)
    cart = {}
    aliases = {}

    def add(product):
        name, hi, price = product
        aliases[hi] = name
        qty = rng.randint(2, 15)
        cart[name] = {"name": name, "qty": qty, "unit_price": price}
        return f"{qty} kg {name} ({hi}) ₹{price}/kg"

    first, second = add(products[0]), add(products[1])
    turns = [
        rng.choice(
            [
                f"Godown ka order {order}, {city}, {slot}. {first} aur {second} bhejna.",
                f"Order {order} likh lo. {first} + {second}. Delivery {city}, {slot}.",
            ]
        )
    ]
    target = rng.choice(list(cart))
    qty = cart[target]["qty"] + rng.choice([-1, 2, 4])
    cart[target]["qty"] = qty
    edits = [
        f"{target} ka total {qty} kg kar do.",
        f"Saath mein {add(products[2])} bhi chahiye.",
    ]
    tags = [op, "absolute_edit", "mixed_script"]
    if rng.random() < 0.35:
        city = other_city
        edits.append(f"Address badal gaya, ab {city} wale godown mein bhejna.")
        tags.append("city_change")
    rng.shuffle(edits)
    turns.extend(edits)
    name = rng.choice(list(cart))
    label = rng.choice([name, next(k for k, v in aliases.items() if v == name)])
    if op == "cancel":
        del cart[name]
        turns.append(f"{label} hata do, stock mil gaya.")
    elif op == "add_and_cancel":
        del cart[name]
        turns.append(f"{label} cancel karo, uski jagah {add(products[3])} bhej do.")
    elif op == "delta_edit":
        delta = rng.randint(1, 5)
        cart[name]["qty"] += delta
        turns.append(f"{label} mein {delta} kg aur badha do.")
    elif op == "price_distractor":
        turns.append(
            f"Doosri mandi mein {label} ₹{cart[name]['unit_price'] + 7}/kg hai. Apna rate mat badalna."
        )
        tags.append("intentional_noop")
    else:
        raise ValueError(op)
    if rng.random() < 0.5:
        slot = other_slot
        tags.append("slot_change")
        turns.append(f"Delivery {slot} ko kar dena.")
    messages = [{"role": "system", "content": SYSTEM}]
    for turn in turns:
        messages.extend(
            [
                {"role": "user", "content": turn},
                {
                    "role": "assistant",
                    "content": rng.choice(
                        ["Ji.", "Theek hai.", "ठीक है।", "Note kar liya."]
                    ),
                },
            ]
        )
    messages.append(
        {
            "role": "user",
            "content": "Return ONLY the final JSON state object. No explanation or markdown.",
        }
    )
    items = sorted(cart.values(), key=lambda x: x["name"])
    gold = {
        "order_id": order,
        "city": city,
        "delivery_slot": SLOTS[slot],
        "items": items,
        "total_inr": sum(x["qty"] * x["unit_price"] for x in items),
    }
    return {
        "id": f"state_v1_{i:03}",
        "split": "v1_synthetic",
        "domain": "wholesale",
        "phenomena": tags,
        "provenance": {"source": "synthetic", "seed": SEED, "operation": op},
        "messages": messages,
        "gold": gold,
        "aliases": aliases,
    }


EVENTS = [
    ("पुस्तक मेला", "पुस्तक"),
    ("नाटक का मंचन", "मंचन"),
    ("संगीत सभा", "संगीत"),
    ("चित्रकला प्रतियोगिता", "चित्रकला"),
    ("शतरंज प्रतियोगिता", "शतरंज"),
    ("कविता पाठ", "कविता"),
    ("विज्ञान प्रदर्शनी", "विज्ञान"),
    ("नृत्य समारोह", "नृत्य"),
    ("कहानी वाचन", "कहानी"),
    ("हस्तशिल्प प्रदर्शनी", "हस्तशिल्प"),
]
FORMATS = {
    "bullets": "exact_bullets",
    "json_deva": "exact_tips",
    "numbered_lines": "exact_lines",
}


def instruction_row(i, rng):
    event, word = EVENTS[i % len(EVENTS)]
    facts = [f"कक्ष {i // len(EVENTS) + 1}", f"शाम {rng.randint(4, 8)} बजे"]
    forbidden = rng.choice(["शुल्क", "पता", "टिकट", "संपर्क"])
    fmt = list(FORMATS)[i % 3]
    n = rng.randint(2, 4)
    rules = {
        "format": fmt,
        "script": "devanagari_values_only" if fmt == "json_deva" else "devanagari_only",
        "required_word": word,
        "forbidden_word": forbidden,
        "required_facts": facts,
    }
    rules[FORMATS[fmt]] = n
    if fmt == "bullets":
        rules.update(min_words=3 * n, max_words=14 * n)
        request = (
            f"ठीक {n} बिंदु लिखें। हर पंक्ति '- ' से शुरू करें। कुल {3 * n} से {14 * n} शब्द लिखें।"
        )
    elif fmt == "json_deva":
        rules["exact_keys"] = ["title", "tips"]
        request = f'केवल JSON दें। "title" में शीर्षक और "tips" में ठीक {n} अलग वाक्यों की सूची दें। शीर्षक में कम से कम एक शब्द हो।'
    else:
        rules.update(min_words_per_line=3, ascii_digits_only=rng.choice([True, False]))
        numbers = "केवल 1. 2." if rules["ascii_digits_only"] else "1. 2. या १. २."
        request = f"ठीक {n} पंक्तियाँ लिखें। क्रमांक {numbers} से शुरू करें। हर पंक्ति में कम से कम तीन शब्द हों।"
    context = rng.choice(
        [
            "समूह के लिए सूचना लिखें",
            "colony group ko bata do",
            "बच्चों को कार्यक्रम की जानकारी दें",
        ]
    )
    prompt = (
        f"{context}। कार्यक्रम है {event}। '{facts[0]}' और '{facts[1]}' दोनों जस के तस लिखें। "
        f"'{word}' शब्द ज़रूर लिखें। '{forbidden}' शब्द न लिखें। {request} "
        "हर बिंदु अलग हो और उसमें कम से कम दो शब्द हों। केवल देवनागरी में लिखें। "
        "दूसरी भाषाओं के प्रचलित शब्द भी देवनागरी में लिखें। तथ्यों में 0-9 और ०-९ दोनों मान्य हैं। अंक शब्द नहीं हैं।"
    )
    return {
        "id": f"inst_v1_{i:03}",
        "split": "v1_synthetic",
        "domain": "community_events",
        "phenomena": [fmt, "grounded_facts"],
        "provenance": {"source": "synthetic", "seed": SEED, "event": event},
        "messages": [{"role": "user", "content": prompt}],
        "rules": rules,
    }


def generate():
    rng = Random(SEED)
    ops = list(OPS) * 50
    rng.shuffle(ops)
    states = [state_row(i, rng, op) for i, op in enumerate(ops)]
    instructions = [instruction_row(i, rng) for i in range(200)]
    if len({normalized(r["messages"][0]["content"]) for r in instructions}) != 200:
        raise ValueError("duplicate instruction")
    return {"state": states, "inst": instructions}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for task, rows in generate().items():
        path = OUT / f"{task}_test_v1.jsonl"
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf8",
        )
        print(path, len(rows))


if __name__ == "__main__":
    main()
