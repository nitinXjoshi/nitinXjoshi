#!/usr/bin/env python3
"""Render the profile SVGs (hero, metrics, contribution calendar).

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
        return json.load(r)


def fetch_github():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN not set")
    q = """query($u:String!){user(login:$u){
      followers{totalCount}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){totalCount
        nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
      contributionsCollection{totalCommitContributions totalPullRequestContributions
        contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}"""
    u = post("https://api.github.com/graphql", {"query": q, "variables": {"u": GH_USER}},
             {"Authorization": f"bearer {token}"})["data"]["user"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {
        "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "languages": sorted(langs.items(), key=lambda kv: -kv[1]),
        "days": [[d["date"], d["contributionCount"]] for d in days],
    }


def fetch_leetcode():
    q = """query($u:String!){matchedUser(username:$u){profile{ranking}
      submitStatsGlobal{acSubmissionNum{difficulty count}}}
      allQuestionsCount{difficulty count}
      userContestRanking(username:$u){rating attendedContestsCount topPercentage}}"""
    d = post("https://leetcode.com/graphql", {"query": q, "variables": {"u": LC_USER}},
             {"Referer": "https://leetcode.com"})["data"]
    solved = {x["difficulty"]: x["count"] for x in d["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    total = {x["difficulty"]: x["count"] for x in d["allQuestionsCount"]}
    c = d["userContestRanking"] or {}
    return {
        "solved": solved, "total": total, "ranking": d["matchedUser"]["profile"]["ranking"],
        "rating": round(c.get("rating") or 0), "contests": c.get("attendedContestsCount") or 0,
        "top": c.get("topPercentage"),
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


# ------------------------------------------------------------------ svg helpers
def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>text{{font-family:{FONT}}}'
            f'.up{{animation:up 1s cubic-bezier(.2,.7,.2,1) both}}'
            f'@keyframes up{{from{{opacity:0;transform:translateY(18px)}}}}{style}</style>{body}</svg>')


def fmt(n):
    return f"{n:,}"


# ------------------------------------------------------------------ hero
def render_hero():
    W, H = 1200, 560
    img = base64.b64encode(open(os.path.join(ASSETS, "src", "rider.webp"), "rb").read()).decode()
    body = f'''
<defs>
  <linearGradient id="fadeL" x1="0" x2="1"><stop offset="0" stop-color="#000"/><stop offset=".55" stop-color="#000" stop-opacity="0"/></linearGradient>
  <linearGradient id="fadeB" x1="0" y1="0" x2="0" y2="1"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000"/></linearGradient>
  <linearGradient id="fadeT" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset=".12" stop-color="#000" stop-opacity="0"/></linearGradient>
  <linearGradient id="silver" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#d2d2d7"/><stop offset="1" stop-color="#6e6e73"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" x2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-1.2 0;1.2 0;1.2 0" keyTimes="0;.35;1" dur="7s" repeatCount="indefinite"/>
  </linearGradient>
  <clipPath id="frame"><rect x="560" y="0" width="640" height="{H}"/></clipPath>
</defs>
<rect width="{W}" height="{H}" fill="{BG}"/>
<g clip-path="url(#frame)">
  <g class="art">
    <image href="data:image/webp;base64,{img}" x="680" y="-30" width="520" height="927" preserveAspectRatio="xMidYMin slice" opacity=".62"/>
  </g>
  <rect x="560" y="0" width="120" height="{H}" fill="#000"/><rect x="679" y="0" width="521" height="{H}" fill="url(#fadeL)"/>
  <rect x="560" y="0" width="640" height="{H}" fill="url(#fadeB)"/>
  <rect x="560" y="0" width="640" height="{H}" fill="url(#fadeT)"/>
  <rect x="1100" y="0" width="100" height="{H}" fill="url(#fadeL)" transform="rotate(180 1150 {H/2})"/>
</g>
<g class="up" style="animation-delay:.1s"><text x="80" y="200" class="eyebrow">nitinXjoshi</text></g>
<g class="up" style="animation-delay:.25s">
  <text x="76" y="290" class="h1" fill="url(#silver)">Built in</text>
  <text x="76" y="376" class="h1" fill="url(#silver)">the dark.</text>
  <text x="76" y="376" class="h1" fill="url(#sheen)" opacity=".35">the dark.</text>
</g>
<g class="up" style="animation-delay:.45s"><text x="80" y="432" class="sub">Systems, networks and the code between them.</text></g>
'''
    style = f'''.eyebrow{{font-size:21px;font-weight:600;fill:{MUTED};letter-spacing:.2px}}
.h1{{font-size:88px;font-weight:700;letter-spacing:-2.6px}}
.sub{{font-size:24px;font-weight:400;fill:{MUTED};letter-spacing:-.2px}}
.art{{animation:drift 24s ease-in-out infinite alternate;transform-origin:890px 300px}}
@keyframes drift{{from{{transform:scale(1)}}to{{transform:scale(1.06) translateY(-8px)}}}}'''
    return svg(W, H, body, style)


# ------------------------------------------------------------------ metrics
def tile(x, y, w, h, inner, delay):
    return (f'<g class="up" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="{TILE}"/>{inner}</g>')


def bar(x, y, w, frac, color, delay, h=6):
    full = max(w * frac, h)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{HAIR}"/>'
            f'<rect x="{x}" y="{y}" width="0" height="{h}" rx="{h/2}" fill="{color}">'
            f'<animate attributeName="width" from="0" to="{full:.1f}" begin="{delay:.2f}s" dur="1.4s" fill="freeze" '
            f'calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></rect>')


def render_metrics(d):
    gh, lc = d["github"], d["leetcode"]
    cur, longest = streaks(gh["days"])
    W, G = 1200, 16
    parts = [f'<rect width="{W}" height="100%" fill="{BG}"/>',
             '<defs>'
             '<linearGradient id="lcg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffd60a"/><stop offset="1" stop-color="#ff9f0a"/></linearGradient>'
             '<linearGradient id="blu" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#64d2ff"/><stop offset="1" stop-color="#0a84ff"/></linearGradient>'
             '<linearGradient id="vio" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#da8fff"/><stop offset="1" stop-color="#bf5af2"/></linearGradient>'
             '<linearGradient id="slv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#8e8e93"/></linearGradient>'
             '</defs>',
             f'<g class="up"><text x="4" y="62" class="sec">By the numbers.</text></g>']
    y0 = 100

    # --- LeetCode solved (wide)
    s, t = lc["solved"], lc["total"]
    inner = [f'<text x="48" y="{y0+62}" class="lab">LeetCode</text>',
             f'<text x="44" y="{y0+168}" class="huge" fill="url(#lcg)">{fmt(s["All"])}</text>',
             f'<text x="48" y="{y0+206}" class="cap">problems solved</text>']
    for i, (k, col) in enumerate((("Easy", "#30d158"), ("Medium", "#ffd60a"), ("Hard", "#ff453a"))):
        by = y0 + 84 + i * 66
        inner.append(f'<text x="420" y="{by}" class="sm">{k}</text>'
                     f'<text x="740" y="{by}" class="sm r"><tspan fill="{TXT}">{s[k]}</tspan> / {fmt(t[k])}</text>')
        inner.append(bar(420, by + 14, 320, s[k] / max(s["All"], 1), col, .6 + i * .15))
    inner.append(f'<text x="48" y="{y0+262}" class="fine">{sum(t[k] for k in ("Easy","Medium","Hard")):,} problems in the set · refreshed daily</text>')
    parts.append(tile(0, y0, 788, 300, "".join(inner), .1))

    # --- contest rating
    top = f'Top {lc["top"]:.0f}% worldwide' if lc.get("top") and lc["top"] < 40 else "Weekly & biweekly contests"
    inner = (f'<text x="{804+44}" y="{y0+62}" class="lab">Contest rating</text>'
             f'<text x="{804+40}" y="{y0+168}" class="huge" fill="url(#slv)">{fmt(lc["rating"])}</text>'
             f'<text x="{804+44}" y="{y0+206}" class="cap">{escape(top)}</text>'
             f'<text x="{804+44}" y="{y0+262}" class="fine">{lc["contests"]} contests attended</text>')
    parts.append(tile(804, y0, 396, 300, inner, .2))

    # --- row 2: three tiles
    y1 = y0 + 300 + G
    tw = (W - 2 * G) / 3
    row = [("Contributions", fmt(gh["contributions"]), "in the last year", "url(#blu)"),
           ("Streak", f"{cur}", f"day{'s' if cur != 1 else ''} current · {longest} longest", "url(#vio)"),
           ("Repositories", fmt(gh["repos"]), f'{fmt(gh["commits"])} commits this year' + (f' · {fmt(gh["stars"])} stars' if gh["stars"] else ''), "url(#slv)")]
    for i, (lab, big, cap, fill) in enumerate(row):
        x = i * (tw + G)
        inner = (f'<text x="{x+40}" y="{y1+58}" class="lab">{lab}</text>'
                 f'<text x="{x+37}" y="{y1+142}" class="big" fill="{fill}">{big}</text>'
                 f'<text x="{x+40}" y="{y1+180}" class="cap">{escape(cap)}</text>')
        parts.append(tile(x, y1, tw, 216, inner, .3 + i * .08))

    # --- languages
    y2 = y1 + 216 + G
    tot = sum(v for _, v in gh["languages"]) or 1
    langs = [kv for kv in gh["languages"] if kv[1] / tot >= 0.01][:6]
    tot = sum(v for _, v in langs) or 1
    cols = ["#0a84ff", "#bf5af2", "#ff9f0a", "#30d158", "#ff375f", "#64d2ff"]
    inner, bx, bw = [f'<text x="40" y="{y2+58}" class="lab">Languages</text>'], 40, W - 80
    for i, (name, v) in enumerate(langs):
        seg = bw * v / tot
        inner.append(f'<rect x="{bx:.1f}" y="{y2+84}" width="{max(seg-3,2):.1f}" height="10" rx="5" fill="{cols[i]}" class="seg" style="animation-delay:{.7+i*.08:.2f}s"/>')
        bx += seg
    lx = 40
    for i, (name, v) in enumerate(langs):
        label = f"{name} {100*v/tot:.0f}%"
        inner.append(f'<circle cx="{lx+5}" cy="{y2+131}" r="5" fill="{cols[i]}"/><text x="{lx+18}" y="{y2+137}" class="sm">{escape(label)}</text>')
        lx += 48 + len(label) * 8.2
    parts.append(tile(0, y2, W, 172, "".join(inner), .55))

    H = y2 + 172 + 8
    style = f'''.sec{{font-size:48px;font-weight:700;fill:{TXT};letter-spacing:-1.4px}}
.lab{{font-size:19px;font-weight:600;fill:{TXT};letter-spacing:-.2px}}
.huge{{font-size:104px;font-weight:700;letter-spacing:-4px}}
.big{{font-size:72px;font-weight:700;letter-spacing:-2.6px}}
.cap{{font-size:19px;fill:{MUTED};letter-spacing:-.2px}}
.sm{{font-size:16px;fill:{MUTED}}} .r{{text-anchor:end}}
.fine{{font-size:14px;fill:#6e6e73}}
.seg{{animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:left}}
@keyframes grow{{from{{transform:scaleX(0)}}}}'''
    return svg(W, H, "".join(parts).replace('height="100%"', f'height="{H}"'), style)


# ------------------------------------------------------------------ calendar
def render_calendar(d):
    gh = d["github"]
    days = gh["days"]
    first = dt.date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    mx = max((n for _, n in days), default=0) or 1
    levels = ["#1c1c1e", "#3a3a3c", "#636366", "#aeaeb2", "#f5f5f7"]
    W, cell, gap, top = 1200, 17, 5, 96
    cols = (len(days) + offset + 6) // 7
    left = (W - cols * (cell + gap) + gap) / 2
    cells, months, seen = [], [], set()
    for i, (date, n) in enumerate(days):
        k = i + offset
        c, r = divmod(k, 7)
        lvl = 0 if n == 0 else min(4, 1 + int(3 * n / mx))
        x, y = left + c * (cell + gap), top + r * (cell + gap)
        cells.append(f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="4.5" fill="{levels[lvl]}" '
                     f'class="c" style="animation-delay:{c*0.018:.3f}s"/>')
        dd = dt.date.fromisoformat(date)
        if dd.day <= 7 and r == 0 and (dd.year, dd.month) not in seen:
            seen.add((dd.year, dd.month))
            months.append(f'<text x="{x:.1f}" y="{top-14}" class="m">{dd.strftime("%b")}</text>')
    H = top + 7 * (cell + gap) + 40
    body = (f'<rect width="{W}" height="{H}" fill="{BG}"/>'
            f'<g class="up"><text x="4" y="46" class="sec">{fmt(gh["contributions"])} contributions.</text>'
            f'<text x="{W-4}" y="46" class="note">Last 12 months · updated {d["updated"]}</text></g>'
            + "".join(months) + "".join(cells))
    style = f'''.sec{{font-size:34px;font-weight:700;fill:{TXT};letter-spacing:-1px}}
.note{{font-size:15px;fill:{MUTED};text-anchor:end}} .m{{font-size:13px;fill:{MUTED}}}
.c{{animation:pop .6s ease-out both}} @keyframes pop{{from{{opacity:0}}}}'''
    return svg(W, H, body, style)


def main():
    data = load_data()
    for name, content in (("hero.svg", render_hero()), ("metrics.svg", render_metrics(data)),
                          ("contributions.svg", render_calendar(data))):
        open(os.path.join(ASSETS, name), "w").write(content)
        print("wrote", name)


if __name__ == "__main__":
    main()
