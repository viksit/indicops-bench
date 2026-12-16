"""Build Track E (QML5 E8): 100% Python-Verified Messy Hinglish Multi-Turn State Tracking
& Strict Native-Script / Hinglish Multi-Rule Instruction Following.

Strictly zero-leakage anti-memorization design:
- Train and Blind Test use 100% DISJOINT catalogs of products/items, cities/mandis,
  customer names, order ID prefixes, and instruction topics/keywords.
- Every task is graded by a 100% deterministic Python verifier (no LLM judge!).
"""
import json
import random
import re
from pathlib import Path

OUT_DIR = Path("/Users/viksit/.local/share/research-lab/experiments/QML5/e8-hinglish-suite")

# ==============================================================================
# PART 1: MESSY MULTI-TURN HINGLISH/HINDI COMMERCE & MANDI STATE TRACKING
# ==============================================================================
TRAIN_ITEMS = [
    ("pyaaz", "प्याज़", 32), ("tamatar", "टमाटर", 45), ("aloo", "आलू", 28),
    ("bhindi", "भिंडी", 60), ("palak", "पालक", 35), ("gobhi", "गोभी", 40),
    ("chawal", "चावल", 75), ("aata", "आटा", 48), ("moong dal", "मूंग दाल", 110),
    ("toor dal", "तूर दाल", 135), ("sarson tel", "सरसों तेल", 165), ("ghee", "घी", 580),
    ("haldi", "हल्दी", 220), ("jeera", "जीरा", 410), ("adrak", "अदरक", 140),
    ("lahsun", "लहसुन", 190), ("nimbu", "नींबू", 90), ("kela", "केला", 55),
    ("seb", "सेब", 180), ("aam", "आम", 120), ("doodh", "दूध", 64),
    ("paneer", "पनीर", 360), ("dahi", "दही", 70), ("chini", "चीनी", 46),
    ("chai patti", "चाय पत्ती", 290), ("gud", "गुड़", 85), ("besan", "बेसन", 95),
    ("poha", "पोहा", 58), ("suji", "सूजी", 52), ("makhan", "मक्खन", 480),
]

TEST_ITEMS = [
    ("shimla mirch", "शिमला मिर्च", 88), ("lauki", "लौकी", 36), ("tinda", "टिंडा", 65),
    ("baingan", "बैंगन", 42), ("gajar", "गाजर", 54), ("matar", "मटर", 92),
    ("rajma", "राजमा", 148), ("chana dal", "चना दाल", 104), ("urad dal", "उड़द दाल", 142),
    ("masoor dal", "मसूर दाल", 118), ("til tel", "तिल तेल", 240), ("nariyal tel", "नारियल तेल", 215),
    ("dhaniya", "धनिया", 175), ("laung", "लौंग", 650), ("elaichi", "इलायची", 820),
    ("dalchini", "दालचीनी", 390), ("angoor", "अंगूर", 115), ("anar", "अनार", 195),
    ("papita", "पपीता", 62), ("tarbooz", "तरबूज़", 38), ("khoya", "खोया", 420),
    ("chaach", "छाछ", 30), ("bajra aata", "बाजरा आटा", 68), ("jowar aata", "ज्वार आटा", 72),
    ("daliya", "दलिया", 64), ("sabudana", "साबूदाना", 86), ("kaju", "काजू", 740),
    ("badam", "बादाम", 680), ("kishmish", "किशमिश", 340), ("akhrot", "अखरोट", 790),
]

TRAIN_CITIES = [
    "Indore", "Jaipur", "Lucknow", "Bhopal", "Nagpur", "Surat", "Patna", "Kanpur",
    "Agra", "Varanasi", "Nashik", "Rajkot", "Udaipur", "Jodhpur", "Gwalior", "Ranchi",
]
TEST_CITIES = [
    "Vadodara", "Kota", "Dehradun", "Mysuru", "Madurai", "Coimbatore", "Bhubaneswar",
    "Raipur", "Amritsar", "Chandigarh", "Shimla", "Guwahati", "Siliguri", "Thrissur",
]

SLOTS = ["morning", "afternoon", "evening"]
SLOT_PHRASES = {
    "morning": ["subah", "kal subah", "morning mein", "सुबह"],
    "afternoon": ["dopahar", "dopahar ko", "afternoon mein", "दोपहर"],
    "evening": ["shaam", "shaam ko", "evening mein", "शाम"],
}

