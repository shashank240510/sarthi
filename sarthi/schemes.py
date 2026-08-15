"""
Sarthi — government scheme catalogue
====================================
Twenty-four central schemes an informal or micro business in India can reach.
Each entry knows how to check itself against a parsed profile, so the UI never
shows a wall of brochures — only what this person can actually get, and roughly
what it is worth to them in rupees.

Status is one of:
    "yes"  — you qualify today
    "may"  — conditional; the note says on what
    "no"   — locked; the note says what would unlock it
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from rules_engine import CR, L, RULES, fmt, pct

Facts = Dict[str, Any]
Result = Dict[str, Any]
Check = Callable[[Facts, Result], tuple]


# ══════════════════════════════════════════════════════════════════════════════
# helpers used by several checks
# ══════════════════════════════════════════════════════════════════════════════
def _always(_f: Facts, _r: Result):
    return "yes", ""


def _mudra_amount(_f: Facts, r: Result) -> str:
    return f"up to {fmt(r['mudra_tier']['max'])}"


# ══════════════════════════════════════════════════════════════════════════════
# THE CATALOGUE
# ══════════════════════════════════════════════════════════════════════════════
SCHEMES: List[Dict[str, Any]] = [

    # ── 1. the master key ─────────────────────────────────────────────────────
    {
        "id": "udyam", "group": "Registration", "emoji": "🪪",
        "name": "Udyam (MSME) Registration",
        "what": "The free certificate that turns you from 'informal' into a recognised enterprise.",
        "amount": lambda f, r: "Free · 10 minutes",
        "why": ("Aadhaar OTP, PAN, done. No documents to upload — it pulls from the GST and "
                "income-tax databases itself. Almost every other benefit on this page checks "
                "for this number first, and holding it costs you nothing and obliges you to nothing."),
        "where": "udyamregistration.gov.in",
        "docs": ["Aadhaar", "PAN", "Bank account"],
        "check": _always,
    },
    {
        "id": "udyam_assist", "group": "Registration", "emoji": "🤝",
        "name": "Udyam Assist Platform",
        "what": "Udyam for people with no GST and no formal papers at all.",
        "amount": lambda f, r: "Free · assisted",
        "why": ("Built specifically for Informal Micro Enterprises. A bank, NBFC or agency "
                "fills it in for you and you get a certificate that counts as Udyam for "
                "priority-sector lending. This is the door in if the main portal feels out of reach."),
        "where": "udyamassist.gov.in, or any bank branch",
        "docs": ["Aadhaar"],
        "check": lambda f, r: ("yes", "You have no GST yet — this is your easiest route in.")
        if not f.get("has_gst") else ("no", "You have GST, so use the main Udyam portal instead."),
    },

    # ── 2. credit ─────────────────────────────────────────────────────────────
    {
        "id": "mudra", "group": "Credit", "emoji": "🏦",
        "name": "PM Mudra Yojana",
        "what": "Collateral-free business loan. No guarantor, no property papers.",
        "amount": _mudra_amount,
        "why": ("Four tiers — Shishu up to ₹50,000, Kishore to ₹5 lakh, Tarun to ₹10 lakh and "
                "Tarun Plus to ₹20 lakh for anyone who has already repaid a Tarun loan. Backed "
                "by a government guarantee fund, which is the reason a bank will lend without security."),
        "where": "Any bank branch, or the Jan Samarth portal",
        "docs": ["Aadhaar", "PAN", "Business proof", "6 months bank statement"],
        "check": lambda f, r: ("yes", f"Your need of {fmt(r['loan_need'])} sits in the "
                                      f"{r['mudra_tier']['name']} tier."),
    },
    {
        "id": "svanidhi", "group": "Credit", "emoji": "🛒",
        "name": "PM SVANidhi",
        "what": "The street-vendor credit ladder, with an interest subsidy and UPI cashback.",
        "amount": lambda f, r: "₹15,000 → ₹25,000 → ₹50,000",
        "why": ("Repay the first loan on time and the next one is bigger. You get a 7% interest "
                "subsidy paid straight into your account, up to ₹1,600 a year in cashback simply "
                "for taking UPI payments, and a UPI-linked RuPay credit card after the second loan."),
        "where": "pmsvanidhi.mohua.gov.in, or your municipal office",
        "docs": ["Certificate of Vending", "Aadhaar", "Bank account"],
        "check": lambda f, r: ("yes", "You are a street vendor — this scheme exists for you.")
        if r["svanidhi"] else ("no", "Only for street vendors with a Certificate of Vending."),
    },
    {
        "id": "cgtmse", "group": "Credit", "emoji": "🛡️",
        "name": "Credit Guarantee (CGTMSE)",
        "what": "Lets a bank lend you serious money without taking your house as security.",
        "amount": lambda f, r: f"cover up to {fmt(RULES['credit']['cgtmse_cover'])}",
        "why": ("The trust guarantees the bank instead of you doing it. This is the difference "
                "between 'bring your property papers' and 'sign here'. It applies to term loans "
                "and working capital for any Udyam-registered micro or small enterprise."),
        "where": "Applied for by your bank — ask for it by name",
        "docs": ["Udyam certificate", "Project report", "Bank application"],
        "check": lambda f, r: ("yes", "Available the moment your Udyam number exists."),
    },
    {
        "id": "standup", "group": "Credit", "emoji": "🚀",
        "name": "Stand-Up India",
        "what": "₹10 lakh to ₹1 crore for a new business owned by an SC/ST or woman entrepreneur.",
        "amount": lambda f, r: "₹10 lakh – ₹1 crore",
        "why": ("Every scheduled commercial bank branch is expected to fund at least one SC/ST "
                "and one woman borrower under this. It is for a greenfield unit — your first "
                "venture in manufacturing, services, trading or agri-allied activity."),
        "where": "standupmitra.in, or any scheduled bank branch",
        "docs": ["Caste/gender proof", "Project report", "Aadhaar", "PAN"],
        "check": lambda f, r: ("yes", "You are in the target group for this scheme.")
        if (f.get("is_woman") or f.get("is_sc_st"))
        else ("no", "Reserved for SC/ST and women entrepreneurs setting up a new unit."),
    },
    {
        "id": "pmegp", "group": "Credit", "emoji": "🎁",
        "name": "PMEGP capital subsidy",
        "what": "A grant — not a loan — of 15% to 35% of your project cost.",
        "amount": lambda f, r: (fmt(r["pmegp_value"]) + " on a "
                                + fmt(r["pmegp_project"]) + " project") if r["pmegp_value"]
        else f"{pct(r['pmegp_rate'])} of project cost",
        "why": ("You never repay this part. Rates run 15% general/urban, 25% general/rural or "
                "special/urban, and 35% special/rural. Project ceilings are ₹50 lakh for "
                "manufacturing and ₹20 lakh for services. You contribute 5–10%; the bank funds the rest."),
        "where": "kviconline.gov.in/pmegpeportal",
        "docs": ["Project report", "Aadhaar", "Caste/category certificate", "Class VIII marksheet"],
        "check": lambda f, r: ("yes", f"New unit + {'rural' if f.get('area') == 'rural' else 'urban'}"
                                      f" + {f.get('category')} category → {pct(r['pmegp_rate'])}.")
        if f.get("is_new") else ("no", "Brand-new units only. A fresh second unit would qualify."),
    },
    {
        "id": "vishwakarma", "group": "Credit", "emoji": "🔨",
        "name": "PM Vishwakarma",
        "what": "For traditional artisans: a free toolkit, skill stipend and 5% loans.",
        "amount": lambda f, r: "₹15,000 toolkit + ₹3 lakh at 5%",
        "why": ("Eighteen traditional trades — carpenter, tailor, potter, blacksmith, cobbler, "
                "barber, mason, weaver and more. You get ₹15,000 towards tools, a training "
                "stipend of ₹500 a day, and collateral-free credit of ₹1 lakh then ₹2 lakh at a "
                "concessional 5% — far below anything else on this page."),
        "where": "pmvishwakarma.gov.in, via a CSC centre",
        "docs": ["Aadhaar", "Trade proof", "Bank account", "Ration card"],
        "check": lambda f, r: ("yes", "Your trade looks like one of the 18 covered.")
        if f.get("is_artisan") else ("may", "Only if your work is one of the 18 listed artisan trades."),
    },
    {
        "id": "clcss", "group": "Credit", "emoji": "⚙️",
        "name": "Credit Linked Capital Subsidy",
        "what": "15% back on money spent upgrading plant and machinery.",
        "amount": lambda f, r: "15% of machinery cost, up to ₹15 lakh",
        "why": ("Aimed at replacing old equipment with better technology. Applies to a defined "
                "list of products and processes, routed through your lending bank."),
        "where": "Through your bank, under the MSME technology programmes",
        "docs": ["Udyam certificate", "Machinery quotation", "Bank sanction"],
        "check": lambda f, r: ("yes", "You run a manufacturing unit — this is aimed at you.")
        if f["type"] == "manufacturer" else ("no", "For manufacturing units buying machinery."),
    },
    {
        "id": "treds", "group": "Credit", "emoji": "🧾",
        "name": "TReDS invoice discounting",
        "what": "Sell an unpaid invoice today instead of waiting 60 days for the money.",
        "amount": lambda f, r: "cash against invoices",
        "why": ("An RBI-regulated exchange where financiers bid to buy your receivables. You get "
                "paid immediately at a small discount, and the bid is on your buyer's credit "
                "rating, not yours — which is exactly why it works for a small supplier."),
        "where": "RXIL, M1xchange or Invoicemart",
        "docs": ["Udyam certificate", "GST registration", "Buyer invoices"],
        "check": lambda f, r: ("yes", "You bill businesses — your invoices can be discounted.")
        if (f["type"] in ("manufacturer", "service", "professional") and f["turnover"] > 20 * L)
        else ("may", "Useful once you are invoicing companies rather than walk-in customers."),
    },

    # ── 3. market access ──────────────────────────────────────────────────────
    {
        "id": "gem", "group": "Market access", "emoji": "🏛️",
        "name": "Government procurement (GeM)",
        "what": "A quarter of all government buying is reserved for micro and small firms.",
        "amount": lambda f, r: "25% of central + PSU purchasing",
        "why": ("Within that 25%, four percentage points are reserved for SC/ST-owned units and "
                "three for women-owned units. Registration on the GeM portal is free, and micro "
                "and small enterprises pay no tender fee and no earnest money deposit."),
        "where": "gem.gov.in",
        "docs": ["Udyam certificate", "PAN", "Bank account", "GST (for most categories)"],
        "check": lambda f, r: ("yes", "You are inside the reserved quota for your category.")
        if f.get("category") == "special" else ("yes", "Open to every Udyam-registered MSE."),
    },
    {
        "id": "payment45", "group": "Market access", "emoji": "⏱️",
        "name": "45-day payment protection",
        "what": "Buyers who hold your money past 45 days owe you compound interest.",
        "amount": lambda f, r: "3× RBI bank rate, compounded",
        "why": ("Under the MSMED Act and section 43B(h) of the income-tax law, a buyer cannot "
                "claim your bill as a tax deduction until they have actually paid you. That "
                "turns a polite follow-up into leverage, and it only exists if you are registered."),
        "where": "Automatic with Udyam; disputes go to the MSME Samadhaan portal",
        "docs": ["Udyam certificate", "Invoice with your Udyam number printed on it"],
        "check": lambda f, r: ("yes", "Print your Udyam number on every invoice to use this."),
    },
    {
        "id": "ecommerce", "group": "Market access", "emoji": "📦",
        "name": "Selling on Amazon / Flipkart / Meesho",
        "what": "Reach buyers outside your street — but this one has a hard prerequisite.",
        "amount": lambda f, r: "national market",
        "why": ("Supplying goods across state lines, or through a marketplace, requires GST "
                "registration from the very first rupee. Turnover is irrelevant to that rule. "
                "It is the single most common reason a small seller is quietly locked out."),
        "where": "Seller portals, after GST registration",
        "docs": ["GST registration", "PAN", "Bank account", "Udyam (optional)"],
        "check": lambda f, r: ("yes", "You already sell across states or online.")
        if f.get("interstate") else
        (("yes", "You have GST, so this market is already open to you.") if f.get("has_gst")
         else ("no", "Needs GST registration first — it is free to get.")),
    },
    {
        "id": "zed", "group": "Market access", "emoji": "🏅",
        "name": "MSME Sustainable (ZED) certification",
        "what": "A quality badge that large buyers look for, heavily subsidised for micro firms.",
        "amount": lambda f, r: "up to 80% of certification cost",
        "why": ("Zero Defect Zero Effect certification is graded bronze, silver and gold. Micro "
                "enterprises get the largest subsidy, with extra support for women-owned units. "
                "It matters most when you are trying to become a supplier to a bigger company."),
        "where": "zed.msme.gov.in",
        "docs": ["Udyam certificate"],
        "check": lambda f, r: ("yes", "Relevant once you sell to other businesses.")
        if f["type"] in ("manufacturer", "goods") else ("may", "Mostly aimed at manufacturers."),
    },
    {
        "id": "nsic", "group": "Market access", "emoji": "📋",
        "name": "NSIC Single Point Registration",
        "what": "Free tender documents and exemption from earnest money deposits.",
        "amount": lambda f, r: "tender fee + EMD waived",
        "why": ("Registration with the National Small Industries Corporation gets you issued "
                "tender sets at no cost and waives the deposit that normally locks small firms "
                "out of bidding. Free for micro and small enterprises."),
        "where": "nsic.co.in",
        "docs": ["Udyam certificate", "Audited accounts", "Bank reference"],
        "check": lambda f, r: ("may", "Worth it once you intend to bid for government work."),
    },

    # ── 4. social security ────────────────────────────────────────────────────
    {
        "id": "eshram", "group": "Social security", "emoji": "🆔",
        "name": "e-Shram card",
        "what": "The national register of unorganised workers — for you and anyone who helps you.",
        "amount": lambda f, r: "₹2 lakh accident cover, free",
        "why": ("Five minutes with Aadhaar. It carries accidental death and disability cover at "
                "no premium, and it is increasingly the list government uses when welfare or "
                "relief money is disbursed. There is no downside to being on it."),
        "where": "eshram.gov.in, or a CSC centre",
        "docs": ["Aadhaar", "Bank account", "Mobile linked to Aadhaar"],
        "check": _always,
    },
    {
        "id": "jandhan", "group": "Social security", "emoji": "🏧",
        "name": "Jan Dhan account",
        "what": "A zero-balance bank account with a free RuPay debit card.",
        "amount": lambda f, r: "₹2 lakh accident cover + ₹10,000 overdraft",
        "why": ("No minimum balance. The RuPay card carries built-in accident insurance, and "
                "after six months of good conduct the account can carry a small overdraft — "
                "often someone's first legitimate line of credit."),
        "where": "Any bank branch or bank mitra",
        "docs": ["Aadhaar"],
        "check": _always,
    },
    {
        "id": "pmjjby", "group": "Social security", "emoji": "🕊️",
        "name": "PM Jeevan Jyoti Bima Yojana",
        "what": "₹2 lakh of life cover for ₹436 a year.",
        "amount": lambda f, r: "₹2 lakh cover · ₹436/year",
        "why": ("That is about ₹36 a month, auto-debited from your bank account. For a household "
                "whose income depends on one person's daily work, this is the cheapest meaningful "
                "protection available anywhere in India. Age 18 to 50 at entry."),
        "where": "Your bank, or the Jan Suraksha portal",
        "docs": ["Bank account", "Aadhaar", "Consent for auto-debit"],
        "check": _always,
    },
    {
        "id": "pmsby", "group": "Social security", "emoji": "🚑",
        "name": "PM Suraksha Bima Yojana",
        "what": "₹2 lakh of accident cover for ₹20 a year.",
        "amount": lambda f, r: "₹2 lakh cover · ₹20/year",
        "why": ("Twenty rupees. For the year. Covers accidental death and permanent disability, "
                "which for anyone doing physical work is the risk that actually ends an income. "
                "Age 18 to 70."),
        "where": "Your bank, or the Jan Suraksha portal",
        "docs": ["Bank account", "Aadhaar", "Consent for auto-debit"],
        "check": _always,
    },
    {
        "id": "apy", "group": "Social security", "emoji": "👴",
        "name": "Atal Pension Yojana",
        "what": "A guaranteed pension from age 60, for anyone in the unorganised sector.",
        "amount": lambda f, r: "₹1,000–₹5,000 a month for life",
        "why": ("You choose the pension you want and pay a fixed contribution until 60; the "
                "younger you join, the smaller the contribution. Your spouse continues to receive "
                "it after you, and the accumulated corpus goes to your nominee. Join between 18 and 40."),
        "where": "Your bank",
        "docs": ["Bank account", "Aadhaar"],
        "check": _always,
    },
    {
        "id": "pmjay", "group": "Social security", "emoji": "🏥",
        "name": "Ayushman Bharat (PM-JAY)",
        "what": "₹5 lakh a year of hospital cover per family, cashless.",
        "amount": lambda f, r: "₹5 lakh/family/year",
        "why": ("One hospital admission is what most often forces a small business owner back to "
                "a moneylender. Eligibility is based on the deprivation criteria in the SECC "
                "database — check your name before you assume you are out."),
        "where": "pmjay.gov.in, or any empanelled hospital",
        "docs": ["Aadhaar", "Ration card"],
        "check": lambda f, r: ("may", "Check your name on the list — eligibility is household-based."),
    },
    {
        "id": "pmkvy", "group": "Social security", "emoji": "🎓",
        "name": "Skill India / PMKVY",
        "what": "Free short courses with a recognised certificate at the end.",
        "amount": lambda f, r: "free training",
        "why": ("Useful in two directions: upgrading your own trade, and getting a certificate "
                "for a helper so you can hire and retain them properly. Some courses carry a "
                "stipend while you attend."),
        "where": "skillindiadigital.gov.in",
        "docs": ["Aadhaar"],
        "check": _always,
    },

    # ── 5. tax route ──────────────────────────────────────────────────────────
    {
        "id": "presumptive", "group": "Tax", "emoji": "🧮",
        "name": "Presumptive taxation (s.58)",
        "what": "Declare a fixed percentage as profit. No books, no audit, one return a year.",
        "amount": lambda f, r: f"{pct(r['presumptive_rate'])} of turnover deemed as income",
        "why": ("This is the provision that makes small-business tax genuinely simple. You do not "
                "maintain accounts, you are not audited, and you do not have to prove a single "
                "expense. Business turnover up to ₹2 crore — ₹3 crore if cash receipts are 5% or "
                "less — and professionals up to ₹50 lakh, or ₹75 lakh on the same digital condition."),
        "where": "File ITR-4 by 31 July",
        "docs": ["PAN", "Aadhaar", "Bank statement", "Turnover figure"],
        "check": lambda f, r: ("yes", "You are inside the limit — this is your simplest route.")
        if r["presumptive_eligible"]
        else ("no", f"Turnover above {fmt(r['presumptive_limit'])} — you would keep books and file ITR-3."),
    },
    {
        "id": "composition", "group": "Tax", "emoji": "📉",
        "name": "GST composition scheme",
        "what": "A flat percentage of turnover instead of full GST machinery.",
        "amount": lambda f, r: f"{pct(r['comp_rate'])} of turnover ≈ {fmt(r['comp_tax'])}/year",
        "why": ("One simple statement a quarter and one return a year. No invoice-level uploads, "
                "no credit matching. The trade-off: you cannot charge GST on your bills and cannot "
                "claim input credit — so it suits you if you sell to ordinary customers rather than "
                "to businesses."),
        "where": "Opt in with Form CMP-02 at gst.gov.in",
        "docs": ["GST registration"],
        "check": lambda f, r: ("yes", f"Eligible — flat {pct(r['comp_rate'])} instead of full GST.")
        if r["comp_eligible"]
        else ("no", "You sell interstate." if f.get("interstate")
              else f"Turnover above the {fmt(r['comp_limit'])} limit."),
    },
    {
        "id": "itc", "group": "Tax", "emoji": "♻️",
        "name": "Input tax credit",
        "what": "Get back the GST you already pay on stock, rent and equipment.",
        "amount": lambda f, r: f"about {fmt(r['gst_input'])} a year",
        "why": ("Right now that GST is buried in what you pay suppliers and you simply absorb it. "
                "Registered under the regular scheme, it becomes money you reclaim. Note this is "
                "the one benefit the composition scheme takes away from you."),
        "where": "Claimed in your GSTR-3B",
        "docs": ["GST registration", "Purchase invoices with GST"],
        "check": lambda f, r: ("no", "Composition scheme gives this up in exchange for simplicity.")
        if r["comp_eligible"] and r["gst_required"]
        else (("yes", "You are on the regular scheme — claim it every month.")
              if r["gst_required"] or f.get("has_gst")
              else ("may", "Unlocks only if you register for GST voluntarily.")),
    },
]


# ══════════════════════════════════════════════════════════════════════════════
def catalogue(f: Facts, r: Result) -> List[Dict[str, Any]]:
    """Run every scheme's check against this profile and sort: yes → may → no."""
    order = {"yes": 0, "may": 1, "no": 2}
    out: List[Dict[str, Any]] = []

    for s in SCHEMES:
        try:
            status, note = s["check"](f, r)
        except Exception:                        # a broken check must never break the page
            status, note = "may", "Check eligibility on the official portal."
        try:
            amount = s["amount"](f, r)
        except Exception:
            amount = "—"

        out.append({**{k: v for k, v in s.items() if k not in ("check", "amount")},
                    "status": status, "note": note, "amount": amount})

    out.sort(key=lambda x: (order[x["status"]], x["group"]))
    return out


def counts(cat: List[Dict[str, Any]]) -> Dict[str, int]:
    return {
        "yes": sum(1 for c in cat if c["status"] == "yes"),
        "may": sum(1 for c in cat if c["status"] == "may"),
        "no": sum(1 for c in cat if c["status"] == "no"),
        "total": len(cat),
    }


GROUPS = ["Registration", "Credit", "Market access", "Social security", "Tax"]
