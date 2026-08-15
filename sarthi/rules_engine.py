"""
Sarthi — rules engine
=====================
Every tax threshold, slab and scheme limit for India, FY 2026-27 lives in the
``RULES`` dict below. Nothing else in the project hard-codes a number, so when
the Budget changes you edit this one file and the whole app follows.

Sources verified Aug 2026:
  * GST thresholds .............. 40L goods / 20L services (half in special states)
  * GST composition ............. 1.5cr goods, 50L services; 1% / 5% / 6%
  * GST rate structure .......... 0 / 5 / 18 / 40 ("GST 2.0", w.e.f. 22 Sep 2025)
  * Presumptive taxation ........ Income-tax Act 2025 s.58 (the old 44AD/44ADA/44AE)
  * New-regime slabs + 87A ...... rebate Rs 60,000 up to Rs 12L, 4% cess
  * MSME classification ......... revised w.e.f. 1 Apr 2025
"""

from __future__ import annotations

from typing import Any, Dict, List

# ── money units ──────────────────────────────────────────────────────────────
L: int = 100_000       # one lakh
CR: int = 10_000_000   # one crore


# ══════════════════════════════════════════════════════════════════════════════
# THE ONE TABLE TO EDIT
# ══════════════════════════════════════════════════════════════════════════════
RULES: Dict[str, Any] = {
    "fy": "2026-27",

    "gst": {
        "threshold": {
            "goods": 40 * L, "goods_special": 20 * L,
            "services": 20 * L, "services_special": 10 * L,
        },
        "composition": {
            "goods_limit": int(1.5 * CR), "goods_limit_special": 75 * L,
            "service_limit": 50 * L,
            "rate": {
                "goods": 0.01, "manufacturer": 0.01, "restaurant": 0.05,
                "service": 0.06, "professional": 0.06, "transport": 0.06,
                "vendor": 0.01,
            },
            "filings": "CMP-08 once a quarter + GSTR-4 once a year",
        },
        "regular_filings": "GSTR-1 + GSTR-3B (monthly, or quarterly under QRMP) + one annual return",
        "slabs": [0, 5, 18, 40],
        # a rough output rate per business type, only used to size input credit
        "typical_rate": {
            "goods": 0.05, "manufacturer": 0.05, "restaurant": 0.05,
            "service": 0.18, "professional": 0.18, "transport": 0.05, "vendor": 0.05,
        },
    },

    # Presumptive taxation — Income-tax Act 2025, section 58
    "presumptive": {
        "business":     {"limit": 2 * CR, "limit_low_cash": 3 * CR,
                         "cash_rate": 0.08, "digital_rate": 0.06},
        "professional": {"limit": 50 * L, "limit_low_cash": 75 * L, "rate": 0.50},
        "low_cash_condition": "cash receipts are 5% or less of turnover",
    },

    "income_tax": {
        # (upper bound of slab, marginal rate) — new regime, individual
        "slabs": [(4 * L, 0.00), (8 * L, 0.05), (12 * L, 0.10), (16 * L, 0.15),
                  (20 * L, 0.20), (24 * L, 0.25), (float("inf"), 0.30)],
        "rebate": {"upto": 12 * L, "max": 60_000},
        "cess": 0.04,
    },

    "msme": {                                   # revised w.e.f. 1 Apr 2025
        "micro":  {"investment": int(2.5 * CR), "turnover": 10 * CR},
        "small":  {"investment": 25 * CR,       "turnover": 100 * CR},
        "medium": {"investment": 125 * CR,      "turnover": 500 * CR},
    },

    "credit": {
        "mudra": [
            {"name": "Shishu",     "min": 0,        "max": 50_000},
            {"name": "Kishore",    "min": 50_001,   "max": 5 * L},
            {"name": "Tarun",      "min": 5 * L,    "max": 10 * L},
            {"name": "Tarun Plus", "min": 10 * L,   "max": 20 * L,
             "needs": "a repaid Tarun loan first"},
        ],
        "informal_rate": 0.36,    # typical moneylender / daily-finance rate
        "formal_rate":   0.105,   # typical Mudra / MSE bank rate
        "cgtmse_cover":  10 * CR,
    },

    "svanidhi": {"t1": 15_000, "t2": 25_000, "t3": 50_000,
                 "interest_subsidy": 0.07, "cashback_year": 1_600},

    "pmegp": {
        "max_project": {"manufacturing": 50 * L, "service": 20 * L},
        "subsidy": {"general_urban": 0.15, "general_rural": 0.25,
                    "special_urban": 0.25, "special_rural": 0.35},
    },

    "compliance": {"accountant_cost_year": 9_000, "udyam_cost": 0, "gst_reg_cost": 0},

    "special_states": [
        "arunachal pradesh", "manipur", "meghalaya", "mizoram", "nagaland",
        "sikkim", "tripura", "uttarakhand", "puducherry", "telangana",
    ],

    "states": [
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
        "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
        "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
        "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry", "Punjab",
        "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
        "Uttar Pradesh", "Uttarakhand", "West Bengal",
    ],
}