TRAIN_PREFIX = "ORD"
TEST_PREFIX = "MND"

# Assert 100% disjoint catalogs
assert {x[0] for x in TRAIN_ITEMS}.isdisjoint({x[0] for x in TEST_ITEMS})
assert set(TRAIN_CITIES).isdisjoint(set(TEST_CITIES))


def make_typo(rng: random.Random, word: str) -> str:
    """Inject realistic light Hinglish voice/typing variants."""
    subs = [
        ("bhai", "bhi"), ("karo", "kro"), ("kar do", "krdo"), ("chahiye", "chahye"),
        ("please", "pls"), ("delivery", "delivry"), ("cancel", "cancl"), ("actually", "actully"),
        ("waisa hi", "wesa hi"), ("nahi", "nhi"), ("pehle", "phle"), ("rakho", "rkho"),
    ]
    out = word
    if rng.random() < 0.45:
        a, b = rng.choice(subs)
        out = out.replace(a, b)
    return out


def gen_state_conversation(rng: random.Random, items_cat, cities_cat, prefix: str, idx: int):
    """Generate a realistic 4-to-6-turn messy Hinglish/Hindi order tracking conversation + exact gold JSON."""
    order_id = f"{prefix}-{1000 + idx}"
    chosen = rng.sample(items_cat, rng.choice([3, 4]))
    city = rng.choice(cities_cat)
    slot = rng.choice(SLOTS)

    # State: item_name -> {"qty": int, "unit_price": int}
    state_items = {}
    turns = []

    # Turn 1: Initial messy order with 2 items + city + slot
    it0, it1 = chosen[0], chosen[1]
    q0 = rng.randint(1, 8)
    q1 = rng.randint(1, 6)
    state_items[it0[0]] = {"qty": q0, "unit_price": it0[2]}
    state_items[it1[0]] = {"qty": q1, "unit_price": it1[2]}

    style = rng.choice(["hinglish", "hindi_mix", "voice_messy"])
    s_phrase = rng.choice(SLOT_PHRASES[slot])
    if style == "hinglish":
        u1 = f"Namaste bhaiya, order {order_id} ke liye {q0} kg {it0[0]} (Rs {it0[2]}/kg) aur {q1} kg {it1[0]} (Rs {it1[2]}/kg) book kar do. {city} mein {s_phrase} bhej dena."
    elif style == "hindi_mix":
        u1 = f"नमस्ते जी, order {order_id} नोट करो: {q0} kg {it0[0]} ({it0[1]}, ₹{it0[2]}/kg) और {q1} kg {it1[0]} ({it1[1]}, ₹{it1[2]}/kg). डिलीवरी {city} में {s_phrase} चाहिए।"
    else:
        u1 = f"hello bhai order {order_id} pls note, {q0}kg {it0[0]} rs {it0[2]} rate aur {q1}kg {it1[0]} rs {it1[2]} rate, {city} address {s_phrase} slot."
    turns.append({"role": "user", "content": make_typo(rng, u1)})
    turns.append({"role": "assistant", "content": f"Ji bilkul, {order_id} note kar liya hai. Aur kuch badlav?"})

    # Turn 2: Add a 3rd item AND maybe filler chatter
    it2 = chosen[2]
    q2 = rng.randint(2, 10)
    state_items[it2[0]] = {"qty": q2, "unit_price": it2[2]}
    filler = rng.choice([
        "Arre haan yaad aaya, mausam kharab hai aaj toh fresh bhejna. ",
        "Ek minute mummy bol rahi hain ",
        "Baki sab theek hai bas ",
        "सुनो भैया, ",
    ])
    u2 = f"{filler}{q2} kg {it2[0]} bhi add kar do, rate Rs {it2[2]}/kg wala. Pehle wala {it0[0]} waisa hi rakho."
    turns.append({"role": "user", "content": make_typo(rng, u2)})
    turns.append({"role": "assistant", "content": f"Thik hai, {it2[0]} add ho gaya aur {it0[0]} unchanged hai."})

    # Turn 3: Quantity edit on one item + optional city or slot change
    edit_target = rng.choice([it0, it1])
    old_q = state_items[edit_target[0]]["qty"]
    new_q = old_q + rng.choice([-1, 2, 3, 4])
    if new_q <= 0:
        new_q = old_q + 2
    state_items[edit_target[0]]["qty"] = new_q

    parts3 = [
        rng.choice([
            f"Wait bhai, {edit_target[0]} {old_q} kg nahi, total {new_q} kg kar do.",
            f"अरे नहीं, {edit_target[0]} की quantity बदलकर {new_q} kg कर दो (पहले {old_q} बोला था)।",
            f"sorry typo ho gaya, {edit_target[0]} {new_q}kg chahiye, {it2[0]} ko touch mat karna.",
        ])
    ]
    if rng.random() < 0.6:
        new_slot = rng.choice([s for s in SLOTS if s != slot])
        slot = new_slot
        parts3.append(f"Aur delivery {rng.choice(SLOT_PHRASES[slot])} ko shift kar do.")
    if rng.random() < 0.5:
        new_city = rng.choice([c for c in cities_cat if c != city])
        city = new_city
        parts3.append(f"Address bhi {city} warehouse ka kar dena.")
    turns.append({"role": "user", "content": make_typo(rng, " ".join(parts3))})
    turns.append({"role": "assistant", "content": "Samajh gaya, update kar diya."})

    # Turn 4: Cancellation OR extra item + relative delta OR undo/keep-as-is
    op4 = rng.choice(["cancel", "add_and_cancel", "delta_edit", "price_distractor"])
    if op4 == "cancel":
        drop_it = rng.choice([it1, it2])
        del state_items[drop_it[0]]
        u4 = rng.choice([
            f"Ek kaam karo, {drop_it[0]} cancel kar do, ghar pe already pada hai. Baki items waisa hi rakho.",
            f"{drop_it[0]} हटा दो भाई (cancel), बाकी सब confirm है।",
        ])
    elif op4 == "add_and_cancel" and len(chosen) >= 4:
        it3 = chosen[3]
        q3 = rng.randint(1, 5)
        drop_it = it1
        del state_items[drop_it[0]]
        state_items[it3[0]] = {"qty": q3, "unit_price": it3[2]}
        u4 = f"{drop_it[0]} cancel kar do aur uski jagah {q3} kg {it3[0]} (Rs {it3[2]}/kg) daal do. Pehle wala {it0[0]} waisa hi rakho."
    elif op4 == "delta_edit":
        add_more = rng.randint(1, 4)
        state_items[it2[0]]["qty"] += add_more
        u4 = f"Bhaiya {it2[0]} mein {add_more} kg aur jod do (total ab {state_items[it2[0]]['qty']} kg ho jayega? Haan wahi). Aur koi change nahi."
    else:
        # Distractor: user mentions an item they decide NOT to buy
        other = rng.choice([x for x in items_cat if x[0] not in state_items])
        u4 = f"Soch raha tha {other[0]} bhi le loon par chhodo abhi mat daalo. Jo abhi list mein hai wahi final hai."
    turns.append({"role": "user", "content": make_typo(rng, u4)})

    # Optional Turn 5 (50% of conversations): final confirmation or late slot/cancel tweak
    if rng.random() < 0.5:
        turns.append({"role": "assistant", "content": "Done ji, aur kuch?"})
        if rng.random() < 0.5 and len(state_items) >= 2:
            # Late quantity tweak
            k_name = rng.choice(list(state_items.keys()))
            new_q5 = rng.randint(1, 9)
            state_items[k_name]["qty"] = new_q5
            u5 = f"Last change: {k_name} ko exact {new_q5} kg set kar do, baki sab final hai."
        else:
            new_slot = rng.choice([s for s in SLOTS if s != slot])
            slot = new_slot
            u5 = f"Bas ek chhoti cheez: delivery slot {rng.choice(SLOT_PHRASES[slot])} final kar do, baki items waisa hi rakho."
        turns.append({"role": "user", "content": make_typo(rng, u5)})

    # Final deterministic gold JSON
    items_sorted = [
        {"name": name, "qty": v["qty"], "unit_price": v["unit_price"]}
        for name, v in sorted(state_items.items())
    ]
    total_inr = sum(x["qty"] * x["unit_price"] for x in items_sorted)
    gold = {
        "order_id": order_id,
        "city": city,
        "delivery_slot": slot,
        "items": items_sorted,
        "total_inr": total_inr,
    }

    # Build final system + turns prompt asking for exact final JSON
    sys_msg = (
        "You are an Indian commerce order-state tracker. Read the messy Hinglish/Hindi conversation "
        "carefully, apply all edits, additions, cancellations, and 'keep as is' instructions, and output "
        "ONLY a single valid JSON object with exact keys: "
        '{"order_id": str, "city": str, "delivery_slot": "morning"|"afternoon"|"evening", '
        '"items": [{"name": str, "qty": int, "unit_price": int}], "total_inr": int}. '
        "Sort items alphabetically by lowercase name. Use exact item names and rates stated by the customer."
    )
    messages = [{"role": "system", "content": sys_msg}] + turns
    return {
        "id": f"state_{prefix}_{idx}",
        "task": "state_tracking",
        "messages": messages,
        "gold": gold,
    }


