import random, os, sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
random.seed(77)
MONO = "'JetBrains Mono','Fira Code','SF Mono',Menlo,Consolas,monospace"
SANS = "'Segoe UI','SF Pro Display',Helvetica,Arial,sans-serif"

def w(name, s):
    open(os.path.join(OUT, name), "w").write(s)

# ---------------------------------------------------------------- HERO
W, H = 1200, 440
stars = "".join(
    f'<circle cx="{random.randint(0,W)}" cy="{random.randint(0,260)}" r="{random.choice([0.8,1,1.2,1.6])}" fill="#fff">'
    f'<animate attributeName="opacity" values="0.1;1;0.1" dur="{random.uniform(1.5,4):.1f}s" begin="{random.uniform(0,3):.1f}s" repeatCount="indefinite"/></circle>'
    for _ in range(70))
# shooting stars
shoot = "".join(
    f'<line x1="0" y1="0" x2="90" y2="0" stroke="url(#shoot)" stroke-width="2" stroke-linecap="round" opacity="0">'
    f'<animateTransform attributeName="transform" type="translate" values="{x},{y};{x+520},{y+260}" dur="1.4s" begin="{b}s;s{i}.end+{r}s" id="s{i}" fill="freeze"/>'
    f'<animate attributeName="opacity" values="0;1;0" dur="1.4s" begin="{b}s;s{i}.end+{r}s"/></line>'
    for i,(x,y,b,r) in enumerate([(100,-20,1,5),(600,-40,3.5,6),(300,10,6,7)]))
# synthwave grid
vp_x, horizon = 600, 300
vlines = "".join(f'<line x1="{vp_x}" y1="{horizon}" x2="{vp_x + k*160}" y2="{H}" />' for k in range(-12, 13))
hlines = "".join(f'<line x1="0" y1="{horizon + d}" x2="{W}" y2="{horizon + d}"/>' for d in [4, 10, 19, 32, 50, 75, 108, 150])
particles = "".join(
    f'<circle cx="{random.randint(0,W)}" cy="{H}" r="{random.uniform(1,2.5):.1f}" fill="{random.choice(["#00f0ff","#ff2bd6","#b026ff"])}">'
    f'<animate attributeName="cy" values="{H};{random.randint(120,260)}" dur="{random.uniform(4,9):.1f}s" begin="{random.uniform(0,6):.1f}s" repeatCount="indefinite"/>'
    f'<animate attributeName="opacity" values="0;1;0" dur="{random.uniform(4,9):.1f}s" begin="{random.uniform(0,6):.1f}s" repeatCount="indefinite"/></circle>'
    for _ in range(26))

