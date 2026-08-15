"""
Sarthi 🧭 — Informal Economy Tax-Simplicity Advisor
===================================================
Run with:   streamlit run app.py

Describe a small business in plain words; Sarthi works out which registrations
apply, what you would actually owe, and what money formalising unlocks.

Architecture
------------
    parser.py        plain text  → structured facts        (rule-based, offline)
    rules_engine.py  facts       → tax, thresholds, credit  (the only place numbers live)
    schemes.py       facts       → 24 government schemes, filtered to this person
    investments.py   facts       → what to do with any surplus
    ai.py            facts       → warm language via Gemini, with an offline fallback
    charts.py        data        → hand-rolled SVG, palette validated for this surface
    ui.py            everything  → CSS, the 3-D orb, HTML builders

Gemini is optional and is used for *tone only* — every rupee figure comes from
the rules engine and is passed into the prompt as fact, so the model is never
asked to compute a threshold. No key? The app degrades to rule-written prose and
loses nothing but warmth.
"""

from __future__ import annotations

import time

import streamlit as st

import ai
import charts
import investments
import schemes
import ui
from parser import EXAMPLES, parse
from rules_engine import (RULES, TYPE_LABEL, evaluate, fmt, milestones, pct,
                          project)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Sarthi | Your guide out of the informal economy",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ui.inject_css()
ui.fx()

DEFAULTS = {"facts": None, "result": None, "narration": "", "pending": None, "chat": []}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)

# widget-backed keys are NOT pre-seeded here — a value passed to the widget while
# session_state already holds the key makes Streamlit show the default instead
WIDGET_KEYS = ("growth", "scheme_filter", "story_input")

ai.init()


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 🧭 Sarthi")
    st.caption(f"India · FY {RULES['fy']} · rules engine v1")

    st.markdown("**Language layer**")
    if ai.available():
        st.success(f"Connected — {ai.mode_label()}", icon="⚡")
    else:
        st.info("Running offline. Every number still works — only the phrasing is "
                "written by rules instead of by Gemini.", icon="🔌")
        with st.expander("Turn on Gemini"):
            st.markdown(
                "Add a key to `.streamlit/secrets.toml`:\n\n"
                "```toml\nGEMINI_API_KEY = \"your-key\"\n```\n\n"
                "…or export `GEMINI_API_KEY` before launching. Never paste a key "
                "into the source — it ends up in your git history."
            )

    st.divider()
    st.markdown("**What Sarthi will not do**")
    st.caption(
        "Report you, judge you, or ask for a document before it has shown you a "
        "reason. Nothing you type leaves this machine unless the Gemini layer is on, "
        "and even then only the description and the computed figures are sent."
    )
    st.divider()
    st.caption(
        "Estimates for FY 2026-27. Rates vary by HSN/SAC code, state and your actual "
        "books. Confirm with a chartered accountant or your GST Seva Kendra before "
        "registering. Nothing here is investment advice."
    )


# ══════════════════════════════════════════════════════════════════════════════
# HERO
# ══════════════════════════════════════════════════════════════════════════════
thinking = st.session_state.pending is not None
has_result = st.session_state.result is not None

left, right = st.columns([1.05, 0.95], gap="large")

with left:
    if thinking:
        head = "Reading<br><span class='grad'>your story…</span>"
        lede = "Pulling out what you sell, how much, where, and how you get paid."
    elif has_result:
        head = "Here is<br><span class='grad'>where you stand.</span>"
        lede = ("Every figure below is calculated from your own numbers. Correct anything "
                "I misread and it all recalculates instantly.")
    else:
        head = "Stop guessing.<br><span class='grad'>Start growing.</span>"
        lede = ("Tell Sarthi what you do, in your own words. You will get the registration "
                "that applies to you, what you would actually pay — usually far less than "
                "you fear — and the rupee value of what formalising unlocks.")

    st.markdown(
        ui.hero_copy(head, lede, [
            "🔒 Runs on your machine",
            "⚡ <em>0</em> forms to read",
            "🏛️ <em>24</em> schemes mapped",
            "🧮 <em>47</em> tests on the tax math",
        ]),
        unsafe_allow_html=True,
    )