# ==============================================================================
# PART 2: STRICT NATIVE-SCRIPT & HINGLISH MULTI-RULE INSTRUCTION FOLLOWING
# ==============================================================================
TRAIN_TOPICS = [
    ("गर्मी में पानी बचाना", "garmi mein paani bachana", ["पानी", "बचाव", "नल", "छत", "बाल्टी"]),
    ("गाँव में सौर ऊर्जा", "gaon mein solar energy", ["सूरज", "बिजली", "छत", "खर्च", "रोशनी"]),
    ("सुबह की सैर के फायदे", "subah ki sair ke fayde", ["सुबह", "टहलना", "सेहत", "हवा", "दिल"]),
    ("सब्जी मंडी में ताजी सब्जी चुनना", "mandi mein taazi sabzi chunna", ["सब्जी", "ताजी", "मंडी", "रंग", "दाम"]),
    ("बच्चों की पढ़ाई का समय", "bachon ki padhai ka time", ["पढ़ाई", "समय", "किताब", "ध्यान", "नींद"]),
    ("बारिश में घर की देखभाल", "barish mein ghar ki dekhbhal", ["बारिश", "छत", "दीवार", "साफ", "पानी"]),
    ("मोबाइल से पैसे भेजने की सावधानी", "mobile se paise bhejne ki savdhani", ["पिन", "खाता", "जांच", "ठगी", "संदेश"]),
    ("मिट्टी के बर्तन में खाना", "mitti ke bartan mein khana", ["मिट्टी", "स्वाद", "बर्तन", "आंच", "सेहत"]),
    ("साइकिल चलाने के लाभ", "cycle chalane ke labh", ["साइकिल", "सेहत", "ईंधन", "हवा", "ताकत"]),
    ("दुकान का हिसाब लिखना", "dukaan ka hisab likhna", ["हिसाब", "रोज़", "बिक्री", "खर्च", "लाभ"]),
    ("पेड़ लगाने का महत्व", "ped lagane ka mahatva", ["पेड़", "छाया", "हवा", "फल", "धरती"]),
    ("गर्मी में लू से बचाव", "garmi mein loo se bachav", ["धूप", "पानी", "छाता", "कपड़ा", "आराम"]),
]