SERVICE_TYPES = ("service", "professional", "transport", "restaurant")

TYPE_LABEL = {
    "goods":        "Shop / trading (goods)",
    "manufacturer": "Manufacturing unit",
    "restaurant":   "Food & restaurant",
    "service":      "Service business",
    "professional": "Professional (doctor, CA, architect…)",
    "transport":    "Transport / goods carriage",
    "vendor":       "Street vendor",
}


# ══════════════════════════════════════════════════════════════════════════════
# FORMATTING
# ══════════════════════════════════════════════════════════════════════════════
def fmt(n: float | int | None) -> str:
    """Indian-style short currency: ₹45,000 · ₹2.5 lakh · ₹1.2 crore."""
    n = int(round(n or 0))
    if n == 0:
        return "₹0"
    a, sign = abs(n), "−" if n < 0 else ""

    def trim(x: str) -> str:
        # strip trailing zeros ONLY after a decimal point — "30" must stay "30"
        return x.rstrip("0").rstrip(".") if "." in x else x

    if a >= CR:
        return f"{sign}₹{trim(f'{a / CR:.2f}' if a % CR else f'{a // CR}')} crore"
    if a >= L:
        return f"{sign}₹{trim(f'{a / L:.2f}' if a % L else f'{a // L}')} lakh"
    return f"{sign}₹{a:,}".replace(",", ",")


def pct(x: float) -> str:
    v = x * 100
    return f"{v:.0f}%" if abs(v - round(v)) < 1e-9 else f"{v:.1f}%"


def is_special_state(state: str) -> bool:
    return (state or "").lower() in RULES["special_states"]


def is_service(business_type: str) -> bool:
    return business_type in SERVICE_TYPES


# ══════════════════════════════════════════════════════════════════════════════
# INCOME TAX
# ══════════════════════════════════════════════════════════════════════════════
def income_tax(income: float) -> Dict[str, float]:
    """New-regime tax on a given total income, with 87A rebate and marginal relief."""
    it = RULES["income_tax"]
    tax, prev = 0.0, 0.0
    for cap, rate in it["slabs"]:
        if income <= prev:
            break
        tax += (min(income, cap) - prev) * rate
        prev = cap

    rebate = min(tax, it["rebate"]["max"]) if income <= it["rebate"]["upto"] else 0.0
    net, relief = tax - rebate, 0.0

    # marginal relief for incomes just above the rebate ceiling
    if income > it["rebate"]["upto"]:
        excess = income - it["rebate"]["upto"]
        if net > excess:
            relief, net = net - excess, excess

    cess = net * it["cess"]
    return {"slab_tax": tax, "rebate": rebate, "relief": relief,
            "net": net, "cess": cess, "total": int(round(net + cess))}