with right:
    mode = "think" if thinking else ("happy" if has_result else "idle")
    caption = {"think": "sarthi · thinking", "happy": "sarthi · ready",
               "idle": "sarthi · listening"}[mode]
    ui.orb(mode=mode, height=310, caption=caption)


# ══════════════════════════════════════════════════════════════════════════════
# INPUT
# ══════════════════════════════════════════════════════════════════════════════
if not has_result and not thinking:
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    story = st.text_area(
        "Tell Sarthi what you do",
        placeholder="e.g. I sell tea outside the college gate in Lucknow. I make around "
                    "₹800 a day, mostly cash. My brother helps me.",
        height=118,
        label_visibility="collapsed",
        key="story_input",
    )

    st.markdown("<div class='k' style='margin:2px 0 8px'>Or start from one of these</div>",
                unsafe_allow_html=True)
    cols = st.columns(4)
    for i, (label, text) in enumerate(EXAMPLES):
        if cols[i % 4].button(label, key=f"eg{i}", use_container_width=True,
                              type="secondary"):
            st.session_state.pending = text
            st.rerun()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    if st.button("⚡  Activate Sarthi", type="primary"):
        if story.strip():
            st.session_state.pending = story
            st.rerun()
        else:
            st.warning("Tell Sarthi what you do first — even one line is enough.")


# ══════════════════════════════════════════════════════════════════════════════
# THINKING BEAT  (one deliberate pause so the orb can react)
# ══════════════════════════════════════════════════════════════════════════════
if thinking:
    text = st.session_state.pending
    slot = st.empty()
    with slot.container():
        prog = st.progress(0, text="Reading your description…")
        facts = parse(text)
        prog.progress(35, text="Matching thresholds for "
                               f"{facts['state']} · {TYPE_LABEL[facts['type']]}…")
        result = evaluate(facts)
        prog.progress(65, text="Checking 24 schemes against your profile…")
        narration = ai.narrate(facts, result)          # slow only when Gemini is on
        prog.progress(100, text="Ready.")
        time.sleep(0.35)
    slot.empty()

    st.session_state.facts = facts
    st.session_state.result = result
    st.session_state.narration = narration
    st.session_state.pending = None
    st.session_state.chat = []
    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# RESULT
