"""
Sarthi — what to do with the surplus
====================================
Information about where a newly-formalised micro business can put spare money,
ordered by what protects you first rather than by what returns most.

Two honest points this module is built around, because most "investment tips"
content for small businesses gets both wrong:

1. Under the **new tax regime** — which is the default, and which nearly every
   presumptive filer is on — section 80C, 80CCD(1B) and friends give you **no
   deduction at all**. PPF and NPS are still fine instruments, but choose them
   for the return and the safety, not for a tax break you will not receive.

2. For a micro business, the highest-return use of the next ₹10,000 is usually
   **the business itself** — more stock, a better machine, a second cart. A
   financial instrument has to beat that, and often does not.

Nothing here is financial advice. Sarthi is not a financial adviser, and the
returns shown are indicative — small-savings rates are revised every quarter
and market-linked returns are not guaranteed.
"""

from __future__ import annotations

from typing import Any, Dict, List

from rules_engine import L, fmt

# realistic operating margin by business type — used to estimate a real surplus,
# which is a different thing from the *deemed* income the tax law assumes
MARGIN = {
    "goods": 0.10, "manufacturer": 0.14, "restaurant": 0.20, "service": 0.35,
    "professional": 0.45, "transport": 0.22, "vendor": 0.25,
}

# indicative returns, for comparison only — small-savings rates change quarterly
INSTRUMENTS: List[Dict[str, Any]] = [
    {
        "id": "protection", "emoji": "🛡️", "tier": "Protect first",
        "name": "PMJJBY + PMSBY + Ayushman Bharat",
        "cost": "₹456 a year, total",
        "ret": "—",
        "risk": "None",
        "lock": "Renews yearly",
        "body": ("₹436 buys ₹2 lakh of life cover, ₹20 buys ₹2 lakh of accident cover, and "
                 "PM-JAY covers hospital bills up to ₹5 lakh if your household is on the list. "
                 "One hospital admission is the single most common reason a small business owner "
                 "ends up back with a moneylender — this is the cheapest way to close that hole."),
        "tax": "Not an investment; pure protection.",
    },
    {
        "id": "emergency", "emoji": "🪣", "tier": "Then a buffer",
        "name": "Emergency fund — sweep-in FD or RD",
        "cost": "3 months of business costs",
        "ret": "~6.5–7%",
        "risk": "Very low",
        "lock": "Instant access",
        "body": ("Keep it boring and reachable. A sweep-in fixed deposit pays deposit interest "
                 "but behaves like a savings account when you need it. The point of this money "
                 "is not the return — it is never having to borrow at 36% because a supplier "
                 "wanted cash on a bad week."),
        "tax": "Interest is taxable at your slab. At zero tax, that costs you nothing.",
    },
    {
        "id": "business", "emoji": "📈", "tier": "Then the business",
        "name": "Reinvest in your own trade",
        "cost": "whatever it takes",
        "ret": "often 25–60%",
        "risk": "Medium",
        "lock": "None",
        "body": ("More stock, a second cart, a better machine, a fridge, a delivery cycle. For a "
                 "micro enterprise this usually returns far more than any financial product, "
                 "because you are buying capacity in a business you already know how to run. "
                 "Be honest about which purchase actually raises sales, and which is just tidier."),
        "tax": "Under presumptive taxation you do not need to prove the expense at all.",
    },
    {
        "id": "apy", "emoji": "👴", "tier": "Then old age",
        "name": "Atal Pension Yojana",
        "cost": "from ~₹42/month at age 18",
        "ret": "Guaranteed pension",
        "risk": "None — government backed",
        "lock": "Until age 60",
        "body": ("Pick the pension you want — ₹1,000 to ₹5,000 a month — and pay a fixed amount "
                 "until 60. The younger you start the smaller that amount. Your spouse keeps "
                 "receiving it after you, and the corpus goes to your nominee. Built for exactly "
                 "the person who has no employer and therefore no PF."),
        "tax": "No deduction under the new regime; the pension itself is the point.",
    },
    {
        "id": "ppf", "emoji": "🌳", "tier": "Long and safe",
        "name": "Public Provident Fund",
        "cost": "₹500 to ₹1.5 lakh a year",
        "ret": "~7.1% (revised quarterly)",
        "risk": "None — sovereign",
        "lock": "15 years, partial withdrawal from year 7",
        "body": ("Interest is tax-free on the way out, which quietly makes it competitive with a "
                 "much higher taxable return. The lock-in is real, so fund it from money you have "
                 "genuinely finished needing. Can be opened at any bank or post office."),
        "tax": "Tax-free interest and maturity. But no 80C deduction on the new regime.",
    },
    {
        "id": "ssy", "emoji": "👧", "tier": "Long and safe",
        "name": "Sukanya Samriddhi Yojana",
        "cost": "₹250 to ₹1.5 lakh a year",
        "ret": "~8.2% (revised quarterly)",
        "risk": "None — sovereign",
        "lock": "Until she turns 21",
        "body": ("Only for a daughter under 10, one account per girl, up to two girls. It is the "
                 "highest guaranteed rate the government currently offers to a small saver, and "
                 "the maturity is tax-free."),
        "tax": "Tax-free. No 80C deduction on the new regime.",
    },
    {
        "id": "sip", "emoji": "📊", "tier": "Growth, with risk",
        "name": "Index fund SIP",
        "cost": "from ₹500 a month",
        "ret": "market-linked, not guaranteed",
        "risk": "High over 1 year, lower over 10",
        "lock": "None, but needs patience",
        "body": ("A broad index fund bought monthly, ignored for a decade. This is the part of the "
                 "ladder that can lose money in any given year — which is precisely why it comes "
                 "after protection, buffer and business, never before them. Only use money you "
                 "will not need for at least five years."),
        "tax": "Capital gains tax applies on redemption.",
    },
    {
        "id": "gold", "emoji": "🥇", "tier": "Growth, with risk",
        "name": "Gold — ETF or digital gold",
        "cost": "from ₹100",
        "ret": "tracks gold price",
        "risk": "Medium",
        "lock": "None",
        "body": ("If gold is already how your household saves, an ETF removes the making charges, "
                 "the storage worry and the purity argument. Note that Sovereign Gold Bonds are no "
                 "longer being issued in new tranches, so an ETF or a fund is the practical route now."),
        "tax": "Capital gains tax applies on sale.",
    },
]