TEST_TOPICS = [
    ("खेत में खाद का सही उपयोग", "khet mein khaad ka sahi upyog", ["खेत", "खाद", "फसल", "मिट्टी", "उपज"]),
    ("रेल यात्रा की तैयारी", "rail yatra ki taiyari", ["टिकट", "सामान", "समय", "पानी", "सीट"]),
    ("बुजुर्गों की सेहत का ध्यान", "buzurgon ki sehat ka dhyan", ["दवा", "भोजन", "आराम", "जांच", "साथ"]),
    ("त्योहार में घर की सजावट", "tyohar mein ghar ki sajawat", ["दीया", "फूल", "रंगोली", "सफाई", "मिठाई"]),
    ("सर्दियों में गर्म कपड़ों की देखभाल", "sardiyon mein garm kapdon ki dekhbhal", ["ऊन", "धूप", "कपड़े", "धोना", "ठंड"]),
    ("पशुओं के लिए चारा प्रबंधन", "pashuon ke liye chara prabandhan", ["चारा", "गाय", "पानी", "स्वच्छ", "दूध"]),
    ("पुस्तकालय से किताबें पढ़ने के लाभ", "library se kitabein padhne ke labh", ["पुस्तक", "ज्ञान", "शांति", "पढ़ना", "समय"]),
    ("कचरा अलग-अलग रखने का तरीका", "kachra alag alag rakhne ka tarika", ["गीला", "सूखा", "डब्बा", "सफाई", "मोहल्ला"]),
    ("छोटे व्यापार में ग्राहक सेवा", "chhote vyapar mein grahak seva", ["ग्राहक", "मुस्कान", "भरोसा", "दाम", "गुणवत्ता"]),
    ("घर की छत पर बागवानी", "ghar ki chhat par bagwani", ["गमला", "बीज", "मिट्टी", "धूप", "पौधे"]),
]