# ══════════════════════════════════════════════════════════════════════════════
if has_result:
    f = dict(st.session_state.facts)

    # ── correction panel — every widget re-runs the engine ────────────────────
    with st.expander("🔍  Here is what I understood — fix anything I got wrong", expanded=False):
        c = st.columns(4)
        types = list(TYPE_LABEL.keys())
        f["type"] = c[0].selectbox("Kind of business", types,
                                   index=types.index(f["type"]),
                                   format_func=lambda k: TYPE_LABEL[k])
        f["turnover"] = c[1].number_input("Yearly sales (₹)", min_value=0,
                                          value=int(f["turnover"]), step=50_000)
        f["state"] = c[2].selectbox("State", RULES["states"],
                                    index=RULES["states"].index(f["state"]))
        f["employees"] = c[3].number_input("People working with you", min_value=0,
                                           value=int(f["employees"]), step=1)

        c = st.columns(4)
        dig = {"Almost all cash": 0.02, "Mostly cash": 0.20, "Mixed": 0.40,
               "Half and half": 0.50, "Mostly digital": 0.60,
               "Practically all digital": 0.95, "Every rupee digital": 1.0}
        cur = min(dig, key=lambda k: abs(dig[k] - f["digital_share"]))
        f["digital_share"] = dig[c[0].selectbox("Payments taken digitally",
                                                list(dig), index=list(dig).index(cur))]
        f["interstate"] = c[1].selectbox("Sell outside your state?", [False, True],
                                         index=int(bool(f["interstate"])),
                                         format_func=lambda b: "Yes, or online" if b
                                         else "No, only within state")
        f["category"] = c[2].selectbox("Category", ["general", "special"],
                                       index=["general", "special"].index(f["category"]),
                                       format_func=lambda k: "General" if k == "general"
                                       else "SC/ST/OBC/Woman/Minority/PwD")
        f["area"] = c[3].selectbox("Location", ["urban", "rural"],
                                   index=["urban", "rural"].index(f["area"]),
                                   format_func=str.title)

        c = st.columns(4)
        f["purchase_share"] = c[0].slider("Purchases as share of sales", 0.0, 0.95,
                                          float(f["purchase_share"]), 0.05,
                                          help="Used only to size your input tax credit")
        f["loan_need"] = c[1].number_input("Loan you could use (₹)", min_value=0,
                                           value=int(f["loan_need"] or 0), step=10_000)
        f["is_new"] = c[2].checkbox("Brand-new business", value=bool(f.get("is_new")),
                                    help="PMEGP funds new units only")
        f["is_artisan"] = c[3].checkbox("Traditional artisan trade",
                                        value=bool(f.get("is_artisan")),
                                        help="Unlocks PM Vishwakarma")

    st.session_state.facts = f
    r = evaluate(f)
    st.session_state.result = r
    cat = schemes.catalogue(f, r)
    cnt = schemes.counts(cat)

    # ── verdict ───────────────────────────────────────────────────────────────
    if not r["gst_required"]:
        st.markdown(ui.verdict(
            "good",
            "You are below the GST line — registration is optional for you",
            f"Yearly sales of <b>{fmt(f['turnover'])}</b> sit under the "
            f"<b>{fmt(r['gst_threshold'])}</b> threshold for "
            f"{'service' if r['is_service'] else 'goods'} businesses in {f['state']}"
            f"{' (special-category state)' if r['special'] else ''}. You have "
            f"<b>{fmt(r['headroom'])}</b> of headroom before it applies.",
        ), unsafe_allow_html=True)
    else:
        why = ("you supply goods outside your state or through an online marketplace, so "
               "registration applies from the very first rupee — turnover is irrelevant"
               if r["gst_reason"] == "interstate" else
               f"your sales of <b>{fmt(f['turnover'])}</b> cross the "
               f"<b>{fmt(r['gst_threshold'])}</b> threshold")
        st.markdown(ui.verdict(
            "warn", "GST registration applies to you",
            f"That is because {why}. It is smaller than it sounds — the detail is below.",
        ), unsafe_allow_html=True)

    # ── Sarthi's own words ────────────────────────────────────────────────────
    st.markdown(ui.strip(
        f"<b>🧭 Sarthi says</b><br>{ui.md_inline(st.session_state.narration)}", "mint"),
        unsafe_allow_html=True)

    # ── headline tiles ────────────────────────────────────────────────────────
    c = st.columns(4)
    c[0].markdown(ui.stat(
        "Income tax you'd owe", "₹0" if r["zero_tax"] else fmt(r["tax"]["total"]),
        (f"Deemed income of {fmt(r['deemed_income'])} is under the ₹12 lakh rebate "
         f"limit. Nothing to pay." if r["zero_tax"]
         else f"On presumptive income of {fmt(r['deemed_income'])}"),
        "money" if r["zero_tax"] else "volt", 0), unsafe_allow_html=True)
    c[1].markdown(ui.stat(
        "GST you'd actually pay",
        ("Not applicable" if not (r["gst_required"] or f["has_gst"])
         else fmt(r["comp_tax"]) if r["comp_eligible"] else fmt(r["gst_net"])),
        ("You are below the threshold" if not (r["gst_required"] or f["has_gst"])
         else f"Composition: flat {pct(r['comp_rate'])} of turnover" if r["comp_eligible"]
         else f"Collected from customers, less {fmt(r['gst_input'])} of credit"),
        "cy", 70), unsafe_allow_html=True)
    c[2].markdown(ui.stat(
        "Value registering unlocks", fmt(r["total_gain"]),
        "Per year — mostly cheaper credit. Broken down in Benefits.",
        "money", 140), unsafe_allow_html=True)
    c[3].markdown(ui.stat(
        "Schemes open to you", str(cnt["yes"]),
        f"{cnt['may']} more are conditional · {cnt['no']} locked for now",
        "bolt", 210), unsafe_allow_html=True)

    if r["zero_tax"]:
        st.markdown(ui.strip(
            "<b>Read this first.</b> A business your size pays <b>zero income tax</b>. Under "
            f"presumptive taxation you keep no account books, face no audit and prove no "
            f"expenses — you declare {pct(r['presumptive_rate'])} of turnover as profit and "
            f"pay tax on that. At {fmt(r['deemed_income'])} the ₹60,000 rebate wipes the bill "
            "out entirely. Registering costs you nothing in tax."), unsafe_allow_html=True)

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # TABS
    # ══════════════════════════════════════════════════════════════════════════
    t1, t2, t3, t4, t5 = st.tabs([
        f"🏛️  See schemes  ({cnt['yes']})",
        "🎁  Benefits",
        "📈  Future planning",
        "💰  Investment advice",
        "💬  Ask Sarthi",
    ])

    # ───────────────────────────── TAB 1 · SCHEMES ────────────────────────────
    with t1:
        st.markdown(ui.section(
            f"<span class='grad'>{cnt['yes']} schemes</span> are open to you today",
            "Filtered against your turnover, state, category and trade — not a brochure. "
            "Locked ones stay visible so you can see what growth would unlock."),
            unsafe_allow_html=True)

        groups = ["Everything"] + schemes.GROUPS
        pick = st.radio("Filter", groups, horizontal=True, label_visibility="collapsed",
                        key="scheme_filter")
        shown = [s for s in cat if pick == "Everything" or s["group"] == pick]

        cols = st.columns(3, gap="medium")
        for i, s in enumerate(shown):
            cols[i % 3].markdown(ui.scheme_card(s, delay=(i % 3) * 60),
                                 unsafe_allow_html=True)

        st.markdown(ui.strip(
            "<b>Do these three first.</b> Udyam registration, an e-Shram card, and the "
            "₹456 a year of PMJJBY plus PMSBY. Together they take under an hour, cost less "
            "than ₹500 for the year, and every other item on this page assumes they exist.",
            "gold"), unsafe_allow_html=True)

    # ───────────────────────────── TAB 2 · BENEFITS ───────────────────────────
    with t2:
        st.markdown(ui.section(
            f"Registering is worth <span class='grad'>{fmt(r['total_gain'])}</span> a year to you",
            "Against a total cost of tax and filing help of "
            f"{fmt(r['total_cost'])}. Here is where each rupee comes from."),
            unsafe_allow_html=True)

        st.markdown(f"<div class='glass rise'><div class='k' style='margin-bottom:14px'>"
                    f"Annual value against annual cost</div>"
                    f"{charts.cost_benefit(r['total_gain'], r['total_cost'])}</div>",
                    unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        a, b = st.columns([1.15, 0.85], gap="large")

        with a:
            st.markdown("<div class='k' style='margin-bottom:10px'>The biggest single lever — "
                        "the price of money</div>", unsafe_allow_html=True)
            st.markdown(ui.bar(
                f"Moneylender at 36% on {fmt(r['loan_need'])}",
                f"{fmt(r['informal_interest'])}/yr", 100, "bad", 0), unsafe_allow_html=True)
            st.markdown(ui.bar(
                f"Mudra {r['mudra_tier']['name']} at about 10.5%, no collateral",
                f"{fmt(r['formal_interest'])}/yr",
                100 * r["formal_interest"] / max(1, r["informal_interest"]), "good", 90),
                unsafe_allow_html=True)
            st.markdown(ui.strip(
                f"Same loan, same person. The only difference is a piece of paper — and it "
                f"leaves <b>{fmt(r['credit_saving'])}</b> a year in your pocket. Over five "
                f"years that is {fmt(r['credit_saving'] * 5)}.", "mint"), unsafe_allow_html=True)

        with b:
            rows = "".join(
                f"<tr><td>{ui.esc(g['label'])}</td>"
                f"<td class='num ok'>{fmt(g['amount'])}</td></tr>" for g in r["gains"])
            rows += (f"<tr class='tot'><td>Total unlocked</td>"
                     f"<td class='num ok'>{fmt(r['total_gain'])}</td></tr>")
            st.markdown(f"<div class='glass rise'><table class='t'>"
                        f"<tr><th>What you gain</th><th class='num'>Per year</th></tr>"
                        f"{rows}</table></div>", unsafe_allow_html=True)

            crows = ""
            for cst in r["costs"]:
                tag = " <span class='no'>(passed to customers)</span>" if cst["passthrough"] else ""
                crows += (f"<tr><td>{ui.esc(cst['label'])}{tag}</td>"
                          f"<td class='num'>{fmt(cst['amount'])}</td></tr>")
            crows += (f"<tr class='tot'><td>Actually out of pocket</td>"
                      f"<td class='num'>{fmt(r['total_cost'])}</td></tr>")
            st.markdown(f"<div class='glass rise d2' style='margin-top:16px'><table class='t'>"
                        f"<tr><th>What it costs</th><th class='num'>Per year</th></tr>"
                        f"{crows}</table></div>", unsafe_allow_html=True)

        if r["gst_required"] or f["has_gst"]:
            st.markdown(ui.strip(
                "<b>The bit nobody explains.</b> Under the regular GST scheme the tax is not "
                "your money — you add it to the customer's bill, pass it on, and reclaim every "
                "rupee of GST you paid on stock, rent and equipment. Under composition it "
                f"<i>is</i> your cost, but it is only {pct(r['comp_rate'])} and the paperwork is "
                "a quarter of the work. "
                + ("Sell mainly to walk-in customers? Take composition. Sell to businesses? "
                   "Take the regular scheme — your buyers need a GST invoice to claim their own "
                   "credit, and without one they will quietly move to a supplier who gives them one."
                   if r["comp_eligible"] else "")), unsafe_allow_html=True)

        if r["digital_saving"] > 0:
            st.markdown(ui.strip(
                f"<b>A free {fmt(r['digital_saving'])} a year.</b> Taking every payment by UPI "
                f"drops your deemed profit from 8% to 6%, saves about "
                f"{fmt(r['digital_saving'])} of tax, raises your presumptive ceiling from "
                f"₹2 crore to ₹3 crore, and builds the transaction record banks lend against. "
                f"A QR code costs nothing.", "gold"), unsafe_allow_html=True)

    # ─────────────────────────── TAB 3 · FUTURE PLANNING ──────────────────────
    with t3:
        st.markdown(ui.section(
            "What the next <span class='grad'>five years</span> look like",
            "Drag the growth rate to see when each rule starts to apply to you. "
            "Nothing here is a surprise if you can see it coming."), unsafe_allow_html=True)

        g = st.slider("Assumed yearly growth", min_value=0, max_value=60,
                      value=18, step=2, format="%d%%", key="growth")
        rows = project(f, years=5, growth=g / 100)

        st.markdown(
            f"<div class='glass rise'>"
            f"<div class='k'>Turnover, next five years</div>"
            f"<div style='font-size:12.5px;color:#aab2d8;margin:2px 0 14px'>"
            f"Growing at {g}% a year from {fmt(f['turnover'])} today. Hover any point for detail."
            f"</div>{charts.turnover_line(rows, r['gst_threshold'])}</div>",
            unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='glass rise'>"
            f"<div class='k'>What you would pay each year</div>"
            f"<div style='font-size:12.5px;color:#aab2d8;margin:2px 0 14px'>"
            f"Income tax plus any GST that is genuinely out of pocket.</div>"
            f"{charts.outgo_bars(rows)}</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        trows = ""
        for row in rows:
            gst = ("<span class='hot'>required</span>" if row["gst_required"]
                   else "<span class='no'>not yet</span>")
            pres = ("<span class='ok'>yes</span>" if row["presumptive_eligible"]
                    else "<span class='hot'>books needed</span>")
            trows += (f"<tr><td>{row['label']}</td>"
                      f"<td class='num'>{fmt(row['turnover'])}</td>"
                      f"<td class='num'>{fmt(row['deemed_income'])}</td>"
                      f"<td class='num'>{fmt(row['income_tax'])}</td>"
                      f"<td>{gst}</td><td>{pres}</td>"
                      f"<td>{row['msme_class']}</td></tr>")
        st.markdown(
            f"<div class='glass rise'><table class='t'><tr>"
            f"<th>Year</th><th class='num'>Turnover</th><th class='num'>Deemed income</th>"
            f"<th class='num'>Income tax</th><th>GST</th><th>Presumptive</th><th>MSME class</th>"
            f"</tr>{trows}</table></div>", unsafe_allow_html=True)

        st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='k' style='margin-bottom:12px'>The moments that actually "
                    "change the rules for you</div>", unsafe_allow_html=True)
        st.markdown(ui.timeline(milestones(rows, f)), unsafe_allow_html=True)

    # ─────────────────────────── TAB 4 · INVESTMENTS ──────────────────────────
    with t4:
        s = investments.surplus(f, r)
        steps = investments.ladder(f, r)

        st.markdown(ui.section(
            "What to do with what is <span class='grad'>left over</span>",
            investments.headline(f, r)), unsafe_allow_html=True)

        st.markdown(ui.strip(
            "<b>Sarthi is not a financial adviser.</b> What follows is information about "
            "options, not a recommendation, and the returns shown are indicative — "
            "small-savings rates are revised every quarter and market-linked returns are "
            "never guaranteed. The <i>order</i> is the part worth taking seriously.",
            "gold"), unsafe_allow_html=True)

        c = st.columns(4)
        c[0].markdown(ui.stat("Assumed margin", f"{s['margin_pct']}%",
                              f"Typical for {TYPE_LABEL[f['type']].lower()}", "volt", 0),
                      unsafe_allow_html=True)
        c[1].markdown(ui.stat("Gross profit", fmt(s["gross_profit"]),
                              "Before household draw and tax", "cy", 70),
                      unsafe_allow_html=True)
        c[2].markdown(ui.stat("Household draw", fmt(s["household_draw"]),
                              "Assumed 65% — the family has to live", "bolt", 140),
                      unsafe_allow_html=True)
        c[3].markdown(ui.stat("Spare each month", fmt(s["monthly"]),
                              "After tax, filing and living costs", "money", 210),
                      unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='glass rise'><div class='k'>Suggested monthly split</div>"
            f"<div style='font-size:12.5px;color:#aab2d8;margin:2px 0 14px'>"
            f"Protection first, growth last. Hover any bar for the yearly figure.</div>"
            f"{charts.allocation_bars(steps)}</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='k' style='margin-bottom:12px'>The ladder, in order</div>",
                    unsafe_allow_html=True)
        for i, step in enumerate(steps):
            st.markdown(ui.rung(i + 1, step["label"], step["note"],
                                f"₹{step['monthly']:,}", "per month", delay=i * 60),
                        unsafe_allow_html=True)

        st.markdown(ui.strip(
            "<b>One correction most guides get wrong.</b> You are almost certainly on the "
            "<b>new tax regime</b> — it is the default, and it is what makes your presumptive "
            "tax zero. On that regime, section 80C, 80CCD(1B) and the rest give you "
            "<b>no deduction at all</b>. PPF and NPS are still fine instruments; just choose "
            "them for the return and the safety, never for a tax break you will not receive."),
            unsafe_allow_html=True)

        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='k' style='margin-bottom:12px'>The instruments themselves</div>",
                    unsafe_allow_html=True)
        cols = st.columns(3, gap="medium")
        for i, inst in enumerate(investments.INSTRUMENTS):
            cols[i % 3].markdown(f"""
                <div class="card" style="animation-delay:{(i % 3) * 60}ms">
                  <div class="pill may">{ui.esc(inst['tier'])}</div>
                  <div class="top"><div class="em">{inst['emoji']}</div>
                    <h4>{ui.esc(inst['name'])}</h4></div>
                  <div class="amt">{ui.esc(inst['cost'])}</div>
                  <p class="body">{ui.esc(inst['body'])}</p>
                  <div class="note">{ui.esc(inst['tax'])}</div>
                  <div class="meta"><span>📈 {ui.esc(inst['ret'])}</span>
                    <span>⚖️ {ui.esc(inst['risk'])}</span>
                    <span>🔒 {ui.esc(inst['lock'])}</span></div>
                </div>""", unsafe_allow_html=True)

    # ───────────────────────────── TAB 5 · CHAT ───────────────────────────────
    with t5:
        st.markdown(ui.section(
            "Ask Sarthi <span class='grad'>anything</span>",
            f"Answers use your own numbers. Running on {ai.mode_label()}."),
            unsafe_allow_html=True)

        if not st.session_state.chat:
            st.markdown("<div class='k' style='margin-bottom:8px'>Start with</div>",
                        unsafe_allow_html=True)
            sc = st.columns(len(ai.SUGGESTIONS))
            for i, q in enumerate(ai.SUGGESTIONS):
                if sc[i].button(q, key=f"sug{i}", use_container_width=True, type="secondary"):
                    st.session_state.chat.append({"role": "user", "content": q})
                    st.session_state.chat.append(
                        {"role": "assistant", "content": ai.answer(q, f, r,
                                                                   st.session_state.chat)})
                    st.rerun()

        for m in st.session_state.chat:
            with st.chat_message(m["role"], avatar="🧭" if m["role"] == "assistant" else "🧑"):
                st.markdown(m["content"])

        with st.form("chatform", clear_on_submit=True):
            cc = st.columns([5, 1])
            q = cc[0].text_input("Your question", label_visibility="collapsed",
                                 placeholder="Ask about tax, loans, schemes, anything…")
            sent = cc[1].form_submit_button("Send", use_container_width=True)
        if sent and q.strip():
            st.session_state.chat.append({"role": "user", "content": q})
            st.session_state.chat.append(
                {"role": "assistant", "content": ai.answer(q, f, r, st.session_state.chat)})
            st.rerun()

    # ── reset ─────────────────────────────────────────────────────────────────
    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
    if st.button("↺  Start over with a different business", type="secondary"):
        for k, v in DEFAULTS.items():
            st.session_state[k] = v
        for k in WIDGET_KEYS:
            st.session_state.pop(k, None)
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# FOOTER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(f"""
<div style="margin-top:60px;padding-top:26px;border-top:1px solid rgba(140,150,220,.14);
            color:#6e769e;font-size:12.5px;line-height:1.75">
  <b style="color:#aab2d8">Sarthi — a guide, not a gatekeeper.</b><br>
  Every threshold, slab and scheme limit lives in one <code>RULES</code> table in
  <code>rules_engine.py</code>. Update it once when the Budget changes and the whole app
  follows. Figures are estimates for FY {RULES['fy']} and vary by HSN/SAC code, state and
  your actual books — confirm with a chartered accountant or your GST Seva Kendra before
  registering. Nothing here is investment advice.
</div>
""", unsafe_allow_html=True)
