"""
Sarthi — plain-language parser
==============================
Turns a sentence a person actually says ("I sell tea outside the college gate,
about 800 rupees a day") into the structured facts the rules engine needs.

Deliberately rule-based: no API key, no network, no latency, and it can never
hallucinate a number that was not in the sentence. The LLM layer in ``ai.py``
sits *on top* of this for tone and conversation — never for arithmetic.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from rules_engine import CR, L, RULES

# ══════════════════════════════════════════════════════════════════════════════
# KEYWORD TABLES  (checked in this order — first hit wins)
# ══════════════════════════════════════════════════════════════════════════════
# Being a street vendor is a *channel*, not a tax category — a tea cart is a
# restaurant-service supplier for GST and a street vendor for PM SVANidhi at the
# same time. So this is detected separately and never overwrites the tax type.
VENDOR_WORDS: List[str] = [
    "street vendor", "thela", "rehri", "rehdi", "hawker", "footpath", "handcart",
    "push cart", "pushcart", "cart near", "from a cart", "on a cart", "roadside stall",
    "street stall", "fruit cart", "vegetable cart", "outside the college",
    "outside college", "near the bus stand", "on the footpath", "vending",
]

TYPE_WORDS: Dict[str, List[str]] = {
    "restaurant": [
        "restaurant", "dhaba", "cafe", "café", "canteen", "tiffin", "mess",
        "food stall", "eatery", "catering", "chai shop", "tea stall", "sell tea",
        "bakery", "juice shop", "snack", "sweet shop", "cloud kitchen", "samosa",
        "chaat", "pakora", "vada", "idli", "dosa", "momo", "kachori", "biryani",
        "ice cream", "sells food", "sell food", "food cart",
    ],
    "professional": [
        "doctor", "dentist", "lawyer", "advocate", "chartered accountant", " ca ",
        "company secretary", "architect", "interior design", "interior decorator",
        "civil engineer", "consultant", "consultancy", "physiotherap", "psycholog",
        "accountant", "auditor", "technical consult", "film artist",
    ],
    "transport": [
        "auto rickshaw", "autorickshaw", "auto driver", "taxi", "cab driver", "truck",
        "goods carriage", "tempo", "transport business", "lorry", "delivery van",
    ],
    "manufacturer": [
        "manufactur", "we make", "i make", "we produce", "factory", "workshop",
        "unit in", "fabricat", "stitching unit", "weaving", "printing press",
        "assemble", "packaging unit", "food processing", "making unit",
    ],
    "service": [
        "salon", "parlour", "parlor", "beauty", "repair", "tailor", "boutique",
        "tuition", "tutor", "coaching", "photograph", "graphic design", "web design",
        "developer", "software", "it services", "saas", "app development",
        "digital marketing", "bpo", "call centre", "freelanc", "plumb", "electrician",
        "carpenter", "laundry", "dry clean", "gym", "fitness", "travel agent",
        "courier", "cleaning", "mechanic", "service",
    ],
    "goods": [
        "kirana", "grocery", "shop", "store", "sell", "selling", "trading", "trader",
        "retail", "wholesale", "stationery", "hardware", "medical store", "pharmacy",
        "cloth shop", "mobile shop", "electronics", "supply goods", "distributor",
        "garment",
    ],
}

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "couple": 2, "a few": 3, "none": 0, "no": 0,
}

# city → state, so "Jaipur" resolves without the person naming the state
CITY_STATE = {
    "jaipur": "Rajasthan", "jodhpur": "Rajasthan", "udaipur": "Rajasthan", "kota": "Rajasthan",
    "mumbai": "Maharashtra", "pune": "Maharashtra", "nagpur": "Maharashtra",
    "nashik": "Maharashtra", "thane": "Maharashtra", "aurangabad": "Maharashtra",
    "delhi": "Delhi", "new delhi": "Delhi",
    "bengaluru": "Karnataka", "bangalore": "Karnataka", "mysuru": "Karnataka",
    "mysore": "Karnataka", "hubli": "Karnataka", "mangalore": "Karnataka",
    "chennai": "Tamil Nadu", "coimbatore": "Tamil Nadu", "madurai": "Tamil Nadu",
    "tiruppur": "Tamil Nadu", "salem": "Tamil Nadu", "trichy": "Tamil Nadu",
    "hyderabad": "Telangana", "warangal": "Telangana",
    "kolkata": "West Bengal", "howrah": "West Bengal", "siliguri": "West Bengal",
    "ahmedabad": "Gujarat", "surat": "Gujarat", "rajkot": "Gujarat",
    "vadodara": "Gujarat", "baroda": "Gujarat",
    "lucknow": "Uttar Pradesh", "kanpur": "Uttar Pradesh", "varanasi": "Uttar Pradesh",
    "noida": "Uttar Pradesh", "agra": "Uttar Pradesh", "meerut": "Uttar Pradesh",
    "prayagraj": "Uttar Pradesh", "allahabad": "Uttar Pradesh",
    "patna": "Bihar", "gaya": "Bihar", "muzaffarpur": "Bihar",
    "indore": "Madhya Pradesh", "bhopal": "Madhya Pradesh", "gwalior": "Madhya Pradesh",
    "jabalpur": "Madhya Pradesh",
    "chandigarh": "Punjab", "ludhiana": "Punjab", "amritsar": "Punjab", "jalandhar": "Punjab",
    "gurugram": "Haryana", "gurgaon": "Haryana", "faridabad": "Haryana",
    "kochi": "Kerala", "cochin": "Kerala", "thiruvananthapuram": "Kerala",
    "kozhikode": "Kerala", "thrissur": "Kerala",
    "bhubaneswar": "Odisha", "cuttack": "Odisha",
    "guwahati": "Assam", "raipur": "Chhattisgarh", "ranchi": "Jharkhand",
    "jamshedpur": "Jharkhand", "dehradun": "Uttarakhand", "shimla": "Himachal Pradesh",
    "panaji": "Goa", "visakhapatnam": "Andhra Pradesh", "vizag": "Andhra Pradesh",
    "vijayawada": "Andhra Pradesh", "srinagar": "Delhi",
}

# default purchases-as-share-of-sales, used only to size input tax credit
PURCHASE_SHARE = {
    "goods": 0.75, "manufacturer": 0.55, "restaurant": 0.40, "service": 0.20,
    "professional": 0.10, "transport": 0.35, "vendor": 0.70,
}

MONEY_RE = re.compile(
    r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*"
    r"(crore|cr\b|lakh|lakhs|lac|lacs|thousand|k\b|l\b)?",
    re.IGNORECASE,
)
EMPLOYEE_RE = re.compile(
    r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|couple|a few)\s*"
    r"(?:full[- ]time\s*|part[- ]time\s*)?"
    r"(workers?|staff|employees?|helpers?|karigars?|labour|labourers?|assistants?|boys?)"
)


# ══════════════════════════════════════════════════════════════════════════════
def parse(raw: str) -> Dict[str, Any]:
    """Plain text in → facts dict out. Never raises."""
    t = " " + re.sub(r",(?=\d{3})", "", (raw or "").lower()) + " "
    guessed: Dict[str, bool] = {}
    f: Dict[str, Any] = {"raw": raw, "guessed": guessed}

    # ── street-vendor status (a channel, checked independently of tax type) ───
    f["is_street_vendor"] = any(w in t for w in VENDOR_WORDS)

    # ── business type (the tax classification) ────────────────────────────────
    found = None
    for kind, words in TYPE_WORDS.items():
        if any(w in t for w in words):
            found = kind
            break
    # only fall back to the "vendor" tax type when nothing more specific matched
    f["type"] = found or ("vendor" if f["is_street_vendor"] else "goods")
    if found or f["is_street_vendor"]:
        guessed["type"] = True

    # ── money: scan every mention, annualise, then pick the best candidate ────
    money: List[Dict[str, Any]] = []
    for m in MONEY_RE.finditer(t):
        try:
            v = float(m.group(1))
        except (TypeError, ValueError):
            continue
        if v == 0:
            continue

        unit = (m.group(2) or "").strip().lower()
        if unit in ("crore", "cr"):
            v *= CR
        elif unit in ("lakh", "lakhs", "lac", "lacs", "l"):
            v *= L
        elif unit in ("thousand", "k"):
            v *= 1_000
        elif v < 500:
            continue          # "3 workers", "5 years" — not money

        # context is directional, and must never read across a sentence break, or
        # "₹2,500 a day. I borrowed ₹40,000" makes the loan look like a daily figure
        pre = re.split(r"[.;!?]", t[max(0, m.start() - 60):m.start()])[-1]
        post = re.split(r"[.;!?]", t[m.end():m.end() + 22])[0]

        period_ctx = post + " | " + pre[-34:]
        if re.search(r"per day|a day|daily|each day|/day|per din|roj", period_ctx):
            mult, period = 300, "day"          # ~300 working days
        elif re.search(r"per week|a week|weekly|/week", period_ctx):
            mult, period = 52, "week"
        elif re.search(r"per month|a month|monthly|/month|every month|per mahina|mahine",
                       period_ctx):
            mult, period = 12, "month"
        else:
            mult, period = 1, "year"

        near = pre[-26:]
        money.append({
            "annual": v * mult,
            "base": v,
            "period": period,
            "is_profit": bool(re.search(r"profit|bachat|bachta|savings|net earning|take home", near)),
            "is_loan": bool(re.search(r"borrow|loan|karza|karz|lender|debt|udhaar|udhar|credit of|advance of", near)),
            "is_turnover": bool(
                re.search(r"sell|sale|sales|turnover|revenue|earn|collection|business of|"
                          r"billing|receipts|income|make around|make about|do about", near)
                or re.search(r"worth of|of goods|of sales|of business", post)
            ),
        })

    loans = [x for x in money if x["is_loan"]]
    cands = [x for x in money if not x["is_loan"] and not x["is_profit"]]

    pick = next((x for x in cands if x["is_turnover"] and x["period"] != "year"), None) \
        or next((x for x in cands if x["is_turnover"]), None) \
        or (max(cands, key=lambda x: x["annual"]) if cands else None)

    if pick:
        f["turnover"] = int(round(pick["annual"]))
        guessed["turnover"] = True
    else:
        f["turnover"] = 12 * L                 # a neutral placeholder

    if loans:
        f["loan_need"] = int(round(loans[0]["base"]))
        guessed["loan_need"] = True
    else:
        f["loan_need"] = 0

    # ── employees ─────────────────────────────────────────────────────────────
    f["employees"] = 0
    em = EMPLOYEE_RE.search(t)
    if em:
        token = em.group(1)
        f["employees"] = NUMBER_WORDS.get(token, int(token) if token.isdigit() else 0)
        guessed["employees"] = True
    elif re.search(r"\b(alone|by myself|on my own|just me|only me|no workers|no staff|"
                   r"no employees|solo)\b", t):
        f["employees"] = 0
        guessed["employees"] = True
    elif re.search(r"\bwe\b|\bour\b|partner|together|helps me|help me", t):
        f["employees"] = 1

    # ── state ─────────────────────────────────────────────────────────────────
    f["state"] = ""
    for s in RULES["states"]:
        if s.lower() in t:
            f["state"] = s
            guessed["state"] = True
            break
    if not f["state"]:
        for city, st in CITY_STATE.items():
            if re.search(r"\b" + re.escape(city) + r"\b", t):
                f["state"] = st
                guessed["state"] = True
                break
    if not f["state"]:
        f["state"] = "Maharashtra"

    # ── cash vs digital ───────────────────────────────────────────────────────
    f["digital_share"] = 0.4
    checks = [
        (r"cash only|only cash|all cash|purely cash|sab cash|no upi|don'?t take upi", 0.02),
        (r"mostly cash|mainly cash|largely cash|most.{0,12}cash", 0.20),
        (r"half.{0,14}upi|half.{0,14}cash|50.{0,6}(upi|cash)", 0.50),
        (r"all.{0,20}(upi|online|bank transfer|digital)|only upi|no cash|bank transfer|"
         r"neft|rtgs|cheque|payment gateway|paid online", 0.95),
        (r"upi|gpay|google pay|phonepe|paytm|qr code|card machine|digital", 0.60),
    ]
    for pattern, val in checks:
        if re.search(pattern, t):
            f["digital_share"] = val
            guessed["digital_share"] = True
            break

    # ── interstate / online marketplaces ──────────────────────────────────────
    f["interstate"] = bool(re.search(
        r"other state|other states|outside.{0,12}state|inter.?state|across india|"
        r"all over india|different states|export|amazon|flipkart|meesho|e-?commerce|"
        r"online marketplace|sell online", t))
    if f["interstate"]:
        guessed["interstate"] = True

    # ── existing registrations ────────────────────────────────────────────────
    f["has_gst"] = bool(re.search(r"(have|got|holding|with|already).{0,18}gst|"
                                  r"gst.{0,12}(number|registered|registration)\b", t)) and \
        not re.search(r"(no|without|don'?t have|not have|nahi).{0,18}gst", t)
    f["has_udyam"] = bool(re.search(r"udyam|msme (certificate|registered|registration)", t)) and \
        not re.search(r"no udyam|without udyam", t)

    # ── category and location ─────────────────────────────────────────────────
    f["is_woman"] = bool(re.search(r"\b(woman|women|female|widow|she|her|housewife|"
                                   r"mahila|my wife runs)\b", t))
    f["is_sc_st"] = bool(re.search(r"\b(sc|st|scheduled caste|scheduled tribe|dalit|adivasi)\b", t))
    f["category"] = "special" if (f["is_woman"] or f["is_sc_st"] or re.search(
        r"\b(obc|minority|divyang|disabled|ex-?serviceman|transgender)\b", t)) else "general"
    if f["category"] == "special":
        guessed["category"] = True

    f["area"] = "rural" if re.search(
        r"\b(village|rural|gaon|panchayat|taluka|block level)\b", t) else "urban"
    if f["area"] == "rural":
        guessed["area"] = True

    # ── brand-new business? (PMEGP is new units only) ─────────────────────────
    f["is_new"] = bool(re.search(
        r"just start|newly start|new business|planning to start|want to start|"
        r"thinking of starting|about to start|started this year|starting a|plan to open", t))

    # ── artisan trade? (PM Vishwakarma is trade-specific) ─────────────────────
    f["is_artisan"] = bool(re.search(
        r"carpenter|blacksmith|goldsmith|potter|cobbler|barber|washerman|tailor|"
        r"weaver|mason|sculptor|basket|garland|toy maker|boat maker|locksmith|"
        r"armourer|hammer|fishing net|doll maker|artisan|handicraft|craftsman", t))

    f["purchase_share"] = PURCHASE_SHARE.get(f["type"], 0.5)
    return f


# ══════════════════════════════════════════════════════════════════════════════
EXAMPLES = [
    ("🍵 Tea stall",
     "I sell tea outside the college gate in Lucknow. I make around ₹800 a day, "
     "mostly cash. My brother helps me."),
    ("🏪 Kirana shop",
     "I run a small kirana shop in Jaipur. I sell about ₹8,000 worth of goods a day, "
     "mostly cash. My wife helps me, no other workers. I don't have GST."),
    ("💻 Freelancer",
     "I'm a freelance graphic designer in Pune. I earn around ₹45,000 per month from "
     "Indian clients, all payments by UPI and bank transfer."),
    ("🛺 Street vendor",
     "I sell samosas from a cart near the bus stand in Lucknow. Roughly ₹2,500 a day. "
     "I borrowed ₹40,000 from a local lender at very high interest."),
    ("🏭 Small factory",
     "We make cotton bags in a small unit in Tiruppur with 6 workers. Annual sales about "
     "₹1.2 crore and we sell to shops in other states too."),
    ("💇 Salon",
     "I run a beauty salon in Indore with 3 staff. Monthly collection around ₹2.5 lakh, "
     "half UPI half cash."),
    ("🥘 Tiffin service",
     "Tiffin service in Bengaluru, about ₹18 lakh a year, 2 helpers, planning to start "
     "a second kitchen."),
    ("🪵 Village artisan",
     "I am a woman carpenter from an OBC family in a village in Bihar and I want to start "
     "a small furniture unit. I think I can do ₹6 lakh of sales in the first year."),
]
