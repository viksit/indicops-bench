#!/usr/bin/env python3
import json, os, re, sys, collections
D = os.path.dirname(os.path.abspath(__file__))
V0 = os.path.join(D, "..", "..", "legacy", "v0-e8-blind200")
BAN_REQ = {"पानी", "समय", "मिट्टी", "आराम", "जांच", "धूप", "दाम"}
BAN_FORB = {"सर्वोत्तम", "विशेष", "प्रत्येक", "अत्यंत", "निश्चित"}
DOMS = ["kirana", "mandi", "pharmacy", "travel", "municipal", "services"]
errs = []
def E(m): errs.append(m)
def load(p):
    rows = []
    for n, l in enumerate(open(p, encoding="utf-8"), 1):
        try: rows.append(json.loads(l))
        except Exception as e: E(f"{p}:{n} bad json {e}")
    return rows
st = load(os.path.join(D, "natural60_state.jsonl"))
ins = load(os.path.join(D, "natural60_inst.jsonl"))
v0 = []
for f in os.listdir(V0):
    if f.endswith(".jsonl"): v0 += load(os.path.join(V0, f))
v0_prompts = {m["content"] for r in v0 for m in r["messages"] if m["role"] == "user"}
v0_req = {r["rules"].get("required_word") for r in v0 if "rules" in r}
v0_forb = {r["rules"].get("forbidden_word") for r in v0 if "rules" in r}

if len(st) != 36: E(f"state count {len(st)}")
if len(ins) != 24: E(f"inst count {len(ins)}")
if collections.Counter(r["domain"] for r in st) != {d: 6 for d in DOMS}: E("state domain balance")
if collections.Counter(r["domain"] for r in ins) != {d: 4 for d in DOMS}: E("inst domain balance")
ids = [r["id"] for r in st + ins]
if len(set(ids)) != len(ids): E("dup ids")
if ids[:36] != [f"nat_state_{i:03d}" for i in range(1, 37)]: E("state id seq")
if ids[36:] != [f"nat_inst_{i:03d}" for i in range(1, 25)]: E("inst id seq")
prompts = [m["content"] for r in st + ins for m in r["messages"] if m["role"] == "user"]
if len(set(prompts)) != len(prompts): E("dup user turns")
if set(prompts) & v0_prompts: E("prompt overlap with v0")
SKEYS = {"id", "split", "domain", "phenomena", "provenance", "messages", "gold", "aliases"}
PFX = {"kirana": "KIR-", "mandi": "WHL-", "pharmacy": "PHR-", "travel": "TRV-", "municipal": "MUN-", "services": "SRV-"}
oids = []
for r in st:
    i = r["id"]
    if set(r) != SKEYS or r["split"] != "natural60": E(f"{i} keys/split")
    g = r["gold"]
    if set(g) != {"order_id", "city", "delivery_slot", "items", "total_inr"}: E(f"{i} gold keys")
    if sum(x["qty"] * x["unit_price"] for x in g["items"]) != g["total_inr"]: E(f"{i} arithmetic")
    if g["delivery_slot"] not in ("morning", "afternoon", "evening"): E(f"{i} slot")
    if not g["order_id"].startswith(PFX[r["domain"]]) or re.match(r"(ORD|MND)-", g["order_id"]): E(f"{i} order id")
    oids.append(g["order_id"])
    for x in g["items"]:
        if set(x) != {"name", "qty", "unit_price"} or not all(isinstance(x[k], int) for k in ("qty", "unit_price")): E(f"{i} item types")
        if x["name"] != x["name"].lower(): E(f"{i} name case")
    m = r["messages"]
    users = [x for x in m if x["role"] == "user"]
    if m[0]["role"] != "system" or not 3 <= len(users) <= 5: E(f"{i} turns {len(users)}")
    roles = [x["role"] for x in m[1:]]
    if roles != ["user", "assistant"] * (len(users) - 1) + ["user"]: E(f"{i} role alternation")
    if not re.search(r"json", users[-1]["content"], re.I): E(f"{i} final no json ask")
    text = " ".join(x["content"] for x in m[1:]).lower()
    al = {k.lower() for k in r["aliases"]}
    for x in g["items"]:
        names = {x["name"]} | {k for k, v in r["aliases"].items() if v == x["name"]}
        ut = " ".join(u["content"] for u in users).lower()
        if not any(n.lower() in ut for n in names): E(f"{i} item '{x['name']}' not in user text")
        # unit price stated by user text
        if str(x["unit_price"]) not in ut and x["unit_price"] != 0: E(f"{i} price {x['unit_price']} not stated")
    for k, v in r["aliases"].items():
        if v not in {x["name"] for x in g["items"]}: E(f"{i} alias target {v}")
    if g["order_id"].lower() not in text: E(f"{i} order id not in text")
    if g["city"].lower() not in text and not (r["id"] == "nat_state_031"): E(f"{i} city not in text")
