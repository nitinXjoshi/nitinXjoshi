#!/usr/bin/env python3
"""Render the profile SVGs: hero, link buttons, LeetCode panel, GitHub panel.

Fetches live numbers from the GitHub GraphQL API (needs GITHUB_TOKEN) and the
public LeetCode GraphQL endpoint. Whatever cannot be fetched falls back to the
last good values cached in data/metrics.json, so a flaky API never blanks the
profile. Standard library only.
"""
import base64, datetime as dt, json, os, sys, urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
CACHE = os.path.join(ROOT, "data", "metrics.json")
GH_USER, LC_USER = "nitinXjoshi", "Nitin_Joshi77"

FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','SF Pro Text','Helvetica Neue',Inter,Arial,sans-serif"
BG, TILE, TXT, MUTED, HAIR = "#000000", "#141416", "#f5f5f7", "#86868b", "#2a2a2d"


# ------------------------------------------------------------------ data
def post(url, payload, headers):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {
        "Content-Type": "application/json", "User-Agent": "profile-readme-builder", **headers})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors") and not body.get("data"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_github():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN not set")
    q = """query($u:String!){user(login:$u){
      createdAt followers{totalCount} following{totalCount}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){totalCount
        nodes{stargazerCount forkCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
      contributionsCollection{totalCommitContributions totalPullRequestContributions
        totalIssueContributions totalPullRequestReviewContributions totalRepositoriesWithContributedCommits
        commitContributionsByRepository(maxRepositories:25){repository{name isPrivate} contributions{totalCount}}
        contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}"""
    u = post("https://api.github.com/graphql", {"query": q, "variables": {"u": GH_USER}},
             {"Authorization": f"bearer {token}"})["user"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {
        "created": u["createdAt"][:10],
        "followers": u["followers"]["totalCount"],
        "following": u["following"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "forks": sum(r["forkCount"] for r in u["repositories"]["nodes"]),
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "repos_committed": cc["totalRepositoriesWithContributedCommits"],
        "top_repos": [[r["repository"]["name"], r["contributions"]["totalCount"]]
                      for r in cc["commitContributionsByRepository"] if not r["repository"]["isPrivate"]][:5],
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "languages": sorted(langs.items(), key=lambda kv: -kv[1]),
        "days": [[d["date"], d["contributionCount"]] for d in days],
    }


def fetch_leetcode():
    q = """query($u:String!){
      matchedUser(username:$u){profile{ranking}
        submitStats{acSubmissionNum{difficulty count submissions} totalSubmissionNum{difficulty count submissions}}
        userCalendar{streak totalActiveDays activeYears}
        languageProblemCount{languageName problemsSolved}
        tagProblemCounts{advanced{tagName problemsSolved} intermediate{tagName problemsSolved} fundamental{tagName problemsSolved}}}
      allQuestionsCount{difficulty count}
      userContestRanking(username:$u){rating attendedContestsCount topPercentage}
      userContestRankingHistory(username:$u){attended rating contest{title startTime}}
      recentAcSubmissionList(username:$u,limit:5){title titleSlug timestamp}}"""
    d = post("https://leetcode.com/graphql", {"query": q, "variables": {"u": LC_USER}},
             {"Referer": "https://leetcode.com"})
    m = d["matchedUser"]
    ac = {x["difficulty"]: x for x in m["submitStats"]["acSubmissionNum"]}
    tot = {x["difficulty"]: x for x in m["submitStats"]["totalSubmissionNum"]}
    langs = {}
    for x in m["languageProblemCount"]:
        name = "Python" if x["languageName"].startswith("Python") else x["languageName"]
        langs[name] = langs.get(name, 0) + x["problemsSolved"]
    tags = [t for grp in m["tagProblemCounts"].values() for t in grp]
    c = d["userContestRanking"] or {}
    return {
        "solved": {k: v["count"] for k, v in ac.items()},
        "total": {x["difficulty"]: x["count"] for x in d["allQuestionsCount"]},
        "ac_submissions": ac["All"]["submissions"],
        "submissions": tot["All"]["submissions"],
        "ranking": m["profile"]["ranking"],
        "rating": round(c.get("rating") or 0), "contests": c.get("attendedContestsCount") or 0,
        "top": c.get("topPercentage"),
        "history": [[h["contest"]["title"], h["contest"]["startTime"], round(h["rating"])]
                    for h in d["userContestRankingHistory"] or [] if h["attended"]],
        "active_days": m["userCalendar"]["totalActiveDays"],
        "max_streak": m["userCalendar"]["streak"],
        "since": min(m["userCalendar"]["activeYears"] or [dt.date.today().year]),
        "languages": sorted(langs.items(), key=lambda kv: -kv[1]),
        "tags": sorted(((t["tagName"], t["problemsSolved"]) for t in tags), key=lambda kv: -kv[1]),
        "recent": [[r["title"], int(r["timestamp"])] for r in d["recentAcSubmissionList"]],
    }


def load_data():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    for key, fn in (("github", fetch_github), ("leetcode", fetch_leetcode)):
        try:
            cache[key] = fn()
            print(f"fetched {key}")
        except Exception as e:  # keep last good values
            print(f"warning: {key} fetch failed ({e}); using cache", file=sys.stderr)
            if key not in cache:
                sys.exit(f"no cached {key} data available")
    cache["updated"] = dt.date.today().isoformat()
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(cache, open(CACHE, "w"), indent=1)
    return cache


def streaks(days):
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    current = 0
    for i, (_, n) in enumerate(reversed(days)):
        if n:
            current += 1
        elif i > 0:  # today without a contribution yet doesn't break the streak
            break
    return current, longest


# ------------------------------------------------------------------ layout
# Everything is drawn at GitHub's README content width (~840px) so it renders 1:1:
# no down-scaling, no squeezed text. Each section is one bordered panel.
W = 840            # panel width
P = 20             # panel padding
G = 12             # gap between tiles
IW = W - 2 * P     # inner width
HALF = (IW - G) / 2
THIRD = (IW - 2 * G) / 3
PANEL, PANEL_LINE = "#000000", "#2c2c2e"
TILE_LINE = "#232326"
PALETTE = ["#0a84ff", "#bf5af2", "#ff9f0a", "#30d158", "#ff375f", "#64d2ff"]

GRADS = ('<defs>'
         '<linearGradient id="lcg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffd60a"/><stop offset="1" stop-color="#ff9f0a"/></linearGradient>'
         '<linearGradient id="blu" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#64d2ff"/><stop offset="1" stop-color="#0a84ff"/></linearGradient>'
         '<linearGradient id="vio" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#da8fff"/><stop offset="1" stop-color="#bf5af2"/></linearGradient>'
         '<linearGradient id="grn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7cf29c"/><stop offset="1" stop-color="#30d158"/></linearGradient>'
         '<linearGradient id="slv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#8e8e93"/></linearGradient>'
         '<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff9f0a" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f0a" stop-opacity="0"/></linearGradient>'
         '</defs>')

BASE_STYLE = f'''.sec{{font-size:30px;font-weight:700;fill:{TXT};letter-spacing:-.9px}}
.secsub{{font-size:13px;fill:{MUTED}}}
.lab{{font-size:15px;font-weight:600;fill:{TXT};letter-spacing:-.2px}}
.huge{{font-size:68px;font-weight:700;letter-spacing:-2.6px}}
.big{{font-size:46px;font-weight:700;letter-spacing:-1.6px}}
.cap{{font-size:14px;fill:{MUTED}}}
.sm{{font-size:13px;fill:{MUTED}}} .smw{{font-size:13px;fill:{TXT}}} .r{{text-anchor:end}} .mid{{text-anchor:middle}}
.fine{{font-size:12px;fill:#6e6e73}}
.seg{{animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:left}}
.col{{animation:rise 1.2s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:bottom}}
@keyframes grow{{from{{transform:scaleX(0)}}}} @keyframes rise{{from{{transform:scaleY(0)}}}}
.draw{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.2s .5s cubic-bezier(.4,0,.2,1) forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.pulse{{animation:pulse 2.4s ease-out infinite;transform-box:fill-box;transform-origin:center}}
@keyframes pulse{{from{{transform:scale(1);opacity:.6}}to{{transform:scale(3.2);opacity:0}}}}
.c{{animation:fade .6s ease-out both}} @keyframes fade{{from{{opacity:0}}}}'''


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>text{{font-family:{FONT}}}'
            f'.up{{animation:up .9s cubic-bezier(.2,.7,.2,1) both}}'
            f'@keyframes up{{from{{opacity:0;transform:translateY(12px)}}}}{style}</style>{body}</svg>')


def panel(h, body, style=BASE_STYLE):
    """A full-width rounded panel with a hairline border; transparent outside the corners."""
    frame = (f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="22" fill="{PANEL}" stroke="{PANEL_LINE}"/>')
    return svg(W, h, frame + GRADS + body, style)


def fmt(n):
    return f"{n:,}"


def plural(n, word):
    return f"{fmt(n)} {word}{'' if n == 1 else 's'}"


def short(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def tile(x, y, w, h, inner, delay):
    return (f'<g class="up" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x+.5:.1f}" y="{y+.5}" width="{w-1:.1f}" height="{h-1}" rx="16" fill="{TILE}" stroke="{TILE_LINE}"/>{inner}</g>')


def bar(x, y, w, frac, color, delay, h=5):
    full = max(w * frac, h)
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{HAIR}"/>'
            f'<rect x="{x:.1f}" y="{y}" width="{full:.1f}" height="{h}" rx="{h/2}" fill="{color}" class="seg" style="animation-delay:{delay:.2f}s"/>')


def stat(x, y, w, h, label, big, cap, fill, delay, fine=None):
    inner = (f'<text x="{x+22:.1f}" y="{y+36}" class="lab">{escape(label)}</text>'
             f'<text x="{x+20:.1f}" y="{y+94}" class="big" fill="{fill}">{escape(big)}</text>'
             f'<text x="{x+22:.1f}" y="{y+120}" class="cap">{escape(cap)}</text>')
    if fine:
        inner += f'<text x="{x+22:.1f}" y="{y+h-20}" class="fine">{escape(fine)}</text>'
    return tile(x, y, w, h, inner, delay)


def bar_list(x, y, w, h, label, items, color, delay, note=None):
    inner = [f'<text x="{x+22:.1f}" y="{y+36}" class="lab">{escape(label)}</text>']
    if note:
        inner.append(f'<text x="{x+w-22:.1f}" y="{y+36}" class="sm r">{escape(note)}</text>')
    mx = max((v for _, v in items), default=1) or 1
    for i, (name, v) in enumerate(items):
        by = y + 70 + i * 36
        inner.append(f'<text x="{x+22:.1f}" y="{by}" class="sm">{escape(short(name, 34))}</text>'
                     f'<text x="{x+w-22:.1f}" y="{by}" class="smw r">{fmt(v)}</text>')
        inner.append(bar(x + 22, by + 9, w - 44, v / mx, color, delay + .3 + i * .08, 4))
    return tile(x, y, w, h, "".join(inner), delay)


def split_bar(x, y, label, items, delay, unit="%"):
    tot = sum(v for _, v in items) or 1
    items = [kv for kv in items if kv[1] / tot >= 0.01][:6]
    tot = sum(v for _, v in items) or 1
    inner, bx, bw = [f'<text x="{x+22}" y="{y+36}" class="lab">{escape(label)}</text>'], x + 22, IW - 44
    for i, (name, v) in enumerate(items):
        seg = bw * v / tot
        inner.append(f'<rect x="{bx:.1f}" y="{y+52}" width="{max(seg-3,2):.1f}" height="8" rx="4" fill="{PALETTE[i]}" '
                     f'class="seg" style="animation-delay:{delay+.15+i*.08:.2f}s"/>')
        bx += seg
    lx = x + 22
    for i, (name, v) in enumerate(items):
        text = f"{name} {100*v/tot:.0f}%" if unit == "%" else f"{name} {fmt(v)}"
        inner.append(f'<circle cx="{lx+4}" cy="{y+86}" r="4" fill="{PALETTE[i]}"/>'
                     f'<text x="{lx+14}" y="{y+90.5}" class="sm">{escape(text)}</text>')
        lx += 36 + len(text) * 7
    return tile(x, y, IW, 108, "".join(inner), delay)


def heading(title, sub):
    return (f'<g class="up"><text x="{P+2}" y="{P+32}" class="sec">{escape(title)}</text>'
            f'<text x="{W-P-2}" y="{P+32}" class="secsub r">{escape(sub)}</text></g>')


# ------------------------------------------------------------------ hero
def render_hero():
    H = 440
    img = base64.b64encode(open(os.path.join(ASSETS, "src", "rider.webp"), "rb").read()).decode()
    # artwork centered and shown whole (source is 673x1200); sword runs hilt -> tip
    iw = 270
    ih = iw * 1200 / 673
    ix, iy = (W - iw) / 2, -8
    s = iw / 673
    hilt, tip = (ix + 258 * s, iy + 318 * s), (ix + 300 * s, iy + 18 * s)
    cx, cy = W / 2, 290            # name baseline centre / orbit centre
    name = "NITIN JOSHI"

    # extruded depth layers: each shifts with the sway so the name reads as a 3D slab
    depth = 9
    layers = "".join(
        f'<use href="#nm" fill="none" stroke="{c}" stroke-width="1.1"><animateTransform attributeName="transform" type="translate" '
        f'values="{-k*.9:.1f} {k*.8:.1f};{k*.9:.1f} {k*.8:.1f};{-k*.9:.1f} {k*.8:.1f}" dur="9s" repeatCount="indefinite" '
        f'calcMode="spline" keyTimes="0;.5;1" keySplines=".45 0 .55 1;.45 0 .55 1"/></use>'
        for k, c in ((k, f"#{int(60 + 150 * (1 - k / depth)):02x}{int(60 + 150 * (1 - k / depth)):02x}{int(70 + 150 * (1 - k / depth)):02x}")
                     for k in range(depth, 0, -1)))

    embers = "".join(
        f'<circle cx="{x}" cy="{H+4}" r="{r}" fill="#fff"><animate attributeName="cy" values="{H+4};{yt}" dur="{d}s" begin="{b}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;.8;0" dur="{d}s" begin="{b}s" repeatCount="indefinite"/></circle>'
        for x, r, yt, d, b in [(120, 1.1, 80, 9, 0), (210, .8, 40, 11, 2), (300, 1.3, 120, 8, 4), (380, .9, 30, 12, 1),
                               (470, 1.2, 90, 10, 3), (560, .7, 50, 9, 6), (640, .9, 140, 13, 5), (720, 1, 60, 9.5, 7),
                               (780, .8, 110, 10.5, 2.5), (60, 1, 150, 12, 4.5)])

    rx, ry = 330, 46
    orbit = f"M{cx+rx},{cy-30} A{rx},{ry} 0 0 1 {cx-rx},{cy-30} A{rx},{ry} 0 0 1 {cx+rx},{cy-30}"
    back_arc = f"M{cx-rx},{cy-30} A{rx},{ry} 0 0 1 {cx+rx},{cy-30}"
    front_arc = f"M{cx+rx},{cy-30} A{rx},{ry} 0 0 1 {cx-rx},{cy-30}"

    def orbit_dot(front):
        vis = "1;1;0;0" if front else "0;0;1;1"
        return (f'<circle r="4" fill="#fff" filter="url(#glow)"><animateMotion dur="7s" repeatCount="indefinite" path="{orbit}"/>'
                f'<animate attributeName="opacity" values="{vis}" keyTimes="0;.5;.5;1" dur="7s" calcMode="discrete" repeatCount="indefinite"/></circle>')

    body = f'''
<defs>
  <clipPath id="card"><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22"/></clipPath>
  <linearGradient id="sideL" x1="0" x2="1"><stop offset="0" stop-color="#000"/><stop offset=".25" stop-color="#000" stop-opacity=".7"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>
  <linearGradient id="sideR" x1="1" x2="0"><stop offset="0" stop-color="#000"/><stop offset=".25" stop-color="#000" stop-opacity=".7"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>
  <linearGradient id="fadeB" x1="0" y1="0" x2="0" y2="1"><stop offset=".86" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".9"/></linearGradient>
  <linearGradient id="face" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#e5e5ea"/><stop offset="1" stop-color="#8e8e93"/></linearGradient>
  <linearGradient id="sheen" x1="0" x2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-1.2 0;1.2 0;1.2 0" keyTimes="0;.3;1" dur="6s" begin="2s" repeatCount="indefinite"/>
  </linearGradient>
  <linearGradient id="ring" x1="0" x2="1"><stop offset="0" stop-color="#0a84ff" stop-opacity="0"/><stop offset=".5" stop-color="#bf5af2"/><stop offset="1" stop-color="#ff9f0a" stop-opacity="0"/></linearGradient>
  <radialGradient id="halo"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
  <linearGradient id="gleam" gradientUnits="userSpaceOnUse" x1="{hilt[0]:.1f}" y1="{hilt[1]:.1f}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".08" stop-color="#fff" stop-opacity=".95"/><stop offset=".16" stop-color="#fff" stop-opacity="0"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="0 0;{tip[0]-hilt[0]:.1f} {tip[1]-hilt[1]:.1f};{tip[0]-hilt[0]:.1f} {tip[1]-hilt[1]:.1f}" keyTimes="0;.25;1" dur="5s" begin="1s" repeatCount="indefinite"/>
  </linearGradient>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.5"/></filter>
  <filter id="glow" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <filter id="shadow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="16"/></filter>
  <!-- liquid warp: animated turbulence displaces the whole name; big surge on intro + every few seconds -->
  <filter id="warp" x="-10%" y="-40%" width="120%" height="180%">
    <feTurbulence type="fractalNoise" baseFrequency="0.006 0.018" numOctaves="1" seed="7" result="n">
      <animate attributeName="baseFrequency" values="0.006 0.018;0.009 0.026;0.006 0.018" dur="10s" repeatCount="indefinite"/>
    </feTurbulence>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="60" xChannelSelector="R" yChannelSelector="G">
      <animate attributeName="scale" values="70;9" dur="1.6s" begin="0s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/>
      <animate attributeName="scale" values="9;9;34;9;9" keyTimes="0;.78;.82;.88;1" dur="7s" begin="1.6s" repeatCount="indefinite"/>
    </feDisplacementMap>
  </filter>
  <text id="nm" x="{cx}" y="{cy}" text-anchor="middle" class="name">{name}</text>
</defs>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="#000"/>
  <circle cx="{tip[0]:.1f}" cy="{tip[1]+60:.1f}" r="230" fill="url(#halo)"><animate attributeName="r" values="200;260;200" dur="8s" repeatCount="indefinite"/></circle>
  {embers}
  <!-- orbit: back half sits behind the rider -->
  <path d="{back_arc}" fill="none" stroke="url(#ring)" stroke-width="1.4" opacity=".55"/>
  {orbit_dot(False)}
  <g class="art"><image href="data:image/webp;base64,{img}" x="{ix:.1f}" y="{iy}" width="{iw}" height="{ih:.0f}"/></g>
  <line x1="{hilt[0]:.1f}" y1="{hilt[1]:.1f}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}" stroke="url(#gleam)" stroke-width="5" stroke-linecap="round" filter="url(#soft)"/>
  <line x1="{hilt[0]:.1f}" y1="{hilt[1]:.1f}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}" stroke="url(#gleam)" stroke-width="1.6" stroke-linecap="round"/>
  <rect x="{ix-12:.1f}" y="0" width="95" height="{H}" fill="url(#sideL)"/>
  <rect x="{ix+iw-83:.1f}" y="0" width="95" height="{H}" fill="url(#sideR)"/>
  <rect x="0" y="0" width="{ix-11:.1f}" height="{H}" fill="#000"/>
  <rect x="{ix+iw+11:.1f}" y="0" width="{W-ix-iw:.1f}" height="{H}" fill="#000"/>
  <rect width="{W}" height="{H}" fill="url(#fadeB)"/>
  <!-- name: shadow for legibility, extruded 3D slab, warped face, RGB split on surges -->
  <g class="sway">
    <g filter="url(#warp)">
      {layers}
      <use href="#nm" fill="none" stroke="#ff375f" stroke-width="2" class="rgb r"/>
      <use href="#nm" fill="none" stroke="#64d2ff" stroke-width="2" class="rgb c"/>
      <use href="#nm" fill="#ffffff" fill-opacity=".10" stroke="url(#face)" stroke-width="2.2"/>
      <use href="#nm" fill="url(#sheen)" fill-opacity=".35" stroke="url(#sheen)" stroke-width="2.4"/>
    </g>
  </g>
  <!-- orbit: front half passes over the rider and the name -->
  <path d="{front_arc}" fill="none" stroke="url(#ring)" stroke-width="1.6" opacity=".9"/>
  {orbit_dot(True)}
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="none" stroke="{PANEL_LINE}"/>
'''
    style = f'''.name{{font-size:86px;font-weight:800;letter-spacing:4px}}
.art{{animation:drift 20s ease-in-out infinite alternate;transform-origin:{cx}px 220px}}
@keyframes drift{{from{{transform:scale(1)}}to{{transform:scale(1.04) translateY(-4px)}}}}
.sway{{animation:sway 9s ease-in-out infinite;transform-origin:{cx}px {cy-30}px}}
@keyframes sway{{0%,100%{{transform:perspective(800px) rotateY(-9deg) rotateX(4deg)}}50%{{transform:perspective(800px) rotateY(9deg) rotateX(-2deg)}}}}
.rgb{{opacity:0;mix-blend-mode:screen}}
.r{{animation:rs 7s 1.6s infinite}} .c{{animation:cs 7s 1.6s infinite}}
@keyframes rs{{0%,77%,90%,100%{{opacity:0;transform:none}}80%{{opacity:.85;transform:translate(-6px,1px)}}85%{{opacity:.6;transform:translate(4px,-1px)}}}}
@keyframes cs{{0%,77%,90%,100%{{opacity:0;transform:none}}80%{{opacity:.85;transform:translate(6px,-1px)}}85%{{opacity:.6;transform:translate(-4px,1px)}}}}'''
    return svg(W, H, body, style)


# ------------------------------------------------------------------ link buttons
ICONS = {
    "github": "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12",
    "leetcode": "M13.483 0a1.374 1.374 0 0 0-.961.438L7.116 6.226l-3.854 4.126a5.266 5.266 0 0 0-1.209 2.104 5.35 5.35 0 0 0-.125.513 5.527 5.527 0 0 0 .062 2.362 5.83 5.83 0 0 0 .349 1.017 5.938 5.938 0 0 0 1.271 1.818l4.277 4.193.039.038c2.248 2.165 5.852 2.133 8.063-.074l2.396-2.392c.54-.54.54-1.414.003-1.955a1.378 1.378 0 0 0-1.951-.003l-2.396 2.392a3.021 3.021 0 0 1-4.205.038l-.02-.019-4.276-4.193c-.652-.64-.972-1.469-.948-2.263a2.68 2.68 0 0 1 .066-.523 2.545 2.545 0 0 1 .619-1.164L9.13 8.114c1.058-1.134 3.204-1.27 4.43-.278l3.501 2.831c.593.48 1.461.387 1.940-.207a1.384 1.384 0 0 0-.207-1.943l-3.5-2.831c-.8-.647-1.766-1.045-2.774-1.202l2.015-2.158A1.384 1.384 0 0 0 13.483 0zm-2.866 12.815a1.38 1.38 0 0 0-1.38 1.382 1.38 1.38 0 0 0 1.38 1.382H20.79a1.38 1.38 0 0 0 1.38-1.382 1.38 1.38 0 0 0-1.38-1.382z",
    "linkedin": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z",
}
BUTTONS = [("github", "GitHub", "@nitinXjoshi", "#f5f5f7"),
           ("leetcode", "LeetCode", "@Nitin_Joshi77", "#ffa116"),
           ("linkedin", "LinkedIn", "Connect", "#0a84ff")]
BTN_W, BTN_H = 272, 60   # three across = 816 + two ~4px spaces, fits the 840 column


def render_button(key, title, handle, color):
    bw, bh = BTN_W, BTN_H
    body = (f'<rect x=".5" y=".5" width="{bw-1}" height="{bh-1}" rx="16" fill="{PANEL}" stroke="{PANEL_LINE}"/>'
            f'<rect x="12" y="12" width="36" height="36" rx="10" fill="{color}" fill-opacity=".14"/>'
            f'<g transform="translate(21 21) scale(.75)"><path d="{ICONS[key]}" fill="{color}"/></g>'
            f'<text x="60" y="28" style="font-size:15px;font-weight:600;fill:{TXT};letter-spacing:-.2px">{title}</text>'
            f'<text x="60" y="45" style="font-size:12px;fill:{MUTED}">{escape(handle)}</text>'
            f'<path d="M{bw-28} {bh/2-6} l6 6 -6 6" fill="none" stroke="{MUTED}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="nudge"/>')
    style = '.nudge{animation:n 2.6s ease-in-out infinite} @keyframes n{50%{transform:translateX(3px)}}'
    return svg(bw, bh, body, style)


# ------------------------------------------------------------------ leetcode panel
def render_leetcode(d):
    lc = d["leetcode"]
    s, t = lc["solved"], lc["total"]
    parts = [heading("LeetCode.", f"@{LC_USER} · updated {d['updated']}")]
    L, WIDE = P, 520
    R, NARROW = P + WIDE + G, IW - WIDE - G
    y = P + 56

    # solved + difficulty
    inner = [f'<text x="{L+22}" y="{y+36}" class="lab">Problems solved</text>',
             f'<text x="{L+18}" y="{y+116}" class="huge" fill="url(#lcg)">{fmt(s["All"])}</text>',
             f'<text x="{L+22}" y="{y+142}" class="cap">of {fmt(t["All"])} on LeetCode</text>',
             f'<text x="{L+22}" y="{y+182}" class="fine">Global rank {fmt(lc["ranking"])}</text>']
    bx, bw = L + 262, WIDE - 262 - 22
    for i, (k, col) in enumerate((("Easy", "#30d158"), ("Medium", "#ffd60a"), ("Hard", "#ff453a"))):
        by = y + 62 + i * 46
        inner.append(f'<text x="{bx}" y="{by}" class="sm">{k}</text>'
                     f'<text x="{bx+bw}" y="{by}" class="sm r"><tspan fill="{TXT}">{s[k]}</tspan> / {fmt(t[k])}</text>')
        inner.append(bar(bx, by + 10, bw, s[k] / max(s["All"], 1), col, .6 + i * .15))
    parts.append(tile(L, y, WIDE, 204, "".join(inner), .1))

    # acceptance ring
    acc = lc["ac_submissions"] / max(lc["submissions"], 1)
    cx, cy, r = R + NARROW / 2, y + 100, 46
    circ = 2 * 3.14159 * r
    inner = (f'<text x="{R+22}" y="{y+36}" class="lab">Acceptance</text>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{HAIR}" stroke-width="9"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#grn)" stroke-width="9" stroke-linecap="round" '
             f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}" transform="rotate(-90 {cx} {cy})">'
             f'<animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{circ*(1-acc):.1f}" begin=".5s" dur="1.6s" fill="freeze" '
             f'calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></circle>'
             f'<text x="{cx}" y="{cy+10}" class="mid" style="font-size:28px;font-weight:700;letter-spacing:-1px;fill:{TXT}">{100*acc:.0f}%</text>'
             f'<text x="{cx}" y="{y+182}" class="fine mid">{fmt(lc["ac_submissions"])} accepted · {fmt(lc["submissions"])} submitted</text>')
    parts.append(tile(R, y, NARROW, 204, inner, .2))

    # rating trend
    y += 204 + G
    hist = lc["history"]
    peak = max((h[2] for h in hist), default=lc["rating"])
    top = f'Top {lc["top"]:.0f}% worldwide' if lc.get("top") and lc["top"] < 40 else f'{lc["contests"]} contests · peak {fmt(peak)}'
    inner = [f'<text x="{L+22}" y="{y+36}" class="lab">Contest rating</text>',
             f'<text x="{L+18}" y="{y+116}" class="huge" fill="url(#slv)">{fmt(lc["rating"])}</text>',
             f'<text x="{L+22}" y="{y+142}" class="cap">{escape(top)}</text>']
    if len(hist) >= 2:
        x0, x1, ytop, ybot = L + 262, L + WIDE - 22, y + 44, y + 156
        lo, hi = min(h[2] for h in hist) - 8, max(h[2] for h in hist) + 8
        pts = [(x0 + (x1 - x0) * i / (len(hist) - 1), ybot - (ybot - ytop) * (h[2] - lo) / (hi - lo)) for i, h in enumerate(hist)]
        line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        inner.append(f'<polygon points="{x0},{ybot} {line} {x1},{ybot}" fill="url(#area)" class="up" style="animation-delay:1.2s"/>')
        inner.append(f'<polyline points="{line}" fill="none" stroke="#ff9f0a" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" pathLength="1" class="draw"/>')
        for px, py in pts[:-1]:
            inner.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{TILE}" stroke="#ff9f0a" stroke-width="1.8"/>')
        lx, ly = pts[-1]
        inner.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4.5" fill="#ff9f0a" class="pulse"/><circle cx="{lx:.1f}" cy="{ly:.1f}" r="4.5" fill="#ff9f0a"/>')
        first = dt.datetime.fromtimestamp(hist[0][1]).strftime("%b %Y")
        last = dt.datetime.fromtimestamp(hist[-1][1]).strftime("%b %Y")
        inner.append(f'<text x="{x0}" y="{y+182}" class="fine">{first}</text><text x="{x1}" y="{y+182}" class="fine r">{last}</text>')
    parts.append(tile(L, y, WIDE, 204, "".join(inner), .3))
    parts.append(stat(R, y, NARROW, 204, "Active days", fmt(lc["active_days"]), f"since {lc['since']}", "url(#blu)", .4,
                      fine=f"Longest daily streak · {lc['max_streak']} days"))

    # topics + recent
    y += 204 + G
    parts.append(bar_list(L, y, HALF, 236, "Top topics", lc["tags"][:5], "#ff9f0a", .5, note="problems"))
    X = L + HALF + G
    inner = [f'<text x="{X+22:.1f}" y="{y+36}" class="lab">Recently solved</text>']
    for i, (title, ts) in enumerate(lc["recent"][:5]):
        ry = y + 72 + i * 36
        when = dt.datetime.fromtimestamp(ts).strftime("%b %-d")
        inner.append(f'<circle cx="{X+26:.1f}" cy="{ry-4.5}" r="3" fill="#30d158"/>'
                     f'<text x="{X+38:.1f}" y="{ry}" class="smw">{escape(short(title, 36))}</text>'
                     f'<text x="{X+HALF-22:.1f}" y="{ry}" class="sm r">{when}</text>')
        if i < 4:
            inner.append(f'<rect x="{X+22:.1f}" y="{ry+14}" width="{HALF-44:.1f}" height="1" fill="{HAIR}"/>')
    parts.append(tile(X, y, HALF, 236, "".join(inner), .6))

    y += 236 + G
    parts.append(split_bar(L, y, "Solved by language", lc["languages"], .7, unit="n"))
    H = y + 108 + P
    return panel(H, "".join(parts))


# ------------------------------------------------------------------ github panel
def render_github(d):
    gh = d["github"]
    cur, longest = streaks(gh["days"])
    L = P
    parts = [heading("GitHub.", f"Last 12 months · updated {d['updated']}")]
    y = P + 56
    for i, (lab, big, cap, fill, fine) in enumerate([
            ("Contributions", fmt(gh["contributions"]), "in the last year", "url(#blu)",
             f'{plural(gh["commits"], "commit")} · {plural(gh["prs"], "PR")} · {plural(gh["issues"], "issue")}'),
            ("Streak", str(cur), f"day{'s' if cur != 1 else ''} current", "url(#vio)", f"Longest · {longest} days"),
            ("Repositories", fmt(gh["repos"]), "public", "url(#slv)",
             f'{plural(gh["followers"], "follower")} · {plural(gh["stars"], "star")}')]):
        parts.append(stat(L + i * (THIRD + G), y, THIRD, 168, lab, big, cap, fill, .1 + i * .08, fine=fine))

    # weekly rhythm + top repos
    y += 168 + G
    wk = [0] * 7
    for date, n in gh["days"]:
        wk[(dt.date.fromisoformat(date).weekday() + 1) % 7] += n
    names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    best = max(range(7), key=lambda i: wk[i])
    mx = max(wk) or 1
    inner = [f'<text x="{L+22}" y="{y+36}" class="lab">Weekly rhythm</text>',
             f'<text x="{L+HALF-22:.1f}" y="{y+36}" class="sm r">Most active on {names[best]}s</text>']
    colw = (HALF - 44) / 7
    for i in range(7):
        bh = max(130 * wk[i] / mx, 5)
        bx = L + 22 + i * colw + colw * .22
        fill = "url(#blu)" if i == best else "#3a3a3c"
        inner.append(f'<rect x="{bx:.1f}" y="{y+196-bh:.1f}" width="{colw*.56:.1f}" height="{bh:.1f}" rx="6" fill="{fill}" '
                     f'class="col" style="animation-delay:{.4+i*.06:.2f}s"/>'
                     f'<text x="{bx+colw*.28:.1f}" y="{y+218}" class="sm mid">{names[i][0]}</text>')
    parts.append(tile(L, y, HALF, 236, "".join(inner), .35))
    parts.append(bar_list(L + HALF + G, y, HALF, 236, "Most active repositories", gh["top_repos"][:5], "#0a84ff", .45, note="commits"))

    # contribution calendar
    y += 236 + G
    days = gh["days"]
    offset = (dt.date.fromisoformat(days[0][0]).weekday() + 1) % 7  # weeks start on Sunday
    cols = (len(days) + offset + 6) // 7
    step = (IW - 44 + 3) / cols
    cell = step - 3
    peak = max((n for _, n in days), default=0) or 1
    levels = ["#1f1f22", "#3a3a3c", "#636366", "#aeaeb2", "#f5f5f7"]
    top = y + 72
    inner = [f'<text x="{L+22}" y="{y+36}" class="lab">{fmt(gh["contributions"])} contributions in the last year</text>',
             f'<g transform="translate({L+IW-22-5*15-58} {y+26})"><text x="0" y="10" class="fine">Less</text>'
             + "".join(f'<rect x="{30+i*15}" y="0" width="11" height="11" rx="3" fill="{c}"/>' for i, c in enumerate(levels))
             + f'<text x="{30+5*15+4}" y="10" class="fine">More</text></g>']
    seen = set()
    for i, (date, n) in enumerate(days):
        c, r = divmod(i + offset, 7)
        lvl = 0 if n == 0 else min(4, 1 + int(3 * n / peak))
        x, cy = L + 22 + c * step, top + r * step
        inner.append(f'<rect x="{x:.1f}" y="{cy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2.5" fill="{levels[lvl]}" '
                     f'class="c" style="animation-delay:{.5+c*0.015:.3f}s"/>')
        dd = dt.date.fromisoformat(date)
        if dd.day <= 7 and r == 0 and (dd.year, dd.month) not in seen:
            seen.add((dd.year, dd.month))
            inner.append(f'<text x="{x:.1f}" y="{top-8}" class="fine">{dd.strftime("%b")}</text>')
    cal_h = 72 + 7 * step + 18
    parts.append(tile(L, y, IW, cal_h, "".join(inner), .5))

    y += cal_h + G
    parts.append(split_bar(L, y, "Languages across repositories", gh["languages"], .6))
    H = y + 108 + P
    return panel(H, "".join(parts))


def main():
    data = load_data()
    out = {"hero.svg": render_hero(), "leetcode.svg": render_leetcode(data), "github.svg": render_github(data)}
    for key, title, handle, color in BUTTONS:
        out[f"btn-{key}.svg"] = render_button(key, title, handle, color)
    for name, content in out.items():
        open(os.path.join(ASSETS, name), "w").write(content)
        print("wrote", name)
    stale = os.path.join(ASSETS, "contributions.svg")  # merged into github.svg
    if os.path.exists(stale):
        os.remove(stale)


if __name__ == "__main__":
    main()