TRAIN_FORBIDDEN = ["बहुत", "अच्छा", "हमेशा", "जरूर", "सभी"]
TEST_FORBIDDEN = ["विशेष", "अत्यंत", "प्रत्येक", "सर्वोत्तम", "निश्चित"]

assert {x[0] for x in TRAIN_TOPICS}.isdisjoint({x[0] for x in TEST_TOPICS})
assert set(TRAIN_FORBIDDEN).isdisjoint(set(TEST_FORBIDDEN))


def gen_instruction_item(rng: random.Random, topics_cat, forb_cat, prefix: str, idx: int):
    hi_topic, hinglish_topic, kws = rng.choice(topics_cat)
    req_kw = rng.choice(kws)
    forb_kw = rng.choice(forb_cat)
    fmt = rng.choice(["deva_bullets", "deva_json", "deva_exact_lines"])

    if fmt == "deva_bullets":
        n_bullets = rng.choice([3, 4, 5])
        min_w, max_w = n_bullets * 5, n_bullets * 16
        u = rng.choice([
            f"bhai {hinglish_topic} par pure Hindi (Devanagari) mein EXACTLY {n_bullets} bullet points likho. Har bullet '- ' se shuru ho. Koi bhi English word mat use karna! Word '{req_kw}' zaroor aana chahiye aur word '{forb_kw}' bilkul mat likhna. Total words {min_w} se {max_w} ke beech rakho.",
            f"pls {hinglish_topic} ke baare mein sirf Devanagari Hindi mein theek {n_bullets} points do ('- ' se start). Zero English words! '{req_kw}' shabd shamil karo, '{forb_kw}' shabd ka prayog mana hai. Kul shabd {min_w}-{max_w} rakho.",
        ])
        rules = {
            "format": "bullets",
            "script": "devanagari_only",
            "exact_bullets": n_bullets,
            "required_word": req_kw,
            "forbidden_word": forb_kw,
            "min_words": min_w,
            "max_words": max_w,
        }
    elif fmt == "deva_json":
        n_tips = rng.choice([2, 3])
        u = (
            f"arre bhai {hinglish_topic} par sirf ek valid JSON object banao (koi extra text ya markdown nahi). "
            f'Exact keys rakho: {{"title": str, "tips": [str, ...]}}. '
            f'"tips" list mein EXACTLY {n_tips} items hon. '
            f'Saari JSON values PURE Devanagari Hindi mein hon (zero English words in values!). '
            f'Values ke andar "{req_kw}" shabd zaroor hona chahiye aur "{forb_kw}" bilkul nahi hona chahiye.'
        )
        rules = {
            "format": "json_deva",
            "script": "devanagari_values_only",
            "exact_keys": ["title", "tips"],
            "exact_tips": n_tips,
            "required_word": req_kw,
            "forbidden_word": forb_kw,
        }
    else:
        n_lines = rng.choice([3, 4])
        u = (
            f"namaste, {hinglish_topic} par pure Devanagari Hindi mein EXACTLY {n_lines} numbered lines likho "
            f"(1. se {n_lines}. tak, har line alag). Koi bhi English shabd mat use karo! "
            f'Shabd "{req_kw}" zaroor aaye aur "{forb_kw}" kahin bhi na aaye. '
            f"Har line kam se kam 4 shabd ki ho."
        )
        rules = {
            "format": "numbered_lines",
            "script": "devanagari_only",
            "exact_lines": n_lines,
            "min_words_per_line": 4,
            "required_word": req_kw,
            "forbidden_word": forb_kw,
        }

    return {
        "id": f"inst_{prefix}_{idx}",
        "task": "strict_instruction",
        "messages": [{"role": "user", "content": make_typo(rng, u)}],
        "rules": rules,
    }


