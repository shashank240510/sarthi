"""
Sarthi — presentation layer
===========================
Everything visual lives here so ``app.py`` stays readable.

Three kinds of thing:
  * ``CSS``            — one stylesheet injected into the Streamlit page
  * ``orb`` / ``fx``   — small iframe components (a WebGL-free 3-D canvas, and a
                         script that adds cursor, scroll-progress and reveal
                         animations to the parent document)
  * ``card`` helpers   — pure functions returning HTML strings

Note on Streamlit: ``st.markdown(unsafe_allow_html=True)`` strips ``<script>``
tags, so all motion in the main document is CSS-driven or injected through the
``fx()`` iframe. That is deliberate — if the iframe trick ever breaks, the page
still animates.
"""

from __future__ import annotations

import html as _html
from typing import Any, Dict, List

import streamlit as st

from rules_engine import fmt, pct


def _embed(html: str, height: int) -> None:
    """Embed a self-contained HTML fragment in an iframe.

    Streamlit 1.6x deprecates ``st.components.v1.html`` in favour of ``st.iframe``;
    older releases only have the former. Prefer the new one when it exists so the
    app stops logging a deprecation warning on every rerun.
    """
    if hasattr(st, "iframe"):
        st.iframe(html, height=max(1, height))               # st.iframe rejects height=0
    else:                                                    # Streamlit < 1.60
        import streamlit.components.v1 as components
        components.html(html, height=height, scrolling=False)