if len(set(oids)) != 36: E("dup order ids")
IKEYS = {"id", "split", "domain", "phenomena", "provenance", "messages", "rules"}
dev = re.compile(r"^[\u0900-\u097F]+$")
fmts = collections.Counter(); facts_n = 0
for r in ins:
    i = r["id"]; ru = r["rules"]; p = r["messages"][0]["content"]
    if set(r) != IKEYS: E(f"{i} keys")
    fmts[ru["format"]] += 1
    rq, fb = ru["required_word"], ru["forbidden_word"]
    if not dev.match(rq) or not dev.match(fb): E(f"{i} non-deva words")
    if rq in BAN_REQ or fb in BAN_FORB: E(f"{i} banned word")
    if rq in v0_req or fb in v0_forb: E(f"{i} v0 word overlap {rq}/{fb}")
    if rq not in p or fb not in p: E(f"{i} prompt missing req/forb word")
    f = ru["format"]
    need = {"bullets": {"exact_bullets", "min_words", "max_words"}, "json_deva": {"exact_tips"},
            "numbered_lines": {"exact_lines", "min_words_per_line"}}[f]
    base = {"format", "script", "required_word", "forbidden_word", "required_facts"} | need
    if not need <= set(ru) or not set(ru) <= base: E(f"{i} rule keys {set(ru)}")
    if f == "bullets" and not all(s in p for s in ("3 bullet", "15 se 65")): E(f"{i} bullets prompt counts")
    if f == "json_deva" and not all(s in p for s in ("EXACTLY 2", "title", "tips")): E(f"{i} json prompt")
    if f == "numbered_lines" and not all(s in p for s in ("EXACTLY 3", "4 shabd")): E(f"{i} lines prompt")
    if "Devanagari" not in p: E(f"{i} script not stated")
    for fa in ru.get("required_facts", []):
        facts_n += 1
        if fa not in p: E(f"{i} fact {fa} not in prompt")
for f_ in ("bullets", "json_deva", "numbered_lines"):
    if fmts[f_] != 8: E(f"format {f_} {fmts[f_]}")
nf = sum(1 for r in ins if r["rules"].get("required_facts"))
if nf < 12: E(f"fact rows {nf}")
for r in ins:
    if not all(0 < len(r["rules"].get("required_facts", ["x"])) <= 3 for _ in [0]): E("facts len")
allp = " ".join(prompts)
if re.search(r"\b(ORD|MND)-", allp): E("v0 order prefixes used")
if errs:
    print("FAIL"); [print(" -", e) for e in errs]; sys.exit(1)
print(f"OK state={len(st)} inst={len(ins)} formats={dict(fmts)} fact_rows={nf}/24")
print("state domains:", dict(collections.Counter(r['domain'] for r in st)))
print("slots:", dict(collections.Counter(r['gold']['delivery_slot'] for r in st)))
print("avg user turns:", round(sum(sum(m['role']=='user' for m in r['messages']) for r in st)/36, 2))
print("total_inr range:", min(r['gold']['total_inr'] for r in st), max(r['gold']['total_inr'] for r in st))
print("v0 prompt overlap: 0; v0 req/forb word overlap: 0; arithmetic verified for all 36")
