# Sarthi 🧭

**Informal Economy Tax-Simplicity Advisor — India, FY 2026–27**

Describe a small business in plain words. Sarthi tells you which registrations
actually apply, what you would really owe, and what money formalising unlocks —
in rupees, before it shows you a single form.

> *Sarthi* — the charioteer. The one who knows the road, not the one who owns the chariot.

---

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

That is the whole setup. No API key, no database, no internet connection needed.

**Optional — turn on the Gemini language layer:**

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# then paste your key from https://aistudio.google.com/apikey
```

Gemini only changes the *wording*. Every rupee figure comes from the rules engine
either way, so the app is fully demoable with the key absent.

---

## The idea

Most tools aimed at the informal sector are built like enforcement: here are the
rules, here is what you owe, here is the penalty. That framing is exactly why
people stay informal.

Sarthi inverts it. The first number a person sees is usually **₹0** — because
under presumptive taxation a business below ₹12 lakh of deemed income genuinely
pays no income tax. The second is the **value of registering**, which for most
micro businesses is dominated by one thing: the gap between a moneylender at 36%
and a Mudra loan at 10.5%.

Three design decisions follow from that:

1. **Money before paperwork.** The benefits dashboard is computed before the
   compliance checklist is shown.
2. **Never hallucinate a threshold.** The LLM writes prose; a tested rules engine
   owns every number. See "Why the AI never does arithmetic" below.
3. **Show what is locked, not just what is open.** Seeing that e-commerce needs
   GST is more motivating than being told GST is mandatory.

---

## Architecture

```
app.py            Streamlit UI — hero, correction panel, five tabs
├── parser.py       plain text  → structured facts     (regex, offline, never raises)
├── rules_engine.py facts       → tax, thresholds, credit, 5-year projection
├── schemes.py      facts       → 24 government schemes, filtered to this person
├── investments.py  facts       → what to do with any surplus
├── ai.py           facts       → warm language via Gemini, with a full offline fallback
├── charts.py       data        → hand-rolled SVG, palette validated for this surface
└── ui.py           everything  → CSS, the 3-D orb, HTML builders
```

**`rules_engine.RULES` is the only place a number lives.** GST thresholds, slabs,
composition rates, MSME classes, Mudra tiers, PMEGP subsidy matrix, SVANidhi
tranches — all in one dict at the top of one file. When the Budget changes you
edit that table and the entire app, including the projections and the scheme
eligibility, follows.

### Why the AI never does arithmetic

The original prototype asked Gemini to return JSON containing `tax_owed`. That
design has two failure modes that will both bite you in a demo: the model
confidently invents a threshold, and `json.loads` throws on a malformed response
and takes down the page.

Here, the flow is reversed. The engine computes everything, and those figures are
passed *into* the prompt as established fact with an instruction never to alter
them. Gemini's only job is to say it warmly, in a register a shopkeeper would
use. If the call fails, times out, or there is no key, `ai.py` falls back to
rule-written prose built from the same numbers — so the app never shows an error
because an API was unreachable.

---

## What is in the four tabs

| Tab | What it computes |
|---|---|
| **See schemes** | All 24 schemes scored `available` / `maybe` / `locked` against turnover, state, category, trade and vendor status. Locked cards stay visible with the unlock condition. |
| **Benefits** | Value unlocked against cost, the moneylender-vs-Mudra comparison, the full gains and costs tables, and the GST pass-through explanation. |
| **Future planning** | A five-year projection at an adjustable growth rate — when GST starts to apply, when the first rupee of tax appears, when you outgrow the presumptive scheme. |
| **Investment advice** | An estimated real surplus and a priority ladder: protection, buffer, the business itself, pension, long-term, growth. Plus the correction that the new regime gives you no 80C deduction. |

A fifth tab, **Ask Sarthi**, answers follow-up questions using the same numbers.

---

## The numbers, and where they come from

Verified August 2026:

- **GST registration** — ₹40 lakh goods, ₹20 lakh services; half in special-category
  states; from the first rupee for interstate goods and marketplace sales
- **GST composition** — ₹1.5 crore goods / ₹50 lakh services; 1% trader and
  manufacturer, 5% restaurant, 6% other services
- **GST rate structure** — 0 / 5 / 18 / 40, the "GST 2.0" slabs effective 22 Sep 2025
- **Presumptive taxation** — Income-tax Act 2025 **section 58**, which consolidated
  the old 44AD / 44ADA / 44AE. ₹2 crore business (₹3 crore if cash receipts are
  ≤ 5%), ₹50 lakh professional (₹75 lakh on the same condition). 8% deemed profit
  on cash receipts, 6% on digital, 50% for professionals
- **Income tax** — new regime: nil to ₹4L, then 5/10/15/20/25/30%; **87A rebate of
  ₹60,000** up to ₹12 lakh; 4% cess; marginal relief just above the ceiling
- **MSME classification** — revised 1 Apr 2025: micro ≤ ₹2.5 cr investment and
  ₹10 cr turnover
- **Mudra** — Shishu ₹50k, Kishore ₹5L, Tarun ₹10L, Tarun Plus ₹20L
- **PM SVANidhi** — ₹15,000 → ₹25,000 → ₹50,000, 7% interest subsidy, ₹1,600/yr cashback
- **PMEGP** — 15% general/urban to 35% special/rural; ₹50L manufacturing, ₹20L service cap
- **PM Vishwakarma** — ₹15,000 toolkit, ₹1L then ₹2L at 5%
- **PMJJBY / PMSBY** — ₹436/yr and ₹20/yr, ₹2 lakh cover each

---

## Tests

```bash
pytest -q          # 62 tests
```

The suite exists because the two things most likely to break here fail *silently*:
tax arithmetic that is plausible but wrong, and a parser that reads the wrong
number without raising. So it covers:

- slab arithmetic cross-checked by hand at five income points, including the
  marginal-relief band just above ₹12 lakh, and a continuity check that one extra
  rupee of income never costs thousands in tax
- every GST and presumptive threshold probed on **both** sides
- all eight built-in examples asserted end to end
- currency formatting — a regression test for a real bug where ₹30 lakh rendered
  as "₹3 lakh"
- the parser against empty strings, gibberish and absurd inputs; it must never
  raise
- every scheme resolving for every example, the projection being monotonic and
  crossing each threshold exactly once, and the investment ladder never going
  negative

---

## Notes on the interface

- The **3-D Sarthi orb** is a point cloud on a Fibonacci sphere with hand-written
  perspective projection, depth sorting and lightning arcs, drawn on a 2-D canvas.
  No Three.js, no CDN — so it works offline and cannot fail to load. It has three
  states: `idle`, `think` (turbulent, more lightning), `happy`.
- **Scroll reveals, the glow cursor and the progress bar** are injected into the
  parent document from a zero-height iframe, because `st.markdown` strips
  `<script>`. If that injection ever fails, the CSS entrance animations still run —
  the page degrades, it does not break.
- **Charts** are hand-rolled SVG with native `<title>` tooltips. The palette was
  validated against this app's dark surface rather than chosen by eye: a single
  series at `#7c5cff` and a six-step ordinal violet ramp, with turnover and tax on
  separate charts because a dual axis would be a lie.
- **`.streamlit/config.toml`** carries the theme. Keep it in sync with the CSS
  variables at the top of `ui.py`; they are the same palette declared twice, once
  for Streamlit's own widgets and once for ours.

---

## Limitations, stated plainly

- Estimates only. Real GST depends on your HSN/SAC codes; real income tax depends
  on your other income and deductions.
- Professional tax, Shop & Establishment fees and state-level levies vary and are
  described rather than computed.
- Turnover from a daily figure assumes ~300 working days.
- The surplus estimate uses a typical operating margin by trade and assumes a
  household draws 65% of gross profit. Both are adjustable in the correction panel.
- Nothing here is financial or legal advice. Confirm with a chartered accountant
  or your GST Seva Kendra before registering.