# ══════════════════════════════════════════════════════════════════════════════
# 1. STYLESHEET
# ══════════════════════════════════════════════════════════════════════════════
CSS = """
<style>
:root{
  --void:#04050c; --deep:#080a15; --panel:#0e1120; --panel2:#141830;
  --line:rgba(140,150,220,.14); --line2:rgba(140,150,220,.30);
  --ink:#eef1ff; --ink2:#aab2d8; --ink3:#6e769e;
  --volt:#7c5cff; --volt2:#a78bfa; --cyan:#22d3ee; --pink:#f472b6;
  --bolt:#ffd93d; --money:#34d399; --danger:#fb7185; --warn:#fbbf24;
  --r:18px; --r-lg:26px;
  --ease:cubic-bezier(.22,1,.36,1);
}

/* ── page shell ─────────────────────────────────────────────────────────── */
.stApp{
  background:
    radial-gradient(1100px 620px at 12% -8%, rgba(124,92,255,.20), transparent 60%),
    radial-gradient(900px 560px at 92% 6%, rgba(34,211,238,.15), transparent 62%),
    radial-gradient(800px 620px at 50% 108%, rgba(244,114,182,.11), transparent 60%),
    var(--void);
  background-attachment:fixed;
}
.stApp::before{
  content:''; position:fixed; inset:0; z-index:0; pointer-events:none; opacity:.5;
  background-image:
    linear-gradient(rgba(124,92,255,.055) 1px,transparent 1px),
    linear-gradient(90deg,rgba(124,92,255,.055) 1px,transparent 1px);
  background-size:62px 62px;
  -webkit-mask-image:radial-gradient(ellipse 90% 55% at 50% 0%,#000 15%,transparent 75%);
  mask-image:radial-gradient(ellipse 90% 55% at 50% 0%,#000 15%,transparent 75%);
}
[data-testid="stAppViewContainer"]>.main{position:relative;z-index:1}
[data-testid="stHeader"]{background:transparent}
[data-testid="stToolbar"]{right:8px}
footer,#MainMenu{visibility:hidden}
.block-container{padding-top:2.2rem;padding-bottom:5rem;max-width:1180px}

html,body,[class*="css"]{
  font-family:'Plus Jakarta Sans',ui-sans-serif,-apple-system,'Segoe UI',Roboto,sans-serif;
}
::selection{background:rgba(124,92,255,.4);color:#fff}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-track{background:var(--void)}
::-webkit-scrollbar-thumb{background:linear-gradient(var(--volt),var(--cyan));border-radius:99px;border:3px solid var(--void)}

/* ── keyframes ──────────────────────────────────────────────────────────── */
@keyframes rise{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes slideGrad{to{background-position:220% center}}
@keyframes blip{0%,100%{opacity:.35;transform:scale(.8)}50%{opacity:1;transform:scale(1.35)}}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}
@keyframes shimmer{to{background-position:200% center}}
@keyframes ripple{0%{transform:scale(.9);opacity:.75}100%{transform:scale(1.6);opacity:0}}
@keyframes popIn{0%{opacity:0;transform:translateY(34px) scale(.94)}100%{opacity:1;transform:none}}

.rise{animation:rise .85s var(--ease) both}
.d1{animation-delay:.06s}.d2{animation-delay:.14s}.d3{animation-delay:.22s}
.d4{animation-delay:.30s}.d5{animation-delay:.38s}.d6{animation-delay:.46s}

/* ── typography ─────────────────────────────────────────────────────────── */
.grad{
  background:linear-gradient(115deg,var(--volt) 0%,var(--cyan) 46%,var(--pink) 100%);
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;
  background-size:220% auto;animation:slideGrad 7s linear infinite;
}
.eyebrow{
  display:inline-flex;align-items:center;gap:9px;font-size:11px;font-weight:700;
  letter-spacing:.2em;text-transform:uppercase;color:var(--cyan);padding:7px 15px;
  border-radius:99px;border:1px solid rgba(34,211,238,.3);background:rgba(34,211,238,.07);
  margin-bottom:16px;
}
.eyebrow i{width:6px;height:6px;border-radius:50%;background:var(--cyan);
  box-shadow:0 0 10px var(--cyan);animation:blip 1.6s ease-in-out infinite}
h1.hero{font-size:clamp(38px,6.6vw,78px);font-weight:800;letter-spacing:-.05em;
  line-height:.96;margin:0 0 14px;color:var(--ink)}
.lede{font-size:clamp(15px,1.7vw,19px);color:var(--ink2);max-width:600px;line-height:1.68}
h2.sec{font-size:clamp(24px,3.6vw,40px);font-weight:800;letter-spacing:-.035em;
  line-height:1.1;margin:0 0 10px;color:var(--ink)}
p.sec{color:var(--ink2);font-size:15px;max-width:760px;margin:0 0 18px;line-height:1.7}
.k{font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--ink3);font-weight:700}

/* ── trust pills ────────────────────────────────────────────────────────── */
.trust{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}
.trust b{font-size:11.5px;font-weight:600;color:var(--ink2);padding:7px 13px;
  border-radius:99px;border:1px solid var(--line);background:rgba(255,255,255,.03)}
.trust b em{color:var(--money);font-style:normal;font-weight:800}

/* ── glass surfaces ─────────────────────────────────────────────────────── */
.glass{
  background:linear-gradient(160deg,rgba(20,24,48,.86),rgba(10,12,24,.76));
  border:1px solid var(--line);border-radius:var(--r-lg);padding:24px;position:relative;
  overflow:hidden;box-shadow:0 26px 80px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.05);
}
.glass::before{content:'';position:absolute;top:0;left:0;right:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(124,92,255,.9),rgba(34,211,238,.9),transparent)}

/* ── verdict ────────────────────────────────────────────────────────────── */
.verdict{padding:30px 32px;border-radius:30px;position:relative;overflow:hidden;
  border:1px solid var(--line2);margin-bottom:22px;animation:popIn .8s var(--ease) both}
.verdict.good{background:linear-gradient(135deg,rgba(52,211,153,.17),rgba(34,211,238,.06))}
.verdict.warn{background:linear-gradient(135deg,rgba(251,191,36,.17),rgba(244,114,182,.06))}
.verdict h3{font-size:clamp(20px,3.1vw,31px);font-weight:800;letter-spacing:-.03em;
  line-height:1.16;margin:0 0 9px;color:var(--ink)}
.verdict p{color:#d3daf0;font-size:15px;margin:0;max-width:860px;line-height:1.66}
.verdict .orbit{position:absolute;right:-50px;top:-50px;width:230px;height:230px;border-radius:50%;
  background:radial-gradient(circle,rgba(255,255,255,.09),transparent 70%);animation:floaty 7s ease-in-out infinite}

/* ── stat tiles ─────────────────────────────────────────────────────────── */
.stat{
  padding:22px;border-radius:var(--r-lg);height:100%;position:relative;overflow:hidden;
  background:linear-gradient(160deg,rgba(20,24,48,.82),rgba(10,12,24,.72));
  border:1px solid var(--line);transition:transform .45s var(--ease),box-shadow .45s,border-color .45s;
  animation:rise .8s var(--ease) both;
}
.stat:hover{transform:translateY(-7px);border-color:var(--line2);box-shadow:0 26px 66px rgba(0,0,0,.55)}
.stat .v{font-size:clamp(25px,3.4vw,37px);font-weight:800;letter-spacing:-.04em;
  line-height:1.05;margin-top:9px;font-variant-numeric:tabular-nums}
.stat .n{font-size:12.5px;color:var(--ink2);margin-top:8px;line-height:1.5}
.stat.money .v{color:var(--money);text-shadow:0 0 32px rgba(52,211,153,.45)}
.stat.volt  .v{color:var(--volt2);text-shadow:0 0 32px rgba(124,92,255,.45)}
.stat.cy    .v{color:var(--cyan); text-shadow:0 0 32px rgba(34,211,238,.45)}
.stat.bolt  .v{color:var(--bolt); text-shadow:0 0 32px rgba(255,217,61,.45)}
.stat .spark{position:absolute;right:-30px;bottom:-30px;width:130px;height:130px;border-radius:50%;
  background:radial-gradient(circle,rgba(124,92,255,.16),transparent 70%)}

/* ── scheme / info cards ────────────────────────────────────────────────── */
.card{
  padding:20px;border-radius:var(--r-lg);height:100%;position:relative;overflow:hidden;
  background:linear-gradient(160deg,rgba(20,24,48,.8),rgba(10,12,24,.7));
  border:1px solid var(--line);transition:transform .45s var(--ease),box-shadow .45s,border-color .45s;
  animation:rise .8s var(--ease) both;
}
.card:hover{transform:translateY(-6px);border-color:var(--line2);box-shadow:0 26px 66px rgba(0,0,0,.55)}
.card .top{display:flex;align-items:flex-start;gap:12px;margin-bottom:10px;padding-right:74px}
.card .em{font-size:25px;line-height:1;flex:0 0 auto;filter:drop-shadow(0 0 11px rgba(124,92,255,.6))}
.card h4{font-size:15px;font-weight:700;letter-spacing:-.015em;line-height:1.34;margin:0;color:var(--ink)}
.card .what{font-size:13px;color:var(--ink2);line-height:1.55;margin:0 0 10px}
.card .amt{font-size:19px;font-weight:800;letter-spacing:-.03em;color:var(--money);
  margin:6px 0 10px;font-variant-numeric:tabular-nums}
.card .body{font-size:13px;color:var(--ink2);line-height:1.62;margin:0}
.card .note{font-size:12.5px;color:var(--cyan);margin-top:10px;line-height:1.5}
.card .meta{display:flex;flex-wrap:wrap;gap:6px;margin-top:13px;padding-top:12px;border-top:1px solid var(--line)}
.card .meta span{font-size:10.5px;color:var(--ink3);padding:3px 9px;border-radius:99px;
  border:1px solid var(--line);white-space:nowrap;max-width:100%;overflow:hidden;
  text-overflow:ellipsis}
.card .meta span.where{white-space:normal;flex:1 1 100%;line-height:1.45}
.card.dim{opacity:.62}.card.dim:hover{opacity:1}
.pill{position:absolute;top:17px;right:17px;font-size:9.5px;font-weight:800;letter-spacing:.09em;
  text-transform:uppercase;padding:4px 10px;border-radius:99px}
.pill.yes{background:rgba(52,211,153,.16);color:var(--money);border:1px solid rgba(52,211,153,.35)}
.pill.may{background:rgba(251,191,36,.16);color:var(--warn); border:1px solid rgba(251,191,36,.35)}
.pill.no {background:rgba(255,255,255,.05);color:var(--ink3);border:1px solid var(--line)}

/* ── bars ───────────────────────────────────────────────────────────────── */
.vsrow{padding:18px;border-radius:var(--r);background:rgba(10,12,24,.6);
  border:1px solid var(--line);margin-bottom:12px;animation:rise .8s var(--ease) both}
.vsrow .lab{display:flex;justify-content:space-between;align-items:baseline;gap:12px;
  font-size:13.5px;color:var(--ink2);margin-bottom:9px}
.vsrow .lab b{font-size:17px;font-weight:800;color:var(--ink);font-variant-numeric:tabular-nums;white-space:nowrap}
.track{height:11px;border-radius:99px;background:rgba(255,255,255,.055);overflow:hidden}
.track i{display:block;height:100%;border-radius:99px;animation:grow 1.5s var(--ease) both}
@keyframes grow{from{width:0 !important}}
.track i.bad {background:linear-gradient(90deg,var(--danger),#f59e0b);box-shadow:0 0 20px rgba(251,113,133,.5)}
.track i.good{background:linear-gradient(90deg,var(--money),var(--cyan));box-shadow:0 0 20px rgba(52,211,153,.5)}
.track i.volt{background:linear-gradient(90deg,var(--volt),var(--cyan));box-shadow:0 0 20px rgba(124,92,255,.5)}

/* ── strips ─────────────────────────────────────────────────────────────── */
.strip{padding:17px 20px;border-radius:var(--r);font-size:14px;line-height:1.68;color:#cfe0ff;
  background:linear-gradient(135deg,rgba(124,92,255,.14),rgba(34,211,238,.06));
  border:1px solid rgba(124,92,255,.3);margin:14px 0;animation:rise .8s var(--ease) both}
.strip b{color:#fff}
.strip.gold{background:linear-gradient(135deg,rgba(255,217,61,.13),rgba(244,114,182,.05));
  border-color:rgba(255,217,61,.3);color:#f7ebc6}
.strip.mint{background:linear-gradient(135deg,rgba(52,211,153,.14),rgba(34,211,238,.05));
  border-color:rgba(52,211,153,.3);color:#c8f3e2}

/* ── timeline ───────────────────────────────────────────────────────────── */
.tl{position:relative;padding-left:34px;margin-top:6px}
.tl::before{content:'';position:absolute;left:11px;top:8px;bottom:8px;width:2px;
  background:linear-gradient(var(--volt),var(--cyan),var(--pink))}
.tl .node{position:relative;padding-bottom:26px;animation:rise .8s var(--ease) both}
.tl .node::before{content:'';position:absolute;left:-29px;top:6px;width:13px;height:13px;
  border-radius:50%;background:var(--panel);border:2px solid var(--cyan);box-shadow:0 0 14px var(--cyan)}
.tl .yr{font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--cyan);
  font-weight:700;margin-bottom:4px}
.tl h5{font-size:15.5px;font-weight:700;margin:0 0 4px;letter-spacing:-.02em;color:var(--ink)}
.tl p{font-size:13.5px;color:var(--ink2);line-height:1.6;margin:0}

/* ── tables ─────────────────────────────────────────────────────────────── */
table.t{width:100%;border-collapse:collapse;font-size:13.5px}
table.t th{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink3);
  font-weight:700;text-align:left;padding:10px 11px;border-bottom:1px solid var(--line2)}
table.t td{padding:11px;border-bottom:1px solid var(--line);color:var(--ink2)}
table.t td:first-child{color:var(--ink);font-weight:600}
table.t .num{text-align:right;font-variant-numeric:tabular-nums}
table.t tr:hover td{background:rgba(124,92,255,.055)}
table.t tr.tot td{font-weight:800;color:var(--ink);font-size:14.5px;border-bottom:none;padding-top:14px}
.ok{color:var(--money);font-weight:700}
.no{color:var(--ink3)}
.hot{color:var(--warn);font-weight:700}

/* ── ladder rows ────────────────────────────────────────────────────────── */
.rung{display:flex;align-items:center;gap:15px;padding:15px 17px;border-radius:var(--r);
  background:rgba(10,12,24,.6);border:1px solid var(--line);margin-bottom:10px;
  transition:transform .4s var(--ease),border-color .4s;animation:rise .8s var(--ease) both}
.rung:hover{transform:translateX(6px);border-color:var(--line2)}
.rung .n{width:34px;height:34px;border-radius:12px;flex:0 0 auto;display:grid;place-items:center;
  font-weight:800;font-size:14px;color:#05060d;background:linear-gradient(135deg,var(--volt),var(--cyan))}
.rung .mid{flex:1;min-width:0}
.rung .mid b{font-size:14.5px;font-weight:700;color:var(--ink);display:block;letter-spacing:-.015em}
.rung .mid span{font-size:12.5px;color:var(--ink2);line-height:1.5}
.rung .amt{text-align:right;flex:0 0 auto}
.rung .amt b{font-size:17px;font-weight:800;color:var(--money);font-variant-numeric:tabular-nums;display:block}
.rung .amt span{font-size:10.5px;color:var(--ink3);letter-spacing:.08em;text-transform:uppercase}

/* ── streamlit widget polish ────────────────────────────────────────────── */
.stButton>button{
  font-weight:700 !important;border:none !important;border-radius:16px !important;
  padding:.72rem 1.5rem !important;color:#05060d !important;
  background:linear-gradient(120deg,var(--volt),var(--cyan) 58%,var(--pink)) !important;
  background-size:200% auto !important;box-shadow:0 12px 36px rgba(124,92,255,.4) !important;
  transition:transform .3s var(--ease),box-shadow .3s,background-position .6s !important;
}
.stButton>button:hover{
  background-position:100% center !important;transform:translateY(-3px) scale(1.015) !important;
  box-shadow:0 18px 50px rgba(124,92,255,.6) !important;color:#05060d !important;
}
.stButton>button:active{transform:translateY(-1px) !important}
.stButton>button[kind="secondary"]{
  background:rgba(255,255,255,.04) !important;color:var(--ink2) !important;
  border:1px solid var(--line2) !important;box-shadow:none !important;font-weight:600 !important;
}
.stButton>button[kind="secondary"]:hover{
  color:var(--ink) !important;border-color:var(--volt) !important;
  background:rgba(124,92,255,.12) !important;
}
.stTextArea textarea,.stTextInput input{
  background:rgba(4,5,12,.62) !important;border:1px solid var(--line) !important;
  border-radius:16px !important;color:var(--ink) !important;font-size:15.5px !important;
  line-height:1.6 !important;padding:14px 16px !important;
}
.stTextArea textarea:focus,.stTextInput input:focus{
  border-color:rgba(124,92,255,.75) !important;box-shadow:0 0 0 4px rgba(124,92,255,.12) !important;
}
.stSelectbox div[data-baseweb="select"]>div,.stNumberInput input{
  background:rgba(4,5,12,.62) !important;border-color:var(--line) !important;
  border-radius:13px !important;color:var(--ink) !important;
}
[data-testid="stSlider"] [role="slider"]{box-shadow:0 0 14px rgba(124,92,255,.8) !important}

/* tabs */
.stTabs [data-baseweb="tab-list"]{
  gap:8px;background:transparent;border-bottom:1px solid var(--line);padding-bottom:2px;
}
.stTabs [data-baseweb="tab"]{
  height:auto;padding:12px 20px;border-radius:14px 14px 0 0;background:rgba(255,255,255,.028);
  border:1px solid var(--line);border-bottom:none;color:var(--ink2);font-weight:650;font-size:14px;
  transition:.3s var(--ease);
}
.stTabs [data-baseweb="tab"]:hover{color:var(--ink);background:rgba(124,92,255,.13);transform:translateY(-2px)}
.stTabs [aria-selected="true"]{
  background:linear-gradient(135deg,rgba(124,92,255,.28),rgba(34,211,238,.18)) !important;
  color:#fff !important;border-color:var(--line2) !important;
}
.stTabs [data-baseweb="tab-highlight"]{background:linear-gradient(90deg,var(--volt),var(--cyan)) !important;height:3px}

/* expander */
[data-testid="stExpander"]{border:1px solid var(--line) !important;border-radius:var(--r) !important;
  background:rgba(10,12,24,.55) !important;overflow:hidden}
[data-testid="stExpander"] summary{font-weight:650 !important;color:var(--ink2) !important}
[data-testid="stExpander"] summary:hover{color:var(--ink) !important}

/* metric, alerts, chat */
[data-testid="stMetric"]{background:rgba(10,12,24,.6);border:1px solid var(--line);
  border-radius:var(--r);padding:16px 18px}
[data-testid="stMetricValue"]{font-size:26px !important;font-weight:800 !important;letter-spacing:-.03em}
[data-testid="stChatMessage"]{background:rgba(10,12,24,.6);border:1px solid var(--line);
  border-radius:var(--r);animation:rise .5s var(--ease) both}
.stAlert{border-radius:var(--r) !important;border:1px solid var(--line) !important}
hr{border-color:var(--line) !important;margin:1.8rem 0 !important}
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,rgba(14,17,32,.96),rgba(6,8,17,.98));
  border-right:1px solid var(--line);
}
[data-testid="stSidebar"] .stMarkdown{color:var(--ink2)}
div[data-testid="stVerticalBlock"]>div:has(>.stButton){margin-bottom:0}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# 2. THE 3-D SARTHI ORB  (canvas 2-D + hand-rolled perspective projection)
# ══════════════════════════════════════════════════════════════════════════════
_ORB = """
<!DOCTYPE html><html><head><meta charset="utf-8"><style>
  html,body{margin:0;padding:0;background:transparent;overflow:hidden}
  #c{display:block;width:100%%;height:100%%;cursor:grab}
  #c:active{cursor:grabbing}
  #cap{position:absolute;left:0;right:0;bottom:6px;text-align:center;font:600 10px/1
       'Plus Jakarta Sans',system-ui,sans-serif;letter-spacing:.3em;text-transform:uppercase;
       color:#6e769e;pointer-events:none}