hero = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#05010f"/><stop offset="0.6" stop-color="#140534"/><stop offset="1" stop-color="#2a0845"/>
  </linearGradient>
  <linearGradient id="sun" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#ffe66d"/><stop offset="0.45" stop-color="#ff6ec7"/><stop offset="1" stop-color="#7b2fff"/>
  </linearGradient>
  <linearGradient id="shoot" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>
  <linearGradient id="title" x1="0" x2="1" spreadMethod="reflect">
    <stop offset="0" stop-color="#00f0ff"/><stop offset="0.5" stop-color="#ff2bd6"/><stop offset="1" stop-color="#00f0ff"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="4s" repeatCount="indefinite"/>
  </linearGradient>
  <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient>
  <mask id="gridmask"><rect x="0" y="{horizon}" width="{W}" height="{H-horizon}" fill="url(#fade)"/></mask>
  <filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="blur"><feGaussianBlur stdDeviation="50"/></filter>
  <clipPath id="sunclip"><rect x="0" y="0" width="{W}" height="{horizon}"/></clipPath>
  <style>
    .t {{ font: 900 92px {SANS}; letter-spacing: 10px; text-anchor: middle; }}
    .g1 {{ fill:#00f0ff; mix-blend-mode:screen; animation: g1 2.8s infinite steps(1); }}
    .g2 {{ fill:#ff2bd6; mix-blend-mode:screen; animation: g2 2.8s infinite steps(1); }}
    @keyframes g1 {{ 0%,88%,100%{{transform:translate(0,0);opacity:0}} 89%{{transform:translate(-8px,2px);opacity:.9}} 92%{{transform:translate(6px,-3px);opacity:.9}} 95%{{transform:translate(-3px,0);opacity:.9}} }}
    @keyframes g2 {{ 0%,88%,100%{{transform:translate(0,0);opacity:0}} 89%{{transform:translate(7px,-2px);opacity:.9}} 92%{{transform:translate(-6px,3px);opacity:.9}} 95%{{transform:translate(4px,1px);opacity:.9}} }}
    .main {{ animation: jit 2.8s infinite steps(1); }}
    @keyframes jit {{ 0%,88%,100%{{transform:skewX(0)}} 90%{{transform:skewX(-12deg)}} 93%{{transform:skewX(8deg)}} }}
    .grid {{ stroke:#ff2bd6; stroke-width:1.4; }}
    .hl {{ animation: run 1.6s linear infinite; }}
    @keyframes run {{ from{{transform:translateY(0)}} to{{transform:translateY(8px)}} }}
    .sub {{ font: 600 22px {MONO}; fill:#cfe9ff; text-anchor:middle; letter-spacing:3px; }}
    .scan {{ animation: scan 5s linear infinite; }}
    @keyframes scan {{ from{{transform:translateY(-40px)}} to{{transform:translateY({H}px)}} }}
    .ring {{ transform-origin: 600px 230px; transform-box: view-box; }}
  </style>
</defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<g filter="url(#blur)" opacity="0.55">
  <circle r="160" fill="#7b2fff"><animate attributeName="cx" values="150;420;150" dur="14s" repeatCount="indefinite"/><animate attributeName="cy" values="120;220;120" dur="11s" repeatCount="indefinite"/></circle>
  <circle r="140" fill="#00b3ff"><animate attributeName="cx" values="1050;760;1050" dur="13s" repeatCount="indefinite"/><animate attributeName="cy" values="140;80;140" dur="9s" repeatCount="indefinite"/></circle>
  <circle r="120" fill="#ff2bd6"><animate attributeName="cx" values="600;800;450;600" dur="17s" repeatCount="indefinite"/><animate attributeName="cy" values="60;150;100;60" dur="12s" repeatCount="indefinite"/></circle>
</g>
{stars}
{shoot}
<!-- retro sun -->
<g clip-path="url(#sunclip)">
  <circle cx="600" cy="{horizon}" r="150" fill="url(#sun)" opacity="0.9" filter="url(#glow)">
    <animate attributeName="r" values="146;156;146" dur="4s" repeatCount="indefinite"/>
  </circle>
  {"".join(f'<rect x="420" y="{horizon-80+i*16}" width="360" height="{2+i*1.3:.1f}" fill="#140534"><animate attributeName="y" values="{horizon-80+i*16};{horizon-64+i*16}" dur="2s" repeatCount="indefinite"/></rect>' for i in range(6))}
</g>
<!-- grid floor -->
<rect x="0" y="{horizon}" width="{W}" height="{H-horizon}" fill="#0a0120"/>
<g mask="url(#gridmask)" class="grid" filter="url(#glow)">
  {vlines}
  <g class="hl">{hlines}</g>
</g>
<line x1="0" y1="{horizon}" x2="{W}" y2="{horizon}" stroke="#ff2bd6" stroke-width="2" filter="url(#glow)"/>
{particles}
<!-- orbit rings -->
<g opacity="0.55" fill="none" stroke-width="1.2">
  <g class="ring"><ellipse cx="600" cy="230" rx="470" ry="70" stroke="#00f0ff" stroke-dasharray="4 10"/>
    <animateTransform attributeName="transform" type="rotate" values="-6 600 230;6 600 230;-6 600 230" dur="10s" repeatCount="indefinite"/>
    <circle r="5" fill="#00f0ff" stroke="none" filter="url(#glow)"><animateMotion dur="9s" repeatCount="indefinite" path="M130,230 a470,70 0 1,0 940,0 a470,70 0 1,0 -940,0"/></circle>
  </g>
  <g class="ring"><ellipse cx="600" cy="230" rx="520" ry="95" stroke="#ff2bd6" stroke-dasharray="2 14"/>
    <animateTransform attributeName="transform" type="rotate" values="5 600 230;-5 600 230;5 600 230" dur="13s" repeatCount="indefinite"/>
    <circle r="4" fill="#ff2bd6" stroke="none" filter="url(#glow)"><animateMotion dur="12s" repeatCount="indefinite" path="M1120,230 a520,95 0 1,0 -1040,0 a520,95 0 1,0 1040,0"/></circle>
  </g>
</g>
<!-- title -->
<g class="main" style="transform-origin:600px 175px">
  <text class="t g1" x="600" y="200">NITIN JOSHI</text>
  <text class="t g2" x="600" y="200">NITIN JOSHI</text>
  <text class="t" x="600" y="200" fill="url(#title)" filter="url(#glow)">NITIN JOSHI</text>
</g>
<rect x="250" y="226" width="700" height="36" rx="18" fill="#05010f" fill-opacity="0.75" stroke="#00f0ff" stroke-opacity="0.5" opacity="0"><animate attributeName="opacity" values="0;1" begin="0.6s" dur="1.2s" fill="freeze"/></rect>
<text class="sub" x="600" y="251" opacity="0">
  &lt; builder · cloud &amp; devops · ml · web3 /&gt;
  <animate attributeName="opacity" values="0;1" begin="0.6s" dur="1.2s" fill="freeze"/>
</text>
<rect class="scan" x="0" y="0" width="{W}" height="40" fill="#ffffff" opacity="0.04"/>
</svg>'''
w("hero.svg", hero)

# ---------------------------------------------------------------- DIVIDER
div = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="40" viewBox="0 0 1200 40">
<defs><linearGradient id="d" x1="0" x2="1">
  <stop offset="0" stop-color="#00f0ff" stop-opacity="0"/><stop offset="0.3" stop-color="#00f0ff"/><stop offset="0.5" stop-color="#ff2bd6"/><stop offset="0.7" stop-color="#b026ff"/><stop offset="1" stop-color="#b026ff" stop-opacity="0"/>
</linearGradient>
<filter id="gl"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<path fill="none" stroke="url(#d)" stroke-width="3" filter="url(#gl)">
  <animate attributeName="d" dur="3s" repeatCount="indefinite"
   values="M0 20 Q150 0 300 20 T600 20 T900 20 T1200 20;M0 20 Q150 40 300 20 T600 20 T900 20 T1200 20;M0 20 Q150 0 300 20 T600 20 T900 20 T1200 20"/>
</path>
<circle r="5" fill="#fff" filter="url(#gl)"><animateMotion dur="3s" repeatCount="indefinite" path="M0 20 L1200 20"/></circle>
</svg>'''
w("divider.svg", div)

# ---------------------------------------------------------------- TERMINAL
lines = [
    ("$", "whoami"),
    (">", "Nitin Joshi — CS undergrad @ VIT Chennai, India"),
    ("$", "cat focus.txt"),
    (">", "Cloud · DevOps · Networking · Observability · ML · Web3"),
    ("$", "ls ~/projects"),
    (">", "LogLens  NetScope  PulseWatch  ProofChain  TradingIntel  CV-Analyzer"),
    ("$", "leetcode --stats"),
    (">", "201 solved  [127 easy · 59 medium · 15 hard]  contest 1483"),
    ("$", "echo $MOTTO"),
    (">", "ship it. break it. understand it. ship it better."),
]
TW, LH, CW = 900, 30, 9.0
TH = 70 + LH * len(lines) + 20
body, t = [], 0.6
for i, (p, txt) in enumerate(lines):
    y = 72 + i * LH
    full = (len(txt) + 2) * CW + 10
    if p == "$":
        n = len(txt)
        vals = ";".join(f"{(2+k)*CW+2:.0f}" for k in range(n + 1))
        dur = 0.06 * n + 0.1
        anim = f'<animate attributeName="width" values="{vals}" calcMode="discrete" begin="{t:.2f}s" dur="{dur:.2f}s" fill="freeze"/>'
        start_w = 0
        start_vis = f'<set attributeName="width" to="{2*CW+2:.0f}" begin="{t-0.25:.2f}s" fill="freeze"/>'
        t += dur + 0.35
        color, pc = "#e6f1ff", "#00f0ff"
    else:
        anim = f'<animate attributeName="width" values="0;{full:.0f}" begin="{t:.2f}s" dur="0.25s" fill="freeze"/>'
        start_vis = ""
        t += 0.55
        color, pc = "#ffb6f0" if i % 4 == 1 else "#b8ffcf", "#ff2bd6"
    body.append(
        f'<clipPath id="c{i}"><rect x="30" y="{y-22}" width="0" height="{LH}">{start_vis}{anim}</rect></clipPath>'
        f'<g clip-path="url(#c{i})"><text x="30" y="{y}" class="l"><tspan fill="{pc}">{escape(p)}</tspan> <tspan fill="{color}">{escape(txt)}</tspan></text></g>')
cy = 72 + (len(lines) - 1) * LH
term = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{TW}" height="{TH}" viewBox="0 0 {TW} {TH}">
<defs>
<linearGradient id="bd" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{TW}" y2="{TH}">
  <stop offset="0" stop-color="#00f0ff"/><stop offset="0.5" stop-color="#ff2bd6"/><stop offset="1" stop-color="#b026ff"/>
  <animateTransform attributeName="gradientTransform" type="rotate" values="0 {TW/2} {TH/2};360 {TW/2} {TH/2}" dur="6s" repeatCount="indefinite"/>
</linearGradient>
<style>.l{{font:500 15px {MONO};white-space:pre}} .cur{{animation:b 1s steps(1) infinite}} @keyframes b{{50%{{opacity:0}}}}</style>
</defs>
<rect x="2" y="2" width="{TW-4}" height="{TH-4}" rx="14" fill="#0b0618" stroke="url(#bd)" stroke-width="2.5"/>
<rect x="2" y="2" width="{TW-4}" height="36" rx="14" fill="#160b2e"/>
<rect x="2" y="26" width="{TW-4}" height="12" fill="#160b2e"/>
<circle cx="26" cy="20" r="6" fill="#ff5f56"/><circle cx="46" cy="20" r="6" fill="#ffbd2e"/><circle cx="66" cy="20" r="6" fill="#27c93f"/>
<text x="{TW/2}" y="25" text-anchor="middle" style="font:500 13px {MONO}" fill="#8b7fb0">nitin@vit-chennai: ~</text>
{"".join(body)}
<rect class="cur" x="{30 + (len(lines[-1][1]) + 3) * CW:.0f}" y="{cy-15}" width="9" height="18" fill="#00f0ff" opacity="0">
  <set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>
</rect>
</svg>'''
w("terminal.svg", term)

# ---------------------------------------------------------------- LEETCODE
def ring(cx, cy, r, frac, color, label, n, tot, delay):
    c = 2 * 3.14159 * r
    return f'''<g>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#ffffff14" stroke-width="10"/>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="10" stroke-linecap="round"
  stroke-dasharray="{c:.1f}" stroke-dashoffset="{c:.1f}" transform="rotate(-90 {cx} {cy})" filter="url(#lg)">
  <animate attributeName="stroke-dashoffset" values="{c:.1f};{c*(1-frac):.1f}" begin="{delay}s" dur="1.6s" fill="freeze" calcMode="spline" keySplines="0.2 0.8 0.2 1" keyTimes="0;1"/>
</circle>
<text x="{cx}" y="{cy+2}" text-anchor="middle" class="n" fill="{color}">{n}</text>
<text x="{cx}" y="{cy+22}" text-anchor="middle" class="s">/ {tot}</text>
<text x="{cx}" y="{cy+r+30}" text-anchor="middle" class="lb" fill="{color}">{label}</text></g>'''

LW, LHh = 900, 260
lc = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{LW}" height="{LHh}" viewBox="0 0 {LW} {LHh}">
<defs>
<filter id="lg"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="lb" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{LW}" y2="0">
  <stop offset="0" stop-color="#ffa116"/><stop offset="0.5" stop-color="#ff2bd6"/><stop offset="1" stop-color="#ffa116"/>
  <animateTransform attributeName="gradientTransform" type="translate" values="-{LW} 0;{LW} 0" dur="5s" repeatCount="indefinite"/>
</linearGradient>
<style>
 .n{{font:800 26px {SANS}}} .s{{font:500 12px {MONO};fill:#8b7fb0}} .lb{{font:700 14px {MONO};letter-spacing:2px}}
 .big{{font:900 64px {SANS}}} .h{{font:700 15px {MONO};fill:#cfe9ff;letter-spacing:3px}}
 .pop{{animation:pop 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
 @keyframes pop{{50%{{transform:scale(1.06)}}}}
</style>
</defs>
<rect x="2" y="2" width="{LW-4}" height="{LHh-4}" rx="16" fill="#0b0618" stroke="url(#lb)" stroke-width="2.5"/>
<text x="40" y="52" class="h">LEETCODE // Nitin_Joshi77</text>
<text x="40" y="140" class="big pop" fill="url(#lb)" filter="url(#lg)">201</text>
<text x="44" y="170" class="s" style="font-size:14px">problems solved</text>
<text x="44" y="206" class="h" style="font-size:13px" fill="#ffa116">⚡ contest rating 1483</text>
<text x="44" y="228" class="s">8 contests · 82 in C · 108 in Python3 · 43 in Java</text>
{ring(470,120,52,127/201,"#00e5a0","EASY",127,201,0.3)}
{ring(620,120,52,59/201,"#ffc01e","MEDIUM",59,201,0.6)}
{ring(770,120,52,15/201,"#ff375f","HARD",15,201,0.9)}
</svg>'''
w("leetcode.svg", lc)

# ---------------------------------------------------------------- PROJECT CARDS
projects = [
    ("loglens", "LogLens", "🔎", "Local-first log analysis & observability.", "Parses app/nginx logs, groups failures,", "finds slow endpoints, charts trends.", ["Python", "REST", "Observability"], "#00f0ff"),
    ("netscope", "NetScope", "🛰️", "Network diagnostics from the terminal.", "DNS · ICMP · TCP · TLS · HTTP · traceroute", "in one structured report (+ JSON).", ["Python", "Sockets", "CLI"], "#b026ff"),
    ("pulsewatch", "PulseWatch", "💓", "Uptime & API monitoring service.", "Periodic checks, latency + status history,", "REST API and live dashboard.", ["FastAPI", "SQLAlchemy", "HTTPX"], "#ff2bd6"),
    ("proofchain", "ProofChain", "⛓️", "Decentralized certificate verification.", "On-chain document hashes — anyone can", "verify authenticity, no middleman.", ["Solidity", "Hardhat", "React"], "#ffc01e"),
    ("trading", "Trading Intel", "📈", "Agentic info-arbitrage dashboard.", "Watchlist news discovery, event clustering,", "evidence scoring, local LLM investigation.", ["Node", "SerpApi", "Ollama"], "#00e5a0"),
    ("cv", "AI CV Analyzer", "🧠", "LLM-powered resume scoring.", "Extracts PDF resumes, rates strengths,", "weaknesses & fit out of 10.", ["Streamlit", "Groq LLM", "pdfplumber"], "#ff6b35"),
]
CWd, CHd = 440, 210
for i, (slug, name, icon, l1, l2, l3, tags, col) in enumerate(projects):
    chips, x = [], 28
    for tg in tags:
        wdt = len(tg) * 8 + 22
        chips.append(f'<rect x="{x}" y="160" width="{wdt}" height="26" rx="13" fill="{col}22" stroke="{col}" stroke-opacity=".6"/>'
                     f'<text x="{x + wdt/2}" y="177.5" text-anchor="middle" class="chip" fill="{col}">{escape(tg)}</text>')
        x += wdt + 8
    card = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{CWd}" height="{CHd}" viewBox="0 0 {CWd} {CHd}">
<defs>
<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{CWd}" y2="{CHd}">
  <stop offset="0" stop-color="{col}"/><stop offset="0.5" stop-color="#ffffff10"/><stop offset="1" stop-color="{col}"/>
  <animateTransform attributeName="gradientTransform" type="rotate" values="0 {CWd/2} {CHd/2};360 {CWd/2} {CHd/2}" dur="{4+i%3}s" repeatCount="indefinite"/>
</linearGradient>
<radialGradient id="r" cx="0.9" cy="0.1" r="0.8"><stop offset="0" stop-color="{col}" stop-opacity=".28"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>
<filter id="g"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<style>
 .t{{font:800 24px {SANS};fill:#fff}} .d{{font:600 14px {SANS};fill:{col}}} .p{{font:400 13px {MONO};fill:#b9b3d6}}
 .chip{{font:600 12px {MONO}}}
 .ic{{font:34px sans-serif;transform-box:fill-box;transform-origin:center;animation:fl 3s ease-in-out infinite;animation-delay:{i*0.4}s}}
 @keyframes fl{{50%{{transform:translateY(-8px) rotate(-6deg)}}}}
 .in{{animation:in .8s ease-out both;animation-delay:{0.15*i:.2f}s}}
 @keyframes in{{from{{opacity:0;transform:translateY(14px)}}}}
</style>
</defs>
<rect x="2" y="2" width="{CWd-4}" height="{CHd-4}" rx="16" fill="#0b0618"/>
<rect x="2" y="2" width="{CWd-4}" height="{CHd-4}" rx="16" fill="url(#r)">
  <animate attributeName="opacity" values=".5;1;.5" dur="4s" repeatCount="indefinite"/>
</rect>
<rect x="2" y="2" width="{CWd-4}" height="{CHd-4}" rx="16" fill="none" stroke="url(#b)" stroke-width="2.5" filter="url(#g)"/>
<g class="in">
<text x="28" y="52" class="t">{escape(name)}</text>
<text x="28" y="80" class="d">{escape(l1)}</text>
<text x="28" y="112" class="p">{escape(l2)}</text>
<text x="28" y="132" class="p">{escape(l3)}</text>
{"".join(chips)}
</g>
<text x="{CWd-70}" y="62" class="ic">{icon}</text>
</svg>'''
    w(f"card-{slug}.svg", card)
print("ok")

# ---------------------------------------------------------------- FOOTER
FW, FH = 1200, 200
def wave(y, amp, col, op, dur, rev=False):
    a = f"M0 {y} C300 {y-amp} 300 {y+amp} 600 {y} S900 {y-amp} 1200 {y} V{FH} H0Z"
    b = f"M0 {y} C300 {y+amp} 300 {y-amp} 600 {y} S900 {y+amp} 1200 {y} V{FH} H0Z"
    v = f"{b};{a};{b}" if rev else f"{a};{b};{a}"
    return f'<path fill="{col}" fill-opacity="{op}"><animate attributeName="d" values="{v}" dur="{dur}s" repeatCount="indefinite"/></path>'
footer = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{FW}" height="{FH}" viewBox="0 0 {FW} {FH}">
<defs><linearGradient id="fw" x1="0" x2="1"><stop offset="0" stop-color="#00f0ff"/><stop offset="0.5" stop-color="#ff2bd6"/><stop offset="1" stop-color="#b026ff"/></linearGradient>
<filter id="fg"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<style>.ft{{font:700 22px {MONO};fill:#fff;text-anchor:middle;letter-spacing:4px;animation:p 3s ease-in-out infinite}} @keyframes p{{50%{{opacity:.5}}}}</style></defs>
{wave(110,40,"url(#fw)",0.25,7)}
{wave(125,30,"url(#fw)",0.4,5,True)}
{wave(140,25,"#140534",1,6)}
<text x="600" y="185" class="ft" filter="url(#fg)">THANKS FOR VISITING ✦ KEEP SHIPPING</text>
</svg>'''
w("footer.svg", footer)