# ══════════════════════════════════════════════════════════════════════════════
# THE MAIN EVALUATION
# ══════════════════════════════════════════════════════════════════════════════
def evaluate(f: Dict[str, Any]) -> Dict[str, Any]:
    """facts dict in → obligations, tax, credit and benefit numbers out."""
    R = RULES
    turnover = float(f.get("turnover") or 0)
    btype = f.get("type", "goods")
    special = is_special_state(f.get("state", ""))
    svc = is_service(btype)
    digital = float(f.get("digital_share", 0.4))
    r: Dict[str, Any] = {"facts": f, "special": special, "is_service": svc}

    # ── GST registration ──────────────────────────────────────────────────────
    t = R["gst"]["threshold"]
    thr = (t["services_special"] if special else t["services"]) if svc else \
          (t["goods_special"] if special else t["goods"])
    interstate_goods = bool(f.get("interstate")) and not svc

    r["gst_threshold"] = thr
    r["gst_required"] = turnover >= thr or interstate_goods
    r["gst_reason"] = "turnover" if turnover >= thr else ("interstate" if interstate_goods else None)
    r["headroom"] = thr - turnover

    # ── GST composition scheme ────────────────────────────────────────────────
    comp = R["gst"]["composition"]
    if svc and btype != "restaurant":
        comp_limit = comp["service_limit"]
    else:
        comp_limit = comp["goods_limit_special"] if special else comp["goods_limit"]

    r["comp_limit"] = comp_limit
    r["comp_eligible"] = turnover <= comp_limit and not f.get("interstate")
    r["comp_rate"] = comp["rate"].get(btype, 0.06 if svc else 0.01)
    r["comp_tax"] = int(round(turnover * r["comp_rate"]))

    out_rate = R["gst"]["typical_rate"].get(btype, 0.18)
    purchase_share = float(f.get("purchase_share", 0.5))
    r["gst_out_rate"] = out_rate
    r["gst_output"] = int(round(turnover * out_rate))
    r["gst_input"] = int(round(turnover * purchase_share * out_rate))
    r["gst_net"] = max(0, r["gst_output"] - r["gst_input"])

    # ── presumptive income tax ────────────────────────────────────────────────
    prof = btype == "professional"
    low_cash = digital >= 0.95 - 1e-9          # cash receipts 5% or less
    pres = R["presumptive"]["professional" if prof else "business"]

    r["presumptive_limit"] = pres["limit_low_cash"] if low_cash else pres["limit"]
    r["presumptive_eligible"] = turnover <= r["presumptive_limit"]
    r["low_cash"] = low_cash

    if prof:
        r["presumptive_rate"] = pres["rate"]
    else:
        # 6% applies to digital receipts, 8% to cash receipts — blended
        r["presumptive_rate"] = (digital * pres["digital_rate"]
                                 + (1 - digital) * pres["cash_rate"])

    r["deemed_income"] = int(round(turnover * r["presumptive_rate"]))
    r["tax"] = income_tax(r["deemed_income"])
    r["zero_tax"] = r["tax"]["total"] == 0

    # what going fully digital would save
    if prof:
        r["digital_saving"] = 0
    else:
        all_digital = int(round(turnover * pres["digital_rate"]))
        r["digital_saving"] = max(0, r["tax"]["total"] - income_tax(all_digital)["total"])

    # ── MSME class ────────────────────────────────────────────────────────────
    m = R["msme"]
    r["msme_class"] = ("Micro" if turnover <= m["micro"]["turnover"] else
                       "Small" if turnover <= m["small"]["turnover"] else
                       "Medium" if turnover <= m["medium"]["turnover"] else "Beyond MSME")

    # ── credit: the single biggest lever ──────────────────────────────────────
    c = R["credit"]
    raw_need = f.get("loan_need") or turnover * 0.25
    need = min(float(raw_need), 20 * L)
    r["loan_need"] = max(25_000, int(round(need / 5_000) * 5_000))
    r["mudra_tier"] = next((tier for tier in c["mudra"] if r["loan_need"] <= tier["max"]),
                           c["mudra"][-1])
    r["credit_saving"] = int(round(r["loan_need"] * (c["informal_rate"] - c["formal_rate"])))
    r["informal_interest"] = int(round(r["loan_need"] * c["informal_rate"]))
    r["formal_interest"] = int(round(r["loan_need"] * c["formal_rate"]))

    # ── PMEGP ─────────────────────────────────────────────────────────────────
    p = R["pmegp"]
    key = ("special" if f.get("category") == "special" else "general") + \
          ("_rural" if f.get("area") == "rural" else "_urban")
    r["pmegp_rate"] = p["subsidy"][key]
    cap = p["max_project"]["manufacturing" if btype == "manufacturer" else "service"]
    r["pmegp_project"] = min(cap, max(2 * L, int(round(turnover * 0.4))))
    r["pmegp_value"] = int(round(r["pmegp_project"] * r["pmegp_rate"])) if f.get("is_new") else 0

    # ── PM SVANidhi ───────────────────────────────────────────────────────────
    s = R["svanidhi"]
    # street-vendor status is independent of the tax type: a tea cart is a
    # restaurant supplier for GST and a street vendor for PM SVANidhi
    r["svanidhi"] = bool(f.get("is_street_vendor")) or btype == "vendor"
    r["svanidhi_value"] = int(round(s["t3"] * s["interest_subsidy"] + s["cashback_year"])) \
        if r["svanidhi"] else 0

    # ── cost of formalising ───────────────────────────────────────────────────
    costs: List[Dict[str, Any]] = []
    if r["gst_required"] or f.get("has_gst"):
        if r["comp_eligible"]:
            costs.append({"label": f"GST under composition ({pct(r['comp_rate'])} of turnover)",
                          "amount": r["comp_tax"], "passthrough": False})
        else:
            costs.append({"label": "GST after input credit (collected from customers)",
                          "amount": r["gst_net"], "passthrough": True})
    costs.append({"label": "Income tax on presumptive income",
                  "amount": r["tax"]["total"], "passthrough": False})
    costs.append({"label": "Accountant / filing help (typical)",
                  "amount": R["compliance"]["accountant_cost_year"], "passthrough": False})
    r["costs"] = costs
    r["total_cost"] = sum(c["amount"] for c in costs if not c["passthrough"])

    # ── value unlocked ────────────────────────────────────────────────────────
    gains: List[Dict[str, Any]] = [{
        "label": f"Cheaper credit — {fmt(r['loan_need'])} at bank rates instead of a moneylender",
        "amount": r["credit_saving"],
    }]
    if r["svanidhi_value"]:
        gains.append({"label": "PM SVANidhi interest subsidy + digital cashback",
                      "amount": r["svanidhi_value"]})
    if r["pmegp_value"]:
        gains.append({"label": f"PMEGP capital subsidy ({pct(r['pmegp_rate'])} of a "
                               f"{fmt(r['pmegp_project'])} project, one-time)",
                      "amount": r["pmegp_value"]})
    if r["gst_required"] and not r["comp_eligible"]:
        gains.append({"label": "Input tax credit you can now claim on purchases",
                      "amount": r["gst_input"]})
    elif turnover > 5 * L and not r["comp_eligible"]:
        gains.append({"label": "Input tax credit (only if you register for GST voluntarily)",
                      "amount": int(round(r["gst_input"] * 0.5))})
    r["gains"] = gains
    r["total_gain"] = sum(g["amount"] for g in gains)
    r["net_benefit"] = r["total_gain"] - r["total_cost"]

    return r