</style></head><body>
<canvas id="c"></canvas><div id="cap">%(caption)s</div>
<script>
(function(){
  const cv=document.getElementById('c'), ctx=cv.getContext('2d');
  const MODE="%(mode)s";                      // idle | think | happy
  const PAL={idle:['#7c5cff','#22d3ee'],think:['#ffd93d','#f472b6'],happy:['#34d399','#22d3ee']}[MODE]
            ||['#7c5cff','#22d3ee'];
  let W=0,H=0,DPR=Math.min(window.devicePixelRatio||1,2);

  function size(){
    W=cv.clientWidth; H=cv.clientHeight;
    cv.width=W*DPR; cv.height=H*DPR; ctx.setTransform(DPR,0,0,DPR,0,0);
  }
  size(); addEventListener('resize',size);

  // ── points on a Fibonacci sphere ────────────────────────────────────────
  const N=%(points)d, P=[];
  const GA=Math.PI*(3-Math.sqrt(5));
  for(let i=0;i<N;i++){
    const y=1-(i/(N-1))*2, rr=Math.sqrt(Math.max(0,1-y*y)), th=GA*i;
    P.push({x:Math.cos(th)*rr, y:y, z:Math.sin(th)*rr, s:0.5+Math.random()*0.9,
            ph:Math.random()*Math.PI*2});
  }
  // a loose halo of orbiting motes
  const M=[]; for(let i=0;i<%(motes)d;i++){
    M.push({a:Math.random()*Math.PI*2, r:1.25+Math.random()*0.55,
            y:(Math.random()-0.5)*1.5, sp:(0.002+Math.random()*0.005)*(Math.random()<.5?-1:1),
            s:0.6+Math.random()*1.1});
  }

  let rx=-0.25, ry=0, vrx=0, vry=0.0035, t=0;
  let mx=0, my=0, tmx=0, tmy=0, drag=false, lx=0, ly=0;

  cv.addEventListener('pointermove',e=>{
    const b=cv.getBoundingClientRect();
    tmx=((e.clientX-b.left)/b.width-0.5)*2; tmy=((e.clientY-b.top)/b.height-0.5)*2;
    if(drag){ vry+=(e.clientX-lx)*0.00022; vrx+=(e.clientY-ly)*0.00022; lx=e.clientX; ly=e.clientY; }
  });
  cv.addEventListener('pointerdown',e=>{drag=true;lx=e.clientX;ly=e.clientY;cv.setPointerCapture(e.pointerId)});
  cv.addEventListener('pointerup',  e=>{drag=false});
  cv.addEventListener('pointerleave',()=>{drag=false;tmx=0;tmy=0});

  // ── lightning arcs between nearby surface points ────────────────────────
  let bolts=[];
  function spawnBolt(){
    const a=P[(Math.random()*N)|0], b=P[(Math.random()*N)|0];
    bolts.push({a:a,b:b,life:1,seed:Math.random()*1000});
  }
  const BOLT_RATE = MODE==='think' ? 0.30 : (MODE==='happy' ? 0.10 : 0.045);

  function proj(p,R,cx,cy){
    // rotate around X then Y, then perspective-divide
    const cosx=Math.cos(rx),sinx=Math.sin(rx),cosy=Math.cos(ry),siny=Math.sin(ry);
    let y1=p.y*cosx - p.z*sinx, z1=p.y*sinx + p.z*cosx;
    let x2=p.x*cosy + z1*siny,  z2=-p.x*siny + z1*cosy;
    // clamp the divide: halo motes can sit past z=-1.9, which would flip `per`
    // negative and hand a negative radius to arc()
    const per=1.9/Math.max(0.4, 1.9+z2);
    return {x:cx+x2*R*per, y:cy+y1*R*per, z:z2, per:per};
  }

  function frame(){
    t+=0.016;
    ctx.clearRect(0,0,W,H);
    const cx=W/2, cy=H/2, R=Math.min(W,H)*0.31;

    mx+=(tmx-mx)*0.06; my+=(tmy-my)*0.06;
    ry+=vry + mx*0.006; rx+=vrx*0.5 + my*0.004;
    vrx*=0.94; vry=vry*0.94 + (MODE==='think'?0.0095:0.0033)*0.06;
    rx=Math.max(-1.1,Math.min(1.1,rx));

    // ── core glow ──
    const pulse = MODE==='think' ? (1+0.12*Math.sin(t*7)) : (1+0.05*Math.sin(t*1.9));
    const g=ctx.createRadialGradient(cx-R*0.18,cy-R*0.22,R*0.05,cx,cy,R*1.5*pulse);
    g.addColorStop(0,   PAL[1]+'cc');
    g.addColorStop(0.18,PAL[0]+'88');
    g.addColorStop(0.45,PAL[0]+'22');
    g.addColorStop(1,   'rgba(0,0,0,0)');
    ctx.globalCompositeOperation='lighter';
    ctx.fillStyle=g; ctx.beginPath(); ctx.arc(cx,cy,Math.max(1,R*1.55*pulse),0,7); ctx.fill();

    // ── halo motes ──
    for(const m of M){
      m.a+=m.sp;
      const p={x:Math.cos(m.a)*m.r, y:m.y, z:Math.sin(m.a)*m.r};
      const q=proj(p,R,cx,cy);
      const al=0.16+0.34*q.per;
      ctx.fillStyle=(q.z>0?PAL[1]:PAL[0])+Math.round(al*255).toString(16).padStart(2,'0');
      ctx.beginPath(); ctx.arc(q.x,q.y,Math.max(.3,m.s*q.per*1.5),0,7); ctx.fill();
    }

    // ── the sphere itself, depth sorted ──
    const pts=[];
    for(const p of P){
      const wob = MODE==='think' ? 1+0.075*Math.sin(t*6+p.ph*3) : 1+0.022*Math.sin(t*1.6+p.ph);
      const q=proj({x:p.x*wob,y:p.y*wob,z:p.z*wob},R,cx,cy);
      q.s=p.s; pts.push(q);
    }
    pts.sort((a,b)=>a.z-b.z);
    for(const q of pts){
      const depth=(q.z+1)/2;                       // 0 far → 1 near
      const al=0.10+depth*0.78;
      const rad=q.s*(0.5+depth*1.75)*q.per;
      const mix=depth>0.5?PAL[1]:PAL[0];
      ctx.fillStyle=mix+Math.round(al*255).toString(16).padStart(2,'0');
      ctx.beginPath(); ctx.arc(q.x,q.y,Math.max(.3,rad),0,7); ctx.fill();
    }

    // ── lightning ──
    if(Math.random()<BOLT_RATE) spawnBolt();
    ctx.lineCap='round';
    bolts=bolts.filter(b=>b.life>0);
    for(const b of bolts){
      b.life-=0.055;
      const A=proj(b.a,R,cx,cy), B=proj(b.b,R,cx,cy);
      ctx.strokeStyle='rgba(255,255,255,'+(b.life*0.55).toFixed(3)+')';
      ctx.lineWidth=1.15;
      ctx.beginPath(); ctx.moveTo(A.x,A.y);
      const STEP=5;
      for(let i=1;i<=STEP;i++){
        const f=i/STEP, jx=(Math.sin(b.seed+i*2.7)*10)*(1-Math.abs(f-0.5)*2);
        const jy=(Math.cos(b.seed+i*1.9)*10)*(1-Math.abs(f-0.5)*2);
        ctx.lineTo(A.x+(B.x-A.x)*f+jx, A.y+(B.y-A.y)*f+jy);
      }
      ctx.stroke();
    }

    // ── equator ring ──
    ctx.globalCompositeOperation='source-over';
    ctx.strokeStyle='rgba(140,150,220,0.13)'; ctx.lineWidth=1;
    ctx.beginPath(); ctx.ellipse(cx,cy,R*1.24,R*1.24*Math.abs(Math.sin(rx))*0.55+3,0,0,7); ctx.stroke();

    requestAnimationFrame(frame);
  }
  frame();
})();
</script></body></html>
"""


def orb(mode: str = "idle", height: int = 330, caption: str = "sarthi · listening",
        points: int = 620, motes: int = 90) -> None:
    """Render the 3-D Sarthi orb. mode = idle | think | happy."""
    _embed(_ORB % {"mode": mode, "caption": _html.escape(caption),
                   "points": points, "motes": motes}, height)


# ══════════════════════════════════════════════════════════════════════════════
# 3. PARENT-DOCUMENT EFFECTS  (cursor, scroll progress, reveal-on-scroll, tilt)
# ══════════════════════════════════════════════════════════════════════════════
_FX = """
<script>
(function(){
  try{
    var D = window.parent.document, W = window.parent;
    if(W.__sarthiFX) return;            // idempotent across Streamlit reruns
    W.__sarthiFX = true;

    /* --- scroll progress bar --- */
    var bar = D.createElement('div');
    bar.style.cssText='position:fixed;top:0;left:0;height:3px;width:0;z-index:99999;'+
      'background:linear-gradient(90deg,#7c5cff,#22d3ee,#ffd93d);'+
      'box-shadow:0 0 16px rgba(124,92,255,.9);pointer-events:none;transition:width .08s linear';
    D.body.appendChild(bar);

    /* --- glow cursor --- */
    var dot = D.createElement('div'), ring = D.createElement('div');
    dot.style.cssText='position:fixed;top:0;left:0;width:7px;height:7px;border-radius:50%;'+
      'background:#22d3ee;box-shadow:0 0 14px #22d3ee,0 0 30px #22d3ee;pointer-events:none;'+
      'z-index:99998;transform:translate(-50%,-50%);mix-blend-mode:screen';
    ring.style.cssText='position:fixed;top:0;left:0;width:34px;height:34px;border-radius:50%;'+
      'border:1.5px solid rgba(124,92,255,.65);pointer-events:none;z-index:99998;'+
      'transform:translate(-50%,-50%);transition:width .3s,height .3s,border-color .3s,background .3s;'+
      'mix-blend-mode:screen';
    if(W.matchMedia && W.matchMedia('(hover:hover)').matches){
      D.body.appendChild(dot); D.body.appendChild(ring);
    }
    var tx=0,ty=0,rxp=0,ryp=0;
    D.addEventListener('mousemove',function(e){
      tx=e.clientX; ty=e.clientY;
      dot.style.left=tx+'px'; dot.style.top=ty+'px';
      var el=e.target;
      var hot = el && el.closest && el.closest('button,a,[role="tab"],summary,input,textarea');
      if(hot){ ring.style.width='58px'; ring.style.height='58px';
               ring.style.borderColor='#ffd93d'; ring.style.background='rgba(255,217,61,.08)'; }
      else   { ring.style.width='34px'; ring.style.height='34px';
               ring.style.borderColor='rgba(124,92,255,.65)'; ring.style.background='transparent'; }
    },{passive:true});
    (function loop(){
      rxp+=(tx-rxp)*0.16; ryp+=(ty-ryp)*0.16;
      ring.style.left=rxp+'px'; ring.style.top=ryp+'px';
      W.requestAnimationFrame(loop);
    })();

    /* --- scroll progress + reveal on scroll --- */
    function onScroll(){
      var h = D.documentElement.scrollHeight - W.innerHeight;
      bar.style.width = (h>0 ? (W.scrollY/h)*100 : 0) + '%';
    }
    W.addEventListener('scroll', onScroll, {passive:true}); onScroll();

    var io = new W.IntersectionObserver(function(es){
      es.forEach(function(e){
        if(e.isIntersecting){
          e.target.style.opacity='1';
          e.target.style.transform='none';
          io.unobserve(e.target);
        }
      });
    },{threshold:0.08, rootMargin:'0px 0px -40px 0px'});

    function arm(){
      D.querySelectorAll('.card,.stat,.vsrow,.rung,.tl .node,.strip').forEach(function(el){
        if(el.__armed) return; el.__armed=true;
        var r = el.getBoundingClientRect();
        if(r.top < W.innerHeight) return;                    /* already visible */
        el.style.opacity='0';
        el.style.transform='translateY(34px)';
        el.style.transition='opacity .85s cubic-bezier(.22,1,.36,1),transform .85s cubic-bezier(.22,1,.36,1)';
        el.style.animation='none';
        io.observe(el);
      });
    }
    arm();
    new W.MutationObserver(function(){ W.requestAnimationFrame(arm); })
      .observe(D.body,{childList:true,subtree:true});

    /* --- pointer-follow sheen on cards --- */
    D.addEventListener('mousemove',function(e){
      var c = e.target && e.target.closest && e.target.closest('.card,.stat');
      if(!c) return;
      var b=c.getBoundingClientRect();
      c.style.setProperty('--mx',((e.clientX-b.left)/b.width*100)+'%');
      c.style.setProperty('--my',((e.clientY-b.top)/b.height*100)+'%');
    },{passive:true});
  }catch(err){ /* effects are optional — never break the app */ }
})();
</script>
"""


def fx() -> None:
    """Add cursor, scroll-progress and reveal animations to the parent page."""
    _embed(_FX, 0)


# ══════════════════════════════════════════════════════════════════════════════
# 4. HTML BUILDERS
# ══════════════════════════════════════════════════════════════════════════════
def esc(s: Any) -> str:
    return _html.escape(str(s))


def md_inline(s: str) -> str:
    """Escape, then honour the little markdown the language layer actually emits.

    Narration is injected as raw HTML so it can sit inside a styled strip, which
    means Streamlit's markdown renderer never sees it — without this, Gemini's
    **bold** arrives on screen as literal asterisks.
    """
    import re
    out = _html.escape(str(s or ""))
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out, flags=re.S)
    out = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", out, flags=re.S)
    out = re.sub(r"`(.+?)`", r"<code>\1</code>", out, flags=re.S)
    return out.replace("\n\n", "<br><br>").replace("\n", " ")


def hero_copy(headline_html: str, lede: str, pills: List[str]) -> str:
    pill_html = "".join(f"<b>{p}</b>" for p in pills)
    return f"""
    <div class="rise">
      <div class="eyebrow"><i></i>India · FY 2026–27 · live rules engine</div>
      <h1 class="hero">{headline_html}</h1>
      <p class="lede">{lede}</p>
      <div class="trust">{pill_html}</div>
    </div>
    """


def verdict(kind: str, title: str, body: str) -> str:
    return (f'<div class="verdict {kind}"><div class="orbit"></div>'
            f'<h3>{title}</h3><p>{body}</p></div>')


def stat(label: str, value: str, note: str, tone: str = "volt", delay: int = 0) -> str:
    return (f'<div class="stat {tone}" style="animation-delay:{delay}ms">'
            f'<div class="spark"></div><div class="k">{esc(label)}</div>'
            f'<div class="v">{value}</div><div class="n">{note}</div></div>')


def strip(body: str, tone: str = "") -> str:
    return f'<div class="strip {tone}">{body}</div>'


def scheme_card(s: Dict[str, Any], delay: int = 0) -> str:
    dim = " dim" if s["status"] == "no" else ""
    meta = "".join(f"<span>{esc(d)}</span>" for d in s.get("docs", [])[:4])
    note = f'<div class="note">{esc(s["note"])}</div>' if s.get("note") else ""
    return f"""
    <div class="card{dim}" style="animation-delay:{delay}ms">
      <div class="pill {s['status']}">{'available' if s['status']=='yes' else ('maybe' if s['status']=='may' else 'locked')}</div>
      <div class="top"><div class="em">{s['emoji']}</div><h4>{esc(s['name'])}</h4></div>
      <p class="what">{esc(s['what'])}</p>
      <div class="amt">{esc(s['amount'])}</div>
      <p class="body">{esc(s['why'])}</p>
      {note}
      <div class="meta"><span class="where">📍 {esc(s['where'])}</span>{meta}</div>
    </div>
    """


def bar(label: str, value: str, width_pct: float, tone: str = "volt",
        delay: int = 0) -> str:
    w = max(2.0, min(100.0, width_pct))
    return f"""
    <div class="vsrow" style="animation-delay:{delay}ms">
      <div class="lab"><span>{label}</span><b>{value}</b></div>
      <div class="track"><i class="{tone}" style="width:{w:.1f}%"></i></div>
    </div>
    """


def rung(n: int, title: str, note: str, amount: str, sub: str, delay: int = 0) -> str:
    return f"""
    <div class="rung" style="animation-delay:{delay}ms">
      <div class="n">{n}</div>
      <div class="mid"><b>{esc(title)}</b><span>{esc(note)}</span></div>
      <div class="amt"><b>{amount}</b><span>{esc(sub)}</span></div>
    </div>
    """


def timeline(nodes: List[Dict[str, str]]) -> str:
    body = "".join(
        f'<div class="node" style="animation-delay:{i*70}ms">'
        f'<div class="yr">{esc(n["when"])}</div><h5>{esc(n["title"])}</h5>'
        f'<p>{esc(n["body"])}</p></div>'
        for i, n in enumerate(nodes)
    )
    return f'<div class="tl">{body}</div>'


def section(title_html: str, sub: str) -> str:
    return f'<h2 class="sec rise">{title_html}</h2><p class="sec rise d1">{sub}</p>'