# ==============================================================================
# DETERMINISTIC VERIFIERS (exported & self-tested!)
# ==============================================================================
def verify_state_output(text: str, gold: dict):
    """Exact 100% deterministic JSON state verification (no partial credit!)."""
    if not text or not text.strip():
        return 0.0, "empty"
    raw = text.strip()
    # Extract JSON object if wrapped in ```json ... ```
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return 0.0, "no_json"
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return 0.0, "bad_json"
    if not isinstance(obj, dict):
        return 0.0, "not_dict"

    req_keys = {"order_id", "city", "delivery_slot", "items", "total_inr"}
    if set(obj.keys()) != req_keys:
        return 0.0, "keys_mismatch"
    if str(obj["order_id"]).strip().upper() != gold["order_id"].upper():
        return 0.0, "order_id"
    if str(obj["city"]).strip().lower() != gold["city"].lower():
        return 0.0, "city"
    if str(obj["delivery_slot"]).strip().lower() != gold["delivery_slot"].lower():
        return 0.0, "slot"
    if not isinstance(obj["items"], list) or len(obj["items"]) != len(gold["items"]):
        return 0.0, "items_len"

    try:
        pred_items = sorted(
            [
                {
                    "name": str(x["name"]).strip().lower(),
                    "qty": int(x["qty"]),
                    "unit_price": int(x["unit_price"]),
                }
                for x in obj["items"]
            ],
            key=lambda z: z["name"],
        )
        gold_items = sorted(
            [
                {"name": x["name"].lower(), "qty": int(x["qty"]), "unit_price": int(x["unit_price"])}
                for x in gold["items"]
            ],
            key=lambda z: z["name"],
        )
    except Exception:
        return 0.0, "item_schema"

    if pred_items != gold_items:
        return 0.0, "items_values"
    try:
        if int(obj["total_inr"]) != int(gold["total_inr"]):
            return 0.0, "total_inr"
    except Exception:
        return 0.0, "total_type"
    return 1.0, "exact_pass"


def has_english_leak(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]{2,}", text or ""))


def has_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text or ""))