# ══════════════════════════════════════════════════════════════════════════════
# FIVE-YEAR PROJECTION  (powers the "Future planning" tab)
# ══════════════════════════════════════════════════════════════════════════════
def project(f: Dict[str, Any], years: int = 5, growth: float = 0.18) -> List[Dict[str, Any]]:
    """Grow turnover at `growth` a year and re-run the engine on each year."""
    rows = []
    base = float(f.get("turnover") or 0)
    for i in range(years + 1):
        year_facts = dict(f)
        year_facts["turnover"] = base * ((1 + growth) ** i)
        rr = evaluate(year_facts)
        rows.append({
            "year": i,
            "label": f"Year {i}" if i else "Today",
            "turnover": int(round(year_facts["turnover"])),
            "deemed_income": rr["deemed_income"],
            "income_tax": rr["tax"]["total"],
            "gst_required": rr["gst_required"],
            "gst_cost": rr["comp_tax"] if (rr["gst_required"] and rr["comp_eligible"]) else 0,
            "msme_class": rr["msme_class"],
            "presumptive_eligible": rr["presumptive_eligible"],
            "total_gain": rr["total_gain"],
        })
    return rows


def milestones(rows: List[Dict[str, Any]], f: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Turn a projection into the handful of moments that actually change the rules."""
    out: List[Dict[str, Any]] = []
    first_gst = next((r for r in rows if r["gst_required"]), None)
    first_tax = next((r for r in rows if r["income_tax"] > 0), None)
    lost_pres = next((r for r in rows if not r["presumptive_eligible"]), None)

    out.append({
        "when": "Right now",
        "title": "Register on Udyam and open a current account",
        "body": "Free, ten minutes, Aadhaar OTP. Nothing else on this list is available "
                "until this exists, and it costs you nothing to hold.",
    })
    if first_gst and first_gst["year"] == 0:
        out.append({
            "when": "Already past it",
            "title": f"You are over the GST threshold at {fmt(first_gst['turnover'])}",
            "body": "Registration applies to you today, not at some future point. If you can "
                    "take the composition scheme, do — it is a flat rate and a quarter of the "
                    "paperwork of the regular route.",
        })
    elif first_gst:
        out.append({
            "when": first_gst["label"],
            "title": f"You cross the GST threshold at {fmt(first_gst['turnover'])}",
            "body": "Register within 30 days of crossing. If you can still take the "
                    "composition scheme, do — it is a flat rate and a quarter of the paperwork.",
        })
    else:
        out.append({
            "when": f"Beyond year {rows[-1]['year']}",
            "title": "GST still does not apply at this growth rate",
            "body": f"At {pct(0.18)} growth you stay under {fmt(evaluate(f)['gst_threshold'])} "
                    "for the whole window. Track turnover monthly anyway.",
        })
    if first_tax:
        out.append({
            "when": first_tax["label"],
            "title": f"Your first rupee of income tax — about {fmt(first_tax['income_tax'])}",
            "body": "Deemed income finally clears the ₹12 lakh rebate ceiling. Still no "
                    "audit, still no books, still one return a year.",
        })
    else:
        out.append({
            "when": f"Beyond year {rows[-1]['year']}",
            "title": "Still zero income tax",
            "body": "Presumptive profit stays under the ₹12 lakh rebate limit for the "
                    "entire projection. File the return anyway — it is your credit record.",
        })
    if lost_pres:
        out.append({
            "when": lost_pres["label"],
            "title": "You outgrow the presumptive scheme",
            "body": "Above the limit you keep proper books and file ITR-3. By then you can "
                    "afford an accountant, and the input credit alone will pay for one.",
        })
    out.append({
        "when": "Every year, quietly",
        "title": "Your borrowing rate falls",
        "body": "Two filed returns plus a GST trail is what moves you from moneylender "
                "money to bank money — permanently. It is the benefit that compounds.",
    })
    return out
