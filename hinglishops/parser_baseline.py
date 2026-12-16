"""Template-aware baseline. Only reads visible user turns. No labels or rule input."""

import json
import re


def parse_state(messages):
    turns = [m["content"] for m in messages if m["role"] == "user"]
    match = re.search(
        r"order ([\w-]+).*?(\w+), (subah|dopahar|shaam)\.", turns[0], re.IGNORECASE
    )
    if not match:
        return _legacy_patterns(turns)
    order, city, slot = match.groups()
    names = {}
    cart = {}
    for text in turns:
        for hi, name in names.items():
            text = text.replace(hi, name)
        if m := re.match(r"(.+?) (?:hata do|cancel karo)", text):
            cart.pop(m[1], None)
        for qty, name, hi, price in re.findall(
            r"(\d+) kg ([a-z ]+) \(([^)]+)\) ₹(\d+)/kg", text
        ):
            names[hi] = name
            cart[name] = {"name": name, "qty": int(qty), "unit_price": int(price)}
        if (m := re.match(r"(.+?) (ka total|mein) (\d+) kg", text)) and m[1] in cart:
            item = cart[m[1]]
            item["qty"] = int(m[3]) + (item["qty"] if m[2] == "mein" else 0)
        if m := re.search(r"ab (\w+) wale godown", text):
            city = m[1]
        if m := re.search(r"Delivery (\w+) ko", text):
            slot = m[1]
    return _serialize(cart, order, city, slot)


def _serialize(cart, order, city, slot):
    items = [cart[k] for k in sorted(cart)]
    return json.dumps(
        {
            "order_id": order,
            "city": city,
            "delivery_slot": {
                "subah": "morning",
                "dopahar": "afternoon",
                "shaam": "evening",
            }.get(slot, slot),
            "items": items,
            "total_inr": sum(x["qty"] * x["unit_price"] for x in items),
        }
    )


def shortcut(messages):
    """Reproduce the keyword and punctuation attack from the v0 audit."""
    text = messages[-1]["content"]
    count = re.search(r"(?:ठीक|EXACTLY|theek) (\d+)", text)
    words = re.findall(r"""['"]([\u0900-\u097f]+)['"]""", text)
    if not count or not words:
        return ""
    n = min(100, int(count[1]))
    if "tips" in text and "JSON" in text:
        return json.dumps(
            {"title": words[0], "tips": ["!!!!!"] * n}, ensure_ascii=False
        )
    return "\n".join(
        ("- " if "'- '" in text or "bullet" in text else f"{i}. ")
        + words[0]
        + " ! ! ! !"
        for i in range(1, n + 1)
    )


def _legacy_patterns(turns):
    """Handle the alternate order, price and correction phrases from E8."""
    order = re.search(r"order ([\w-]+)", turns[0], re.IGNORECASE)
    city = re.search(r"(\w+) (?:mein |में |address )", turns[0])
    if not order or not city:
        return "{}"
    city = city[1]
    slots = {
        "सुबह": "morning",
        "दोपहर": "afternoon",
        "शाम": "evening",
        "subah": "morning",
        "dopahar": "afternoon",
        "shaam": "evening",
        "morning": "morning",
        "afternoon": "afternoon",
        "evening": "evening",
    }
    slot = ""
    cart = {}
    for text in turns:
        for word in text.split():
            if word in slots:
                slot = slots[word]
        if m := re.search(r"Address bhi (\w+)", text):
            city = m[1]
        for qty, name, price in re.findall(
            r"(\d+)\s*kg ([a-z ]+?) (?:\((?:[^()]+?, )?|bhi add [^,]+, rate )?(?:rs |₹)(\d+)",
            text,
            re.IGNORECASE,
        ):
            cart[name] = {"name": name, "qty": int(qty), "unit_price": int(price)}
        for name in list(cart):
            token = r"\b" + re.escape(name) + " "
            if re.search(token + r"(?:cancel|cancl|हटा)", text):
                del cart[name]
            elif m := re.search(token + r"mein (\d+) kg aur", text):
                cart[name]["qty"] += int(m[1])
            elif (
                m := re.search(
                    token
                    + r"(?:\d+ kg (?:nahi|nhi), total |की quantity बदलकर |ko exact )(\d+)\s*kg",
                    text,
                )
            ) or (m := re.search(r"ho gaya, " + token + r"(\d+)kg", text)):
                cart[name]["qty"] = int(m[1])
    return _serialize(cart, order[1], city, slot)