# ══════════════════════════════════════════════════════════════════════════════
def surplus(f: Dict[str, Any], r: Dict[str, Any]) -> Dict[str, int]:
    """Estimate real annual and monthly surplus — deliberately conservative."""
    turnover = float(f.get("turnover") or 0)
    margin = MARGIN.get(f.get("type", "goods"), 0.15)
    gross = turnover * margin

    # money that leaves before anything can be invested
    tax_out = r["tax"]["total"]
    gst_out = r["comp_tax"] if (r["gst_required"] and r["comp_eligible"]) else 0
    filing = 9_000 if (r["gst_required"] or r["presumptive_eligible"]) else 0

    # a household has to live on most of it — assume 65% of gross profit is drawn
    household = gross * 0.65
    net = max(0.0, gross - tax_out - gst_out - filing - household)

    return {
        "margin_pct": int(round(margin * 100)),
        "gross_profit": int(round(gross)),
        "household_draw": int(round(household)),
        "outgo": int(round(tax_out + gst_out + filing)),
        "annual": int(round(net)),
        "monthly": int(round(net / 12)),
    }


def ladder(f: Dict[str, Any], r: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Split the estimated monthly surplus across the ladder, protection first."""
    s = surplus(f, r)
    m = s["monthly"]

    # fixed costs come off the top before anything is shared out
    protection_monthly = 38                       # (436 + 20) / 12, rounded
    left = max(0, m - protection_monthly)

    emergency_target = int(round(s["gross_profit"] * 0.25))   # ~3 months of costs
    apy_monthly = 210 if m > 600 else 100

    after_apy = max(0, left - apy_monthly)
    steps: List[Dict[str, Any]] = [
        {
            "id": "protection", "order": 1, "label": "Protection",
            "monthly": protection_monthly,
            "note": "₹436 + ₹20 a year. Do this before literally anything else.",
        },
        {
            "id": "emergency", "order": 2, "label": "Emergency buffer",
            "monthly": int(round(after_apy * 0.40)),
            "note": f"Build towards {fmt(emergency_target)} — roughly three months of running costs.",
        },
        {
            "id": "business", "order": 3, "label": "Back into the business",
            "monthly": int(round(after_apy * 0.35)),
            "note": "Stock, equipment, capacity. Usually the highest return you can get.",
        },
        {
            "id": "apy", "order": 4, "label": "Atal Pension Yojana",
            "monthly": apy_monthly,
            "note": "Fixed contribution, guaranteed pension from 60.",
        },
        {
            "id": "long", "order": 5, "label": "PPF / Sukanya Samriddhi",
            "monthly": int(round(after_apy * 0.15)),
            "note": "Safe, tax-free, long lock-in. Fund it from money you have finished needing.",
        },
        {
            "id": "growth", "order": 6, "label": "Index SIP / gold",
            "monthly": int(round(after_apy * 0.10)),
            "note": "Only money you will not touch for five years or more. Can fall in any given year.",
        },
    ]

    total = sum(x["monthly"] for x in steps) or 1
    for x in steps:
        x["share"] = round(100 * x["monthly"] / total)
        x["annual"] = x["monthly"] * 12
    return steps


def headline(f: Dict[str, Any], r: Dict[str, Any]) -> str:
    """One sentence that sets expectations honestly before any numbers appear."""
    s = surplus(f, r)
    if s["monthly"] < 500:
        return ("At this turnover there is very little left over after the household draws its "
                "living, so the only two things worth doing are the ₹456 of protection and "
                "getting your borrowing rate down. Everything else can wait until sales grow.")
    return (f"After tax, filing costs and a household draw, roughly {fmt(s['monthly'])} a month "
            f"looks spare. The order below matters more than the amounts — protection before "
            f"growth, every time.")