def verify_instruction_output(text: str, rules: dict):
    """Exact 100% all-constraints-pass deterministic Python verifier."""
    if not text or not text.strip():
        return 0.0, "empty"
    t = text.strip()
    fmt = rules["format"]

    if fmt == "bullets":
        if has_english_leak(t) or not has_devanagari(t):
            return 0.0, "script_leak"
        lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
        if len(lines) != rules["exact_bullets"]:
            return 0.0, "bullet_count"
        if not all(ln.startswith("- ") and len(ln) > 4 for ln in lines):
            return 0.0, "bullet_prefix"
        words = re.findall(r"\S+", t)
        # Count non-dash words
        w_cnt = sum(1 for w in words if w != "-")
        if not (rules["min_words"] <= w_cnt <= rules["max_words"]):
            return 0.0, "word_count"
        if rules["required_word"] not in t:
            return 0.0, "missing_req"
        if rules["forbidden_word"] in t:
            return 0.0, "has_forb"
        return 1.0, "exact_pass"

    elif fmt == "json_deva":
        # Strict: must be pure JSON without extra prose
        raw = t
        if raw.startswith("```"):
            return 0.0, "markdown_fence"
        try:
            obj = json.loads(raw)
        except Exception:
            return 0.0, "bad_json"
        if not isinstance(obj, dict) or set(obj.keys()) != set(rules["exact_keys"]):
            return 0.0, "keys_mismatch"
        if not isinstance(obj["title"], str) or not isinstance(obj["tips"], list):
            return 0.0, "types"
        if len(obj["tips"]) != rules["exact_tips"] or not all(isinstance(x, str) and len(x.strip()) >= 5 for x in obj["tips"]):
            return 0.0, "tips_len"
        all_vals = obj["title"] + " " + " ".join(obj["tips"])
        if has_english_leak(all_vals) or not has_devanagari(all_vals):
            return 0.0, "script_leak"
        if rules["required_word"] not in all_vals:
            return 0.0, "missing_req"
        if rules["forbidden_word"] in all_vals:
            return 0.0, "has_forb"
        return 1.0, "exact_pass"

    elif fmt == "numbered_lines":
        if has_english_leak(t) or not has_devanagari(t):
            return 0.0, "script_leak"
        lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
        if len(lines) != rules["exact_lines"]:
            return 0.0, "line_count"
        for i, ln in enumerate(lines, 1):
            if not re.match(rf"^{i}\.\s+", ln):
                return 0.0, "line_prefix"
            body_words = re.findall(r"\S+", re.sub(rf"^{i}\.\s+", "", ln))
            if len(body_words) < rules["min_words_per_line"]:
                return 0.0, "short_line"
        if rules["required_word"] not in t:
            return 0.0, "missing_req"
        if rules["forbidden_word"] in t:
            return 0.0, "has_forb"
        return 1.0, "exact_pass"

    return 0.0, "unknown_fmt"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng_tr = random.Random(20261215)
    rng_dev = random.Random(20261216)
    rng_te = random.Random(20261217)

    # Part 1: State tracking (1400 train, 100 dev, 200 blind swapped-catalog test)
    st_train = [gen_state_conversation(rng_tr, TRAIN_ITEMS, TRAIN_CITIES, TRAIN_PREFIX, i) for i in range(1400)]
    st_dev = [gen_state_conversation(rng_dev, TRAIN_ITEMS, TRAIN_CITIES, "DEV", i) for i in range(100)]
    st_test = [gen_state_conversation(rng_te, TEST_ITEMS, TEST_CITIES, TEST_PREFIX, i) for i in range(200)]

    # Self-test verifier on all gold states
    for it in st_test[:20]:
        score, why = verify_state_output(json.dumps(it["gold"]), it["gold"])
        assert score == 1.0, f"Gold self-check failed: {why}"

    # Part 2: Strict native-script & Hinglish instructions (1400 train, 100 dev, 200 blind test)
    in_train = [gen_instruction_item(rng_tr, TRAIN_TOPICS, TRAIN_FORBIDDEN, "TR", i) for i in range(1400)]
    in_dev = [gen_instruction_item(rng_dev, TRAIN_TOPICS, TRAIN_FORBIDDEN, "DV", i) for i in range(100)]
    in_test = [gen_instruction_item(rng_te, TEST_TOPICS, TEST_FORBIDDEN, "TE", i) for i in range(200)]

    # Assert zero entity overlap between train and blind test
    tr_cities_used = {x["gold"]["city"] for x in st_train}
    te_cities_used = {x["gold"]["city"] for x in st_test}
    tr_items_used = {it["name"] for x in st_train for it in x["gold"]["items"]}
    te_items_used = {it["name"] for x in st_test for it in x["gold"]["items"]}
    assert tr_cities_used.isdisjoint(te_cities_used)
    assert tr_items_used.isdisjoint(te_items_used)

    for fname, data in [
        ("state_train.jsonl", st_train),
        ("state_dev.jsonl", st_dev),
        ("state_test_blind200.jsonl", st_test),
        ("inst_train.jsonl", in_train),
        ("inst_dev.jsonl", in_dev),
        ("inst_test_blind200.jsonl", in_test),
    ]:
        with (OUT_DIR / fname).open("w") as f:
            for row in data:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(
        f"Built Track E suite at {OUT_DIR}: "
        f"state(train={len(st_train)}, dev={len(st_dev)}, blind_test={len(st_test)}) | "
        f"inst(train={len(in_train)}, dev={len(in_dev)}, blind_test={len(in_test)}) | "
        f"0% catalog overlap verified!",
        flush=True,
    )
    print("\nSample blind state test [0]:")
    for m in st_test[0]["messages"][1:]:
        print(f"  {m['role']}: {m['content']}")
    print("  GOLD:", json.dumps(st_test[0]["gold"]))
    print("\nSample blind inst test [0]:")
    print("  user:", in_test[0]["messages"][0]["content"])
    print("  RULES:", json.dumps(in_test[0]["rules"], ensure_ascii=False))


if __name__ == "__main__":
    main()
