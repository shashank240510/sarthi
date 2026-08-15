"""
Sarthi — the language layer
===========================
Gemini is used for **tone and conversation only**. Every rupee figure comes from
``rules_engine`` and is passed *into* the prompt as established fact, so the
model is never asked to compute a threshold or a tax amount. That is the whole
trick: an LLM is excellent at explaining a number warmly in someone's own
register, and unreliable at remembering what the number is.

If there is no API key, no network, or the call fails, every function here
falls back to a rules-based answer. The app must never show an error because
an API was unreachable — a person standing at a tea stall does not care why.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional

from rules_engine import fmt, pct

# model preference order — the first that initialises wins
MODEL_CANDIDATES = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]

_state: Dict[str, Any] = {"ready": False, "model": None, "name": None, "error": None}


# ══════════════════════════════════════════════════════════════════════════════
# SETUP
# ══════════════════════════════════════════════════════════════════════════════
def _read_key() -> Optional[str]:
    """Look for a key in Streamlit secrets, then the environment. Never hard-code one."""
    try:
        import streamlit as st
        for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            if k in st.secrets:
                v = str(st.secrets[k]).strip()
                if v and "YOUR_" not in v.upper():
                    return v
    except Exception:
        pass
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        v = (os.environ.get(k) or "").strip()
        if v and "YOUR_" not in v.upper():
            return v
    return None


def init() -> bool:
    """Configure Gemini once. Returns True if the language layer is live."""
    if _state["ready"]:
        return True
    key = _read_key()
    if not key:
        _state["error"] = "no key"
        return False
    try:
        import google.generativeai as genai
    except ImportError:
        _state["error"] = "google-generativeai not installed"
        return False

    try:
        genai.configure(api_key=key)
    except Exception as e:                                   # bad key format etc.
        _state["error"] = f"configure failed: {e}"
        return False

    for name in MODEL_CANDIDATES:
        try:
            _state["model"] = genai.GenerativeModel(
                name,
                generation_config={"temperature": 0.55, "max_output_tokens": 700},
            )
            _state["name"] = name
            _state["ready"] = True
            _state["error"] = None
            return True
        except Exception as e:                               # try the next model
            _state["error"] = str(e)
    return False


def available() -> bool:
    return bool(_state["ready"])


def mode_label() -> str:
    if _state["ready"]:
        return f"Gemini {_state['name']} + rules engine"
    return "offline rules engine"


def _ask(prompt: str, timeout: int = 25) -> Optional[str]:
    """One guarded call. Returns None on any problem at all."""
    if not _state["ready"] and not init():
        return None
    try:
        resp = _state["model"].generate_content(
            prompt, request_options={"timeout": timeout}
        )
        text = (getattr(resp, "text", "") or "").strip()
        return text or None
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════════
# CONTEXT — the facts the model is allowed to talk about
# ══════════════════════════════════════════════════════════════════════════════
def build_context(f: Dict[str, Any], r: Dict[str, Any]) -> str:
    lines = [
        f"Business type: {f.get('type')}",
        f"State: {f.get('state')} ({'special category' if r['special'] else 'normal category'})",
        f"Annual turnover: {fmt(f.get('turnover'))}",
        f"People working there: {f.get('employees')}",
        f"Share of payments taken digitally: {pct(f.get('digital_share', 0))}",
        f"Sells outside the state or online: {'yes' if f.get('interstate') else 'no'}",
        f"Category: {f.get('category')}, area: {f.get('area')}",
        "",
        f"GST registration required: {'YES' if r['gst_required'] else 'NO'} "
        f"(threshold {fmt(r['gst_threshold'])}, headroom {fmt(r['headroom'])})",
        f"GST composition scheme available: {'yes' if r['comp_eligible'] else 'no'}"
        + (f", flat {pct(r['comp_rate'])} = {fmt(r['comp_tax'])} a year" if r["comp_eligible"] else ""),
        f"Presumptive taxation available: {'yes' if r['presumptive_eligible'] else 'no'} "
        f"(limit {fmt(r['presumptive_limit'])})",
        f"Deemed income: {fmt(r['deemed_income'])} at {pct(r['presumptive_rate'])} of turnover",
        f"INCOME TAX PAYABLE: {fmt(r['tax']['total'])}"
        + ("  ← zero, because the section 87A rebate covers it" if r["zero_tax"] else ""),
        f"MSME class: {r['msme_class']}",
        f"Mudra tier they fit: {r['mudra_tier']['name']} up to {fmt(r['mudra_tier']['max'])}",
        f"Moneylender at 36% on {fmt(r['loan_need'])} costs {fmt(r['informal_interest'])}/yr; "
        f"a bank at 10.5% costs {fmt(r['formal_interest'])}/yr; saving {fmt(r['credit_saving'])}/yr",
        f"Total annual value of registering: {fmt(r['total_gain'])}; "
        f"total annual cost: {fmt(r['total_cost'])}; net: {fmt(r['net_benefit'])}",
    ]
    if r["svanidhi"]:
        lines.append("Eligible for PM SVANidhi (street vendor ladder ₹15k → ₹25k → ₹50k, "
                     "7% interest subsidy, up to ₹1,600/yr UPI cashback)")
    if r["pmegp_value"]:
        lines.append(f"Eligible for PMEGP capital subsidy: {fmt(r['pmegp_value'])} "
                     f"({pct(r['pmegp_rate'])} of a {fmt(r['pmegp_project'])} project)")
    return "\n".join(lines)


PERSONA = """You are Sarthi, a warm, plain-spoken guide who helps people running very
small businesses in India understand formalisation. Your job is to remove fear, not to
lecture or to police anyone.

