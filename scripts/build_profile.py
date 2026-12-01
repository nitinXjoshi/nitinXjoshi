#!/usr/bin/env python3
"""Render the profile SVGs: hero, link buttons, LeetCode + GitHub metrics, calendar.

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
W, G = 1200, 16
HALF = (W - G) / 2
PALETTE = ["#0a84ff", "#bf5af2", "#ff9f0a", "#30d158", "#ff375f", "#64d2ff"]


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


# ------------------------------------------------------------------ svg helpers
GRADS = ('<defs>'
         '<linearGradient id="lcg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffd60a"/><stop offset="1" stop-color="#ff9f0a"/></linearGradient>'
         '<linearGradient id="blu" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#64d2ff"/><stop offset="1" stop-color="#0a84ff"/></linearGradient>'
         '<linearGradient id="vio" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#da8fff"/><stop offset="1" stop-color="#bf5af2"/></linearGradient>'
         '<linearGradient id="grn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7cf29c"/><stop offset="1" stop-color="#30d158"/></linearGradient>'
         '<linearGradient id="slv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#8e8e93"/></linearGradient>'
         '<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff9f0a" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f0a" stop-opacity="0"/></linearGradient>'
         '</defs>')

BASE_STYLE = f'''.sec{{font-size:48px;font-weight:700;fill:{TXT};letter-spacing:-1.4px}}
.secsub{{font-size:21px;fill:{MUTED};letter-spacing:-.2px}}
.lab{{font-size:19px;font-weight:600;fill:{TXT};letter-spacing:-.2px}}
.huge{{font-size:104px;font-weight:700;letter-spacing:-4px}}
.big{{font-size:72px;font-weight:700;letter-spacing:-2.6px}}
.cap{{font-size:19px;fill:{MUTED};letter-spacing:-.2px}}
.sm{{font-size:16px;fill:{MUTED}}} .smw{{font-size:16px;fill:{TXT}}} .r{{text-anchor:end}} .mid{{text-anchor:middle}}
.fine{{font-size:14px;fill:#6e6e73}}
.seg{{animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:left}}
.col{{animation:rise 1.2s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:bottom}}
@keyframes grow{{from{{transform:scaleX(0)}}}} @keyframes rise{{from{{transform:scaleY(0)}}}}
.draw{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.2s .5s cubic-bezier(.4,0,.2,1) forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.pulse{{animation:pulse 2.4s ease-out infinite;transform-box:fill-box;transform-origin:center}}
@keyframes pulse{{from{{transform:scale(1);opacity:.6}}to{{transform:scale(3.2);opacity:0}}}}'''


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>text{{font-family:{FONT}}}'
            f'.up{{animation:up 1s cubic-bezier(.2,.7,.2,1) both}}'
            f'@keyframes up{{from{{opacity:0;transform:translateY(18px)}}}}{style}</style>{body}</svg>')


def fmt(n):
    return f"{n:,}"


def plural(n, word):
    return f"{fmt(n)} {word}{'' if n == 1 else 's'}"


def short(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def tile(x, y, w, h, inner, delay):
    return (f'<g class="up" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="26" fill="{TILE}"/>{inner}</g>')


def bar(x, y, w, frac, color, delay, h=6):
    full = max(w * frac, h)
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{HAIR}"/>'
            f'<rect x="{x:.1f}" y="{y}" width="{full:.1f}" height="{h}" rx="{h/2}" fill="{color}" class="seg" style="animation-delay:{delay:.2f}s"/>')


def stat(x, y, w, h, label, big, cap, fill, delay, fine=None):
    inner = (f'<text x="{x+40}" y="{y+58}" class="lab">{escape(label)}</text>'
             f'<text x="{x+37}" y="{y+142}" class="big" fill="{fill}">{escape(big)}</text>'
             f'<text x="{x+40}" y="{y+180}" class="cap">{escape(cap)}</text>')
    if fine:
        inner += f'<text x="{x+40}" y="{y+h-28}" class="fine">{escape(fine)}</text>'
    return tile(x, y, w, h, inner, delay)


def bar_list(x, y, w, h, label, items, color, delay, note=None):
    inner = [f'<text x="{x+40}" y="{y+58}" class="lab">{escape(label)}</text>']
    if note:
        inner.append(f'<text x="{x+w-40}" y="{y+58}" class="sm r">{escape(note)}</text>')
    mx = max((v for _, v in items), default=1) or 1
    for i, (name, v) in enumerate(items):
        by = y + 104 + i * 44
        inner.append(f'<text x="{x+40}" y="{by}" class="sm">{escape(short(name, 30))}</text>'
                     f'<text x="{x+w-40}" y="{by}" class="smw r">{fmt(v)}</text>')
        inner.append(bar(x + 40, by + 12, w - 80, v / mx, color, delay + .3 + i * .08, 5))
    return tile(x, y, w, h, "".join(inner), delay)


def split_bar(y, label, items, delay, unit="%"):
    tot = sum(v for _, v in items) or 1
    items = [kv for kv in items if kv[1] / tot >= 0.01][:6]
    tot = sum(v for _, v in items) or 1
    inner, bx, bw = [f'<text x="40" y="{y+58}" class="lab">{escape(label)}</text>'], 40, W - 80
    for i, (name, v) in enumerate(items):
        seg = bw * v / tot
        inner.append(f'<rect x="{bx:.1f}" y="{y+84}" width="{max(seg-3,2):.1f}" height="10" rx="5" fill="{PALETTE[i]}" '
                     f'class="seg" style="animation-delay:{delay+.15+i*.08:.2f}s"/>')
        bx += seg
    lx = 40
    for i, (name, v) in enumerate(items):
        text = f"{name} {100*v/tot:.0f}%" if unit == "%" else f"{name} {fmt(v)}"
        inner.append(f'<circle cx="{lx+5}" cy="{y+131}" r="5" fill="{PALETTE[i]}"/>'
                     f'<text x="{lx+18}" y="{y+137}" class="sm">{escape(text)}</text>')
        lx += 48 + len(text) * 8.2
    return tile(0, y, W, 172, "".join(inner), delay)


def heading(title, sub):
    return (f'<g class="up"><text x="4" y="62" class="sec">{escape(title)}</text>'
            f'<text x="{W-4}" y="62" class="secsub r">{escape(sub)}</text></g>')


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


# ------------------------------------------------------------------ link buttons
ICONS = {
    "github": "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12",
    "leetcode": "M13.483 0a1.374 1.374 0 0 0-.961.438L7.116 6.226l-3.854 4.126a5.266 5.266 0 0 0-1.209 2.104 5.35 5.35 0 0 0-.125.513 5.527 5.527 0 0 0 .062 2.362 5.83 5.83 0 0 0 .349 1.017 5.938 5.938 0 0 0 1.271 1.818l4.277 4.193.039.038c2.248 2.165 5.852 2.133 8.063-.074l2.396-2.392c.54-.54.54-1.414.003-1.955a1.378 1.378 0 0 0-1.951-.003l-2.396 2.392a3.021 3.021 0 0 1-4.205.038l-.02-.019-4.276-4.193c-.652-.64-.972-1.469-.948-2.263a2.68 2.68 0 0 1 .066-.523 2.545 2.545 0 0 1 .619-1.164L9.13 8.114c1.058-1.134 3.204-1.27 4.43-.278l3.501 2.831c.593.48 1.461.387 1.940-.207a1.384 1.384 0 0 0-.207-1.943l-3.5-2.831c-.8-.647-1.766-1.045-2.774-1.202l2.015-2.158A1.384 1.384 0 0 0 13.483 0zm-2.866 12.815a1.38 1.38 0 0 0-1.38 1.382 1.38 1.38 0 0 0 1.38 1.382H20.79a1.38 1.38 0 0 0 1.38-1.382 1.38 1.38 0 0 0-1.38-1.382z",
    "linkedin": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z",
}
BUTTONS = [("github", "GitHub", "@nitinXjoshi", "#f5f5f7"),
           ("leetcode", "LeetCode", "@Nitin_Joshi77", "#ffa116"),
           ("linkedin", "LinkedIn", "Connect", "#0a84ff")]


def render_button(key, title, handle, color):
    bw, bh = 360, 84
    body = (f'<rect x="1" y="1" width="{bw-2}" height="{bh-2}" rx="{(bh-2)/2}" fill="#1c1c1e" stroke="#3a3a3c"/>'
            f'<circle cx="44" cy="{bh/2}" r="24" fill="{color}" fill-opacity=".14"/>'
            f'<g transform="translate(32 {bh/2-12})"><path d="{ICONS[key]}" fill="{color}"/></g>'
            f'<text x="84" y="38" style="font-size:21px;font-weight:600;fill:{TXT};letter-spacing:-.3px">{title}</text>'
            f'<text x="84" y="61" style="font-size:15px;fill:{MUTED}">{escape(handle)}</text>'
            f'<path d="M{bw-44} {bh/2-8} l8 8 -8 8" fill="none" stroke="{MUTED}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" class="nudge"/>')
    style = '.nudge{animation:n 2.6s ease-in-out infinite} @keyframes n{50%{transform:translateX(4px)}}'
    return svg(bw, bh, body, style)


# ------------------------------------------------------------------ leetcode section
def render_leetcode(d):
    lc = d["leetcode"]
    s, t = lc["solved"], lc["total"]
    parts = [f'<rect width="{W}" height="HEIGHT" fill="{BG}"/>', GRADS,
             heading("LeetCode.", f"Live from @{LC_USER} · updated {d['updated']}")]
    y = 100

    # solved + difficulty
    inner = [f'<text x="48" y="{y+62}" class="lab">Problems solved</text>',
             f'<text x="44" y="{y+168}" class="huge" fill="url(#lcg)">{fmt(s["All"])}</text>',
             f'<text x="48" y="{y+206}" class="cap">of {fmt(t["All"])} on LeetCode</text>']
    for i, (k, col) in enumerate((("Easy", "#30d158"), ("Medium", "#ffd60a"), ("Hard", "#ff453a"))):
        by = y + 84 + i * 66
        inner.append(f'<text x="420" y="{by}" class="sm">{k}</text>'
                     f'<text x="740" y="{by}" class="sm r"><tspan fill="{TXT}">{s[k]}</tspan> / {fmt(t[k])}</text>')
        inner.append(bar(420, by + 14, 320, s[k] / max(s["All"], 1), col, .6 + i * .15))
    inner.append(f'<text x="48" y="{y+262}" class="fine">Global rank {fmt(lc["ranking"])}</text>')
    parts.append(tile(0, y, 788, 300, "".join(inner), .1))

    # acceptance ring
    acc = lc["ac_submissions"] / max(lc["submissions"], 1)
    cx, cy, r = 804 + 198, y + 140, 70
    circ = 2 * 3.14159 * r
    inner = (f'<text x="{804+44}" y="{y+62}" class="lab">Acceptance</text>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{HAIR}" stroke-width="12"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#grn)" stroke-width="12" stroke-linecap="round" '
             f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}" transform="rotate(-90 {cx} {cy})">'
             f'<animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{circ*(1-acc):.1f}" begin=".5s" dur="1.6s" fill="freeze" '
             f'calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></circle>'
             f'<text x="{cx}" y="{cy+14}" class="mid" style="font-size:40px;font-weight:700;letter-spacing:-1.5px;fill:{TXT}">{100*acc:.0f}%</text>'
             f'<text x="{804+44}" y="{y+262}" class="fine">{fmt(lc["ac_submissions"])} accepted of {fmt(lc["submissions"])} submissions</text>')
    parts.append(tile(804, y, 396, 300, inner, .2))

    # rating trend
    y += 300 + G
    hist = lc["history"]
    peak = max((h[2] for h in hist), default=lc["rating"])
    top = f'Top {lc["top"]:.0f}% worldwide' if lc.get("top") and lc["top"] < 40 else f'{lc["contests"]} contests · peak {fmt(peak)}'
    inner = [f'<text x="48" y="{y+62}" class="lab">Contest rating</text>',
             f'<text x="44" y="{y+168}" class="huge" fill="url(#slv)">{fmt(lc["rating"])}</text>',
             f'<text x="48" y="{y+206}" class="cap">{escape(top)}</text>']
    if len(hist) >= 2:
        x0, x1, ytop, ybot = 400, 748, y + 70, y + 220
        lo, hi = min(h[2] for h in hist) - 8, max(h[2] for h in hist) + 8
        pts = [(x0 + (x1 - x0) * i / (len(hist) - 1), ybot - (ybot - ytop) * (h[2] - lo) / (hi - lo)) for i, h in enumerate(hist)]
        line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        inner.append(f'<polygon points="{x0},{ybot} {line} {x1},{ybot}" fill="url(#area)" class="up" style="animation-delay:1.2s"/>')
        inner.append(f'<polyline points="{line}" fill="none" stroke="#ff9f0a" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" pathLength="1" class="draw"/>')
        for px, py in pts[:-1]:
            inner.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="#000" stroke="#ff9f0a" stroke-width="2"/>')
        lx, ly = pts[-1]
        inner.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="6" fill="#ff9f0a" class="pulse"/><circle cx="{lx:.1f}" cy="{ly:.1f}" r="6" fill="#ff9f0a"/>')
        first = dt.datetime.fromtimestamp(hist[0][1]).strftime("%b %Y")
        last = dt.datetime.fromtimestamp(hist[-1][1]).strftime("%b %Y")
        inner.append(f'<text x="{x0}" y="{y+262}" class="fine">{first}</text><text x="{x1}" y="{y+262}" class="fine r">{last}</text>')
    parts.append(tile(0, y, 788, 300, "".join(inner), .3))

    # activity
    parts.append(stat(804, y, 396, 300, "Active days", fmt(lc["active_days"]), f"since {lc['since']}", "url(#blu)", .4,
                      fine=f"Longest daily streak · {lc['max_streak']} days"))

    # topics + recent
    y += 300 + G
    parts.append(bar_list(0, y, HALF, 330, "Top topics", lc["tags"][:5], "#ff9f0a", .5, note="problems"))
    inner = [f'<text x="{HALF+G+40:.1f}" y="{y+58}" class="lab">Recently solved</text>']
    for i, (title, ts) in enumerate(lc["recent"][:5]):
        ry = y + 104 + i * 44
        when = dt.datetime.fromtimestamp(ts).strftime("%b %-d")
        inner.append(f'<circle cx="{HALF+G+46:.1f}" cy="{ry-5}" r="4" fill="#30d158"/>'
                     f'<text x="{HALF+G+62:.1f}" y="{ry}" class="smw">{escape(short(title, 44))}</text>'
                     f'<text x="{W-40}" y="{ry}" class="sm r">{when}</text>')
        if i < 4:
            inner.append(f'<rect x="{HALF+G+40:.1f}" y="{ry+18}" width="{HALF-80:.1f}" height="1" fill="{HAIR}"/>')
    parts.append(tile(HALF + G, y, HALF, 330, "".join(inner), .6))

    # languages
    y += 330 + G
    parts.append(split_bar(y, "Solved by language", lc["languages"], .7, unit="n"))
    H = y + 172 + 8
    return svg(W, H, "".join(parts).replace("HEIGHT", str(H)), BASE_STYLE)


# ------------------------------------------------------------------ github section
def render_github(d):
    gh = d["github"]
    cur, longest = streaks(gh["days"])
    parts = [f'<rect width="{W}" height="HEIGHT" fill="{BG}"/>', GRADS,
             heading("GitHub.", f"Last 12 months · updated {d['updated']}")]
    y = 100
    tw = (W - 2 * G) / 3
    parts.append(stat(0, y, tw, 250, "Contributions", fmt(gh["contributions"]), "in the last year", "url(#blu)", .1,
                      fine=f'{plural(gh["commits"], "commit")} · {plural(gh["prs"], "PR")} · {plural(gh["issues"], "issue")}'))
    parts.append(stat(tw + G, y, tw, 250, "Streak", str(cur), f"day{'s' if cur != 1 else ''} current", "url(#vio)", .2,
                      fine=f"Longest streak · {longest} days"))
    parts.append(stat(2 * (tw + G), y, tw, 250, "Repositories", fmt(gh["repos"]), "public", "url(#slv)", .3,
                      fine=f'{plural(gh["followers"], "follower")} · {plural(gh["stars"], "star")} · {plural(gh["forks"], "fork")}'))

    # weekday rhythm
    y += 250 + G
    wk = [0] * 7
    for date, n in gh["days"]:
        wk[(dt.date.fromisoformat(date).weekday() + 1) % 7] += n
    names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    best = max(range(7), key=lambda i: wk[i])
    mx = max(wk) or 1
    inner = [f'<text x="40" y="{y+58}" class="lab">Weekly rhythm</text>',
             f'<text x="{HALF-40:.1f}" y="{y+58}" class="sm r">Most active on {names[best]}s</text>']
    colw = (HALF - 80) / 7
    for i in range(7):
        bh = max(150 * wk[i] / mx, 6)
        bx = 40 + i * colw + colw * .2
        fill = "url(#blu)" if i == best else "#3a3a3c"
        inner.append(f'<rect x="{bx:.1f}" y="{y+270-bh:.1f}" width="{colw*.6:.1f}" height="{bh:.1f}" rx="8" fill="{fill}" '
                     f'class="col" style="animation-delay:{.4+i*.06:.2f}s"/>'
                     f'<text x="{bx+colw*.3:.1f}" y="{y+300}" class="sm mid">{names[i][0]}</text>')
    parts.append(tile(0, y, HALF, 330, "".join(inner), .4))
    parts.append(bar_list(HALF + G, y, HALF, 330, "Most active repositories", gh["top_repos"][:5], "#0a84ff", .5, note="commits"))

    y += 330 + G
    parts.append(split_bar(y, "Languages across repositories", gh["languages"], .6))
    H = y + 172 + 8
    return svg(W, H, "".join(parts).replace("HEIGHT", str(H)), BASE_STYLE)


# ------------------------------------------------------------------ calendar
def render_calendar(d):
    gh = d["github"]
    days = gh["days"]
    first = dt.date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    mx = max((n for _, n in days), default=0) or 1
    levels = ["#1c1c1e", "#3a3a3c", "#636366", "#aeaeb2", "#f5f5f7"]
    cell, gap, top = 17, 5, 96
    cols = (len(days) + offset + 6) // 7
    left = (W - cols * (cell + gap) + gap) / 2
    cells, months, seen = [], [], set()
    for i, (date, n) in enumerate(days):
        c, r = divmod(i + offset, 7)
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
    out = {"hero.svg": render_hero(), "leetcode.svg": render_leetcode(data),
           "github.svg": render_github(data), "contributions.svg": render_calendar(data)}
    for key, title, handle, color in BUTTONS:
        out[f"btn-{key}.svg"] = render_button(key, title, handle, color)
    for name, content in out.items():
        open(os.path.join(ASSETS, name), "w").write(content)
        print("wrote", name)


if __name__ == "__main__":
    main()
