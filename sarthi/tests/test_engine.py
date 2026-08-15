"""
Sarthi — test suite
===================
Run from the project root:   pytest -q

These are the checks that stop a demo becoming embarrassing: the slab arithmetic
is cross-checked by hand at five income points, every GST and presumptive
threshold is probed on both sides, and each built-in example is asserted end to
end. The parser tests exist because a plain-language parser fails silently — it
does not raise, it just quietly reads the wrong number.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import investments                                    # noqa: E402
import schemes                                        # noqa: E402
from parser import EXAMPLES, parse                    # noqa: E402
from rules_engine import (CR, L, evaluate, fmt, income_tax, milestones,  # noqa: E402
                          project)


def facts(**kw):
    base = dict(type="goods", turnover=12 * L, state="Maharashtra", employees=0,
                digital_share=0.4, interstate=False, category="general", area="urban",
                purchase_share=0.75, loan_need=100_000, has_gst=False, is_new=False,
                is_artisan=False, is_woman=False, is_sc_st=False, guessed={}, raw="")
    base.update(kw)
    return base


# ══════════════════════════════════════════════════════════════════════════════
# A · slab arithmetic, cross-checked by hand
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("income,expected,workings", [
    (400_000,        0, "inside the nil slab"),
    (1_200_000,      0, "60,000 slab tax exactly cancelled by the 60,000 rebate"),
    (1_210_000, 10_400, "61,500 tax, marginal relief caps it at the 10,000 excess, +4% cess"),
    (1_600_000, 124_800, "20k + 40k + 60k = 120,000, no rebate, +4% cess"),
    (2_500_000, 343_200, "20+40+60+80+100+30 = 330,000, +4% cess"),
])
def test_income_tax(income, expected, workings):
    assert income_tax(income)["total"] == expected, workings


def test_marginal_relief_is_continuous_around_the_rebate_edge():
    """No cliff: one rupee more of income must never cost thousands more in tax."""
    before = income_tax(1_200_000)["total"]
    after = income_tax(1_200_100)["total"]
    assert after - before < 200


# ══════════════════════════════════════════════════════════════════════════════
# B · the headline claim
# ══════════════════════════════════════════════════════════════════════════════
def test_two_crore_fully_digital_pays_zero_income_tax():
    """The headline claim, and it lands on the rebate ceiling exactly: 6% of 2cr = 12L."""
    r = evaluate(facts(turnover=2 * CR, digital_share=1.0))
    assert r["deemed_income"] == 12 * L
    assert r["tax"]["total"] == 0
    assert r["presumptive_limit"] == 3 * CR      # <=5% cash raises the ceiling


def test_five_percent_cash_blends_the_rate_and_costs_a_little_tax():
    """8% applies to the cash slice, so 95% digital is 6.1%, not 6% — and 12.2L > 12L."""
    r = evaluate(facts(turnover=2 * CR, digital_share=0.95))
    assert r["deemed_income"] == 12_20_000
    assert r["tax"]["total"] > 0
    assert r["presumptive_limit"] == 3 * CR      # still inside the low-cash condition


# ══════════════════════════════════════════════════════════════════════════════
# C · thresholds, probed on both sides
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("kw,expected", [
    (dict(turnover=39_90_000),                                   False),
    (dict(turnover=40 * L),                                      True),
    (dict(type="service", turnover=19_90_000),                   False),
    (dict(type="service", turnover=20 * L),                      True),
    (dict(state="Sikkim", turnover=19 * L),                      False),
    (dict(state="Sikkim", turnover=20 * L),                      True),
    (dict(turnover=5 * L, interstate=True),                      True),   # goods, any turnover
    (dict(type="service", turnover=5 * L, interstate=True),      False),  # services: threshold applies
])
def test_gst_required(kw, expected):
    assert evaluate(facts(**kw))["gst_required"] is expected


@pytest.mark.parametrize("kw,expected", [
    (dict(turnover=140 * L),                     True),
    (dict(turnover=160 * L),                     False),
    (dict(type="service", turnover=45 * L),      True),
    (dict(type="service", turnover=60 * L),      False),
])
def test_composition_eligibility(kw, expected):
    assert evaluate(facts(**kw))["comp_eligible"] is expected


def test_restaurant_composition_rate_is_five_percent():
    assert evaluate(facts(type="restaurant", turnover=1 * CR))["comp_rate"] == 0.05


@pytest.mark.parametrize("digital,expected", [(0.40, False), (0.96, True)])
def test_professional_presumptive_ceiling_moves_with_cash_share(digital, expected):
    r = evaluate(facts(type="professional", turnover=60 * L, digital_share=digital))
    assert r["presumptive_eligible"] is expected


def test_mudra_tier_picks_the_smallest_that_fits():
    assert evaluate(facts(loan_need=30_000))["mudra_tier"]["name"] == "Shishu"
    assert evaluate(facts(loan_need=300_000))["mudra_tier"]["name"] == "Kishore"
    assert evaluate(facts(loan_need=800_000))["mudra_tier"]["name"] == "Tarun"
    assert evaluate(facts(loan_need=18 * L))["mudra_tier"]["name"] == "Tarun Plus"


def test_pmegp_rate_matrix():
    assert evaluate(facts(category="special", area="rural"))["pmegp_rate"] == 0.35
    assert evaluate(facts(category="special", area="urban"))["pmegp_rate"] == 0.25
    assert evaluate(facts(category="general", area="rural"))["pmegp_rate"] == 0.25
    assert evaluate(facts(category="general", area="urban"))["pmegp_rate"] == 0.15


def test_pmegp_only_pays_out_for_new_units():
    assert evaluate(facts(is_new=False))["pmegp_value"] == 0
    assert evaluate(facts(is_new=True))["pmegp_value"] > 0


# ══════════════════════════════════════════════════════════════════════════════
# D · currency formatting — the bug that quietly rewrites the law
# ══════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("n,expected", [
    (0, "₹0"), (999, "₹999"), (45_000, "₹45,000"), (1 * L, "₹1 lakh"),
    (2_50_000, "₹2.5 lakh"), (3 * L, "₹3 lakh"), (20 * L, "₹20 lakh"),
    (30 * L, "₹30 lakh"), (40 * L, "₹40 lakh"),      # trailing zeros must survive
    (1_20_00_000, "₹1.2 crore"), (2 * CR, "₹2 crore"), (10 * CR, "₹10 crore"),
])
def test_fmt(n, expected):
    assert fmt(n) == expected


# ══════════════════════════════════════════════════════════════════════════════
# E · the parser, on every built-in example
# ══════════════════════════════════════════════════════════════════════════════
def _by_label(fragment):
    return next(text for label, text in EXAMPLES if fragment in label)


def test_tea_stall_is_both_a_restaurant_supply_and_a_street_vendor():
    """These are orthogonal: restaurant drives GST, street vendor drives PM SVANidhi."""
    f = parse(_by_label("Tea stall"))
    assert f["type"] == "restaurant"
    assert f["is_street_vendor"] is True
    assert f["turnover"] == 800 * 300
    assert f["state"] == "Uttar Pradesh"
    assert f["digital_share"] == 0.20
    assert evaluate(f)["svanidhi"] is True
    assert evaluate(f)["comp_rate"] == 0.05          # restaurant rate, not the 1% goods rate


def test_kirana():
    f = parse(_by_label("Kirana"))
    assert f["type"] == "goods"
    assert f["turnover"] == 8_000 * 300
    assert f["state"] == "Rajasthan"
    # "my wife helps me, no other workers" — one person helps, and the phrase
    # "no OTHER workers" confirms she is the one rather than denying her
    assert f["employees"] == 1
    assert f["has_gst"] is False


def test_freelancer_monthly_is_annualised():
    f = parse(_by_label("Freelancer"))
    assert f["turnover"] == 45_000 * 12
    assert f["digital_share"] == 0.95
    assert f["state"] == "Maharashtra"


def test_vendor_does_not_confuse_the_loan_with_the_daily_takings():
    """'₹2,500 a day. I borrowed ₹40,000' — the sentence break is what separates them."""
    f = parse(_by_label("Street vendor"))
    assert f["turnover"] == 2_500 * 300
    assert f["loan_need"] == 40_000
    # selling samosas is a restaurant supply for GST, and a street vendor for SVANidhi
    assert f["type"] == "restaurant"
    assert f["is_street_vendor"] is True


def test_a_pure_goods_hawker_falls_back_to_the_vendor_tax_type():
    f = parse("I push a fruit cart in Delhi, about 1200 rupees a day")
    assert f["is_street_vendor"] is True
    assert f["type"] == "vendor"
    assert evaluate(f)["comp_rate"] == 0.01           # goods rate, not the 5% food rate


def test_factory():
    f = parse(_by_label("Small factory"))
    assert f["type"] == "manufacturer"
    assert f["turnover"] == 1_20_00_000
    assert f["employees"] == 6
    assert f["interstate"] is True
    assert f["state"] == "Tamil Nadu"


def test_salon_period_word_before_the_number():
    """'Monthly collection around ₹2.5 lakh' — the qualifier precedes the amount."""
    f = parse(_by_label("Salon"))
    assert f["turnover"] == 2_50_000 * 12
    assert f["employees"] == 3
    assert f["digital_share"] == 0.50
    assert f["state"] == "Madhya Pradesh"


def test_artisan_flags():
    f = parse(_by_label("artisan"))
    assert f["category"] == "special"
    assert f["is_woman"] is True
    assert f["area"] == "rural"
    assert f["is_new"] is True
    assert f["is_artisan"] is True
    assert f["turnover"] == 6 * L
    assert f["state"] == "Bihar"


@pytest.mark.parametrize("text", [
    "", "hello", "I do some work", "chai ka thela, 800 rupees per day",
    "₹5 crore turnover software company in Bangalore, 40 employees, all exports",
    "!!!", "1", "₹₹₹", "i earn 500 crore per day obviously",
])
def test_parser_never_raises_and_always_evaluates(text):
    f = parse(text)
    r = evaluate(f)
    assert f["turnover"] >= 0
    assert r["tax"]["total"] >= 0
    assert r["msme_class"]


# ══════════════════════════════════════════════════════════════════════════════
# F · schemes, projection and investments hold together
# ══════════════════════════════════════════════════════════════════════════════
def test_every_scheme_resolves_for_every_example():
    for _label, text in EXAMPLES:
        f = parse(text)
        r = evaluate(f)
        cat = schemes.catalogue(f, r)
        assert len(cat) == len(schemes.SCHEMES)
        assert all(c["status"] in ("yes", "may", "no") for c in cat)
        assert all(isinstance(c["amount"], str) and c["amount"] for c in cat)
        assert schemes.counts(cat)["yes"] >= 5      # nobody should see an empty page


def test_street_vendor_sees_svanidhi_and_others_do_not():
    vendor = parse(_by_label("Street vendor"))
    ids = {c["id"]: c["status"] for c in schemes.catalogue(vendor, evaluate(vendor))}
    assert ids["svanidhi"] == "yes"

    shop = parse(_by_label("Kirana"))
    ids = {c["id"]: c["status"] for c in schemes.catalogue(shop, evaluate(shop))}
    assert ids["svanidhi"] == "no"


def test_projection_grows_and_crosses_the_threshold_exactly_once():
    f = facts(turnover=30 * L)
    rows = project(f, years=5, growth=0.18)
    assert len(rows) == 6
    assert rows[0]["turnover"] == 30 * L
    assert all(rows[i + 1]["turnover"] > rows[i]["turnover"] for i in range(5))

    flags = [row["gst_required"] for row in rows]
    assert flags[0] is False and flags[-1] is True
    assert flags == sorted(flags, key=bool)          # never flips back off


def test_zero_growth_projection_is_flat():
    rows = project(facts(turnover=10 * L), years=5, growth=0.0)
    assert len({row["turnover"] for row in rows}) == 1


def test_milestones_always_returns_something_readable():
    for _label, text in EXAMPLES:
        f = parse(text)
        ms = milestones(project(f, 5, 0.18), f)
        assert len(ms) >= 4
        assert all(m["when"] and m["title"] and m["body"] for m in ms)


def test_investment_ladder_is_ordered_and_never_negative():
    for _label, text in EXAMPLES:
        f = parse(text)
        r = evaluate(f)
        steps = investments.ladder(f, r)
        assert [s["order"] for s in steps] == sorted(s["order"] for s in steps)
        assert all(s["monthly"] >= 0 for s in steps)
        assert steps[0]["id"] == "protection"        # protection always comes first
        assert sum(s["share"] for s in steps) == pytest.approx(100, abs=3)


def test_surplus_never_goes_negative_even_on_a_tiny_business():
    r = evaluate(facts(turnover=50_000))
    assert investments.surplus(facts(turnover=50_000), r)["annual"] >= 0