Hard rules:
- Use ONLY the figures given to you in FACTS. Never invent, adjust or recalculate a
  number, a threshold, a rate or a scheme limit. If something is not in FACTS, say you
  are not sure rather than guessing.
- Write in short, simple sentences an ordinary shopkeeper would understand. No jargon.
  If you must use a term like "input tax credit", explain it in the same breath.
- Never shame anyone for being unregistered. Assume they had good reasons.
- Do not use emoji. Do not use headings or bullet lists unless asked.
- Be brief."""


# ══════════════════════════════════════════════════════════════════════════════
# NARRATION — the friendly paragraph above the dashboard
# ══════════════════════════════════════════════════════════════════════════════
def narrate(f: Dict[str, Any], r: Dict[str, Any]) -> str:
    ctx = build_context(f, r)
    prompt = (
        f"{PERSONA}\n\nFACTS ABOUT THIS PERSON'S BUSINESS:\n{ctx}\n\n"
        f"They described it as: \"{(f.get('raw') or '').strip()[:400]}\"\n\n"
        "Write three or four sentences directly to them. Lead with the single most "
        "reassuring true thing in the facts. Mention what they would actually pay and "
        "the biggest thing registering unlocks. End with one concrete next step. "
        "No preamble, no sign-off."
    )
    out = _ask(prompt)
    return out or _narrate_offline(f, r)


def _narrate_offline(f: Dict[str, Any], r: Dict[str, Any]) -> str:
    bits: List[str] = []

    if r["zero_tax"]:
        bits.append(
            f"Start with the good news: a business your size pays **no income tax at all**. "
            f"Under presumptive taxation you declare {pct(r['presumptive_rate'])} of turnover as "
            f"profit — that is {fmt(r['deemed_income'])} — and the ₹60,000 rebate wipes the bill "
            f"out completely. No account books, no audit, one return a year."
        )
    else:
        bits.append(
            f"On {fmt(f['turnover'])} of turnover your income tax works out to about "
            f"**{fmt(r['tax']['total'])}** — calculated on a deemed profit of "
            f"{fmt(r['deemed_income'])}, without you having to keep books or face an audit."
        )

    if not r["gst_required"]:
        bits.append(
            f"GST does not apply to you. The threshold for your kind of business in "
            f"{f['state']} is {fmt(r['gst_threshold'])}, and you have {fmt(r['headroom'])} "
            f"of room before it does."
        )
    elif r["comp_eligible"]:
        bits.append(
            f"GST registration does apply, but you can take the composition scheme — a flat "
            f"{pct(r['comp_rate'])} of turnover, about {fmt(r['comp_tax'])} a year, with one "
            f"simple statement each quarter instead of monthly filing."
        )
    else:
        bits.append(
            f"GST registration applies. Under the regular scheme you add GST to your bills and "
            f"claim back the {fmt(r['gst_input'])} you already pay on purchases, so it is not "
            f"money out of your own margin."
        )

    bits.append(
        f"The real prize is cheaper money: {fmt(r['loan_need'])} from a moneylender at 36% "
        f"costs {fmt(r['informal_interest'])} a year, while the same amount under Mudra "
        f"{r['mudra_tier']['name']} costs about {fmt(r['formal_interest'])} — a saving of "
        f"**{fmt(r['credit_saving'])} every year**, with no collateral."
    )
    bits.append("Next step: register on Udyam. It is free, takes ten minutes with Aadhaar, "
                "and obliges you to nothing.")
    return " ".join(bits)


# ══════════════════════════════════════════════════════════════════════════════
# CHAT
# ══════════════════════════════════════════════════════════════════════════════
def answer(question: str, f: Dict[str, Any], r: Dict[str, Any],
           history: Optional[List[Dict[str, str]]] = None) -> str:
    ctx = build_context(f, r)
    convo = ""
    if history:
        convo = "\n".join(
            f"{'Them' if m['role'] == 'user' else 'You'}: {m['content']}"
            for m in history[-6:]
        )
        convo = f"\nRecent conversation:\n{convo}\n"

    prompt = (
        f"{PERSONA}\n\nFACTS ABOUT THIS PERSON'S BUSINESS:\n{ctx}\n{convo}\n"
        f"They now ask: \"{question.strip()[:500]}\"\n\n"
        "Answer in two to four short sentences using only the facts above. If the question "
        "is outside those facts, say plainly what you do not know and point them to who "
        "would — a chartered accountant, the GST Seva Kendra, or their bank."
    )
    out = _ask(prompt)
    return out or answer_offline(question, f, r)


def answer_offline(question: str, f: Dict[str, Any], r: Dict[str, Any]) -> str:
    """Keyword-matched answers built from the engine's own numbers. Always works."""
    q = (question or "").lower()

    def has(*words: str) -> bool:
        return any(w in q for w in words)

    if has("gst", "registration", "register"):
        if not r["gst_required"]:
            return (f"GST is optional for you right now. The threshold for your type of business "
                    f"in {f['state']} is {fmt(r['gst_threshold'])} and you are at "
                    f"{fmt(f['turnover'])}, so you have {fmt(r['headroom'])} of headroom. "
                    f"Register voluntarily only if you want to sell to companies, sell online, "
                    f"or claim back the {fmt(r['gst_input'])} of GST hidden in your purchases.")
        if r["comp_eligible"]:
            return (f"Yes, GST applies — but take the composition scheme. It is a flat "
                    f"{pct(r['comp_rate'])} of turnover, roughly {fmt(r['comp_tax'])} a year, "
                    f"with one statement a quarter and one return a year. You tick that option "
                    f"in Form CMP-02 when you register at gst.gov.in. Registration itself is free.")
        return (f"GST applies to you. Under the regular scheme you charge GST on your bills and "
                f"claim credit on your purchases, so about {fmt(r['gst_net'])} a year actually "
                f"reaches the government — but you collected it from customers, so it never came "
                f"out of your margin. Ask your accountant about the QRMP option to file quarterly.")

    if has("tax", "income tax", "itr", "return", "how much do i owe", "kitna"):
        if r["zero_tax"]:
            return (f"Zero. Your deemed income is {fmt(r['deemed_income'])} — "
                    f"{pct(r['presumptive_rate'])} of turnover under the presumptive scheme — and "
                    f"the ₹60,000 rebate under section 87A covers the whole bill for anyone under "
                    f"₹12 lakh. File ITR-4 by 31 July anyway: a filed return showing zero is the "
                    f"document that proves your income when you apply for a loan.")
        return (f"About {fmt(r['tax']['total'])} for the year, on a deemed income of "
                f"{fmt(r['deemed_income'])}. That is {pct(r['presumptive_rate'])} of your turnover "
                f"treated as profit — you do not keep books and you are not audited. One ITR-4, "
                f"due 31 July.")

    if has("loan", "mudra", "credit", "borrow", "interest", "bank"):
        return (f"You fit the Mudra {r['mudra_tier']['name']} tier, up to "
                f"{fmt(r['mudra_tier']['max'])}, with no collateral and no guarantor. On the "
                f"{fmt(r['loan_need'])} you need, a moneylender at 36% costs "
                f"{fmt(r['informal_interest'])} a year and a bank at around 10.5% costs "
                f"{fmt(r['formal_interest'])} — you keep {fmt(r['credit_saving'])}. Apply at any "
                f"bank branch or on the Jan Samarth portal.")

    if has("udyam", "msme", "certificate"):
        return (f"Udyam registration is free, online, and takes about ten minutes with Aadhaar "
                f"and PAN at udyamregistration.gov.in. You would be classed as "
                f"{r['msme_class']}. It obliges you to nothing, and almost every other benefit "
                f"— collateral-free loans, the 45-day payment rule, government tenders — checks "
                f"for that number first.")

    if has("scheme", "subsidy", "benefit", "yojana", "government"):
        parts = [f"The biggest one for you is cheaper credit — about {fmt(r['credit_saving'])} a "
                 f"year saved on interest."]
        if r["svanidhi"]:
            parts.append("As a street vendor you also get PM SVANidhi: ₹15,000 rising to ₹50,000, "
                         "a 7% interest subsidy and up to ₹1,600 a year cashback just for taking UPI.")
        if r["pmegp_value"]:
            parts.append(f"Because this is a new unit, PMEGP would give you about "
                         f"{fmt(r['pmegp_value'])} as a grant you never repay.")
        parts.append("Open the Schemes tab — everything you qualify for is listed there with "
                     "where to apply.")
        return " ".join(parts)

    if has("upi", "digital", "cash", "phonepe", "gpay"):
        if r["digital_saving"] > 0:
            return (f"Taking payments digitally drops your deemed profit rate from 8% to 6%, worth "
                    f"about {fmt(r['digital_saving'])} of tax a year to you. It also raises your "
                    f"presumptive turnover ceiling from ₹2 crore to ₹3 crore, and it builds the "
                    f"transaction record a bank actually lends against. A QR code is free.")
        return ("You are already taking most payments digitally, which is the right side of this. "
                "It keeps your deemed profit at the lower 6% rate and builds the record banks "
                "lend against.")

    if has("invest", "save", "saving", "ppf", "sip", "pension", "insurance"):
        return ("Protection first: ₹436 a year for ₹2 lakh of life cover under PMJJBY and ₹20 a "
                "year for ₹2 lakh of accident cover under PMSBY. Then a buffer of about three "
                "months of running costs. Then your own business, which usually beats any "
                "financial product at your size. The Investments tab lays out the whole ladder. "
                "I am not a financial adviser, so treat it as information rather than advice.")

    if has("hire", "employee", "staff", "worker", "pf", "esic"):
        n = f.get("employees", 0)
        if n >= 20:
            return (f"With {n} people you cross both thresholds: ESIC at 10 and EPF at 20. Both "
                    f"are registrations rather than penalties — they give your staff medical "
                    f"cover and a provident fund, and they make you a documented employer.")
        if n >= 10:
            return (f"At {n} workers ESIC applies (10 or more, 20 in some states). EPF starts at "
                    f"20. Until then there is no mandatory registration for staff — but do get "
                    f"everyone an e-Shram card, which is free and carries ₹2 lakh accident cover.")
        return (f"With {n} people helping you there is no mandatory EPF or ESIC — those start at "
                f"20 and 10 employees. Get everyone an e-Shram card though: free, five minutes, "
                f"and it carries ₹2 lakh of accident cover.")

    if has("audit", "books", "accounts", "bookkeeping"):
        if r["presumptive_eligible"]:
            return ("Under the presumptive scheme you do not maintain account books and you are "
                    "not audited — that is the entire point of it. Keep a simple record of daily "
                    "sales for your own sake, and your bank statement does the rest.")
        return (f"Above {fmt(r['presumptive_limit'])} of turnover the presumptive scheme closes "
                f"and you keep regular books and file ITR-3. By that stage the input tax credit "
                f"alone usually pays for an accountant.")

    return ("I can answer questions about your GST position, your income tax, Mudra and other "
            "loans, which government schemes you qualify for, and what to do with any surplus. "
            "Ask me one of those, or open the tabs above — every number there is calculated from "
            "what you told me. For anything specific to your books, a chartered accountant or "
            "your local GST Seva Kendra is the right person.")


SUGGESTIONS = [
    "Do I have to register for GST?",
    "How much tax will I actually pay?",
    "What loan can I get without collateral?",
    "Which schemes am I eligible for?",
    "Is switching to UPI worth it?",
]
