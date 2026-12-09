#!/usr/bin/env python3
"""Build the animated SVG cards for the profile README from live GitHub data.

Needs GH_TOKEN (any token that can read the user's contribution calendar).
Writes assets/header.svg, assets/numbers.svg, assets/activity.svg,
assets/rhythm.svg and assets/footer.svg. Standard library only.
"""
import datetime as dt
import json
import math
import os
import urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "himanshu-soni57")
OUT = Path(__file__).resolve().parent.parent / "assets"

# Facts that GitHub cannot see (taken from himanshusoni.dev).
APPS_LIVE = 16

BG = "#030407"
CARD = "#0a0b0e"
LINE = "#1b1e26"
LIME = "#d4ff24"
PINK = "#ff6bb0"
MUTED = "#8b919c"
TEXT = "#e9ecef"
SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]


def collect():
    year = gql(
        """query($u:String!){ user(login:$u){ createdAt contributionsCollection{
          totalCommitContributions totalRepositoriesWithContributedCommits restrictedContributionsCount
          contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount weekday } } }
          commitContributionsByRepository(maxRepositories:100){
            repository{ primaryLanguage{ name } } contributions{ totalCount } } } } }""",
        u=USER,
    )["user"]
    cc = year["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]

    joined = dt.datetime.fromisoformat(year["createdAt"].replace("Z", "+00:00"))
    all_time = 0
    for y in range(joined.year, dt.date.today().year + 1):
        c = gql(
            """query($u:String!,$f:DateTime!,$t:DateTime!){ user(login:$u){
              contributionsCollection(from:$f,to:$t){ contributionCalendar{ totalContributions } } } }""",
            u=USER, f=f"{y}-01-01T00:00:00Z", t=f"{y}-12-31T23:59:59Z",
        )
        all_time += c["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    langs = {}
    for r in cc["commitContributionsByRepository"]:
        name = (r["repository"]["primaryLanguage"] or {}).get("name")
        if name:
            langs[name] = langs.get(name, 0) + r["contributions"]["totalCount"]

    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)

    weekday = [0] * 7
    for d in days:
        weekday[d["weekday"]] += d["contributionCount"]

    best = max(days, key=lambda d: d["contributionCount"])
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cc["contributionCalendar"]["weeks"]]
    week_start = [w["contributionDays"][0]["date"] for w in cc["contributionCalendar"]["weeks"]]

    return {
        "restricted": cc["restrictedContributionsCount"],
        "contrib": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "repos": cc["totalRepositoriesWithContributedCommits"],
        "active": sum(1 for d in days if d["contributionCount"]),
        "longest": longest,
        "best": best,
        "all_time": all_time,
        "joined": joined,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "weekday": weekday,
        "weekly": weekly,
        "week_start": week_start,
    }


# ---------- drawing helpers ----------

def wave_path(width, level, amp, wl, bottom):
    """A sine-like wave from x=0 to x=width+2*wl, filled down to `bottom`."""
    n = math.ceil((width + 2 * wl) / wl)
    d = f"M0 {level} "
    for i in range(n):
        x = i * wl
        d += f"Q{x + wl / 4:.1f} {level - amp} {x + wl / 2:.1f} {level} T{x + wl:.1f} {level} "
    return d + f"V{bottom} H0 Z"


_ids = iter(range(1, 10**6))


def wave(width, level, amp, wl, bottom, color, opacity, secs, reverse=False):
    cls = f"w{next(_ids)}"
    direction = "reverse" if reverse else "normal"
    css = (f".{cls}{{animation:{cls} {secs}s linear infinite {direction}}}"
           f"@keyframes {cls}{{from{{transform:translateX(0)}}to{{transform:translateX(-{wl}px)}}}}")
    path = f'<path class="{cls}" d="{wave_path(width, level, amp, wl, bottom)}" fill="{color}" fill-opacity="{opacity}"/>'
    return css, path


def svg(w, h, css, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
            f"<title>{title}</title><style>{css}</style>{body}</svg>\n")


def fmt(n):
    return f"{n:,}"


# ---------- cards ----------

def header():
    w, h = 1200, 330
    css, body = [], []
    for args in [(w, 268, 10, 300, h, LIME, 0.08, 11), (w, 282, 13, 380, h, PINK, 0.08, 15, True), (w, 296, 9, 240, h, LIME, 0.16, 8)]:
        c, p = wave(*args)
        css.append(c)
        body.append(p)

    # liquid inside the name: a wave that drifts sideways and slowly rises and falls
    c1, p1 = wave(w, 150, 9, 220, 260, LIME, 1, 4)
    c2, p2 = wave(w, 156, 7, 300, 260, PINK, 0.55, 6, True)
    css += [c1, c2, "@keyframes tide{0%,100%{transform:translateY(14px)}50%{transform:translateY(-20px)}}",
            ".tide{animation:tide 7s ease-in-out infinite}",
            "@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}",
            ".rise{opacity:0;animation:rise .9s ease-out .4s forwards}",
            "@keyframes blink{50%{opacity:0}}.cur{animation:blink 1s steps(1) infinite}"]
    name = (f'<text x="600" y="196" text-anchor="middle" font-family="{SANS}" font-size="118" '
            f'font-weight="900" letter-spacing="6">HIMANSHU SONI</text>')
    body.append(f'<clipPath id="name">{name}</clipPath>')
    body.append(f'<g fill="none" stroke="{LIME}" stroke-opacity=".35" stroke-width="1.5">{name}</g>')
    body.append(f'<g clip-path="url(#name)"><rect width="{w}" height="{h}" fill="{LIME}" fill-opacity=".05"/>'
                f'<g class="tide">{p2}{p1}</g></g>')
    body.append(f'<text x="44" y="52" font-family="{MONO}" font-size="16" fill="{LIME}">~/himanshu-soni57'
                f'<tspan fill="{MUTED}"> $ whoami</tspan><tspan class="cur" fill="{LIME}"> _</tspan></text>')
    body.append(f'<text class="rise" x="600" y="248" text-anchor="middle" font-family="{MONO}" font-size="19" fill="{TEXT}">'
                f'mern stack developer <tspan fill="{LIME}">·</tspan> jaipur, india <tspan fill="{LIME}">·</tspan> '
                f'mongo / express / react / node</text>')
    bg = f'<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>'
    return svg(w, h, "".join(css), f'<clipPath id="box"><rect width="{w}" height="{h}" rx="18"/></clipPath>'
               f'<g clip-path="url(#box)">{bg}{"".join(body)}</g>', "Himanshu Soni, MERN stack developer")


def numbers(s):
    items = [
        (fmt(s["contrib"]), "contributions", "last 12 months"),
        (fmt(s["commits"]), "commits", "last 12 months" + s["asof_note"]),
        (str(s["repos"]), "repositories", "committed to" + (s["asof_note"] or ", last 12 months")),
        (str(s["active"]), "active days", "in the last 12 months"),
        (fmt(s["all_time"]), "contributions", f"since joining, {s['joined']:%b %Y}"),
        (f'{s["longest"]} days', "longest streak", "something shipped every day"),
        (str(s["best"]["contributionCount"]), "in one day", f"best day, {dt.date.fromisoformat(s['best']['date']):%d %b %Y}"),
        (str(APPS_LIVE), "apps in production", "on my own server"),
    ]
    cols, cw, ch, gap, pad = 4, 270, 150, 20, 20
    w = pad * 2 + cols * cw + (cols - 1) * gap
    h = pad * 2 + 2 * ch + gap
    css = ["@keyframes in{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}",
           ".c{opacity:0;animation:in .7s ease-out forwards}"]
    body = [f'<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>']
    for i, (big, label, sub) in enumerate(items):
        x = pad + (i % cols) * (cw + gap)
        y = pad + (i // cols) * (ch + gap)
        level = 104 + (i % 3) * 8
        c1, p1 = wave(cw, level, 6, 120 + 20 * (i % 3), ch, LIME, 0.10, 5 + i % 4)
        c2, p2 = wave(cw, level + 8, 5, 170, ch, PINK, 0.07, 7 + i % 3, True)
        css += [c1, c2]
        body.append(
            f'<g transform="translate({x} {y})"><g class="c" style="animation-delay:{0.08 * i:.2f}s">'
            f'<clipPath id="k{i}"><rect width="{cw}" height="{ch}" rx="14"/></clipPath>'
            f'<g clip-path="url(#k{i})"><rect width="{cw}" height="{ch}" fill="{CARD}"/>{p2}{p1}</g>'
            f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="14" fill="none" stroke="{LINE}"/>'
            f'<text x="22" y="62" font-family="{SANS}" font-size="40" font-weight="800" fill="{LIME}">{big}</text>'
            f'<text x="22" y="92" font-family="{SANS}" font-size="17" font-weight="600" fill="{TEXT}">{label}</text>'
            f'<text x="22" y="116" font-family="{MONO}" font-size="12.5" fill="{MUTED}">{sub}</text></g></g>')
    return svg(w, h, "".join(css), "".join(body), "GitHub numbers")


def smooth(points, floor=10**9):
    d = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for i in range(len(points) - 1):
        p0 = points[max(i - 1, 0)]
        p1, p2 = points[i], points[i + 1]
        p3 = points[min(i + 2, len(points) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1 = (c1[0], min(c1[1], floor))
        c2 = (c2[0], min(c2[1], floor))
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


def activity(s):
    w, h = 1200, 330
    left, right, top, base = 40, 1160, 86, 270
    vals = s["weekly"]
    peak = max(vals) or 1
    step = (right - left) / (len(vals) - 1)
    pts = [(left + i * step, base - (v / peak) * (base - top)) for i, v in enumerate(vals)]
    line = smooth(pts, base)
    area = line + f" L{right} {base} L{left} {base} Z"
    pi = vals.index(peak)
    px, py = pts[pi]

    css = ["@keyframes draw{to{stroke-dashoffset:0}}",
           ".ln{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 3.2s ease-out forwards}",
           "@keyframes fill{from{opacity:0}to{opacity:1}}.ar{opacity:0;animation:fill 1.6s ease-out 1s forwards}",
           "@keyframes pulse{0%{r:5;opacity:1}100%{r:20;opacity:0}}.pl{animation:pulse 1.8s ease-out infinite}"]
    c1, p1 = wave(w, base - 6, 5, 160, base + 2, LIME, 0.12, 5)
    c2, p2 = wave(w, base - 2, 4, 230, base + 2, PINK, 0.10, 8, True)
    css += [c1, c2]

    months = []
    seen = set()
    for i, ws in enumerate(s["week_start"]):
        m = ws[:7]
        if m not in seen and i > 1:
            seen.add(m)
            months.append(f'<text x="{left + i * step:.0f}" y="300" font-family="{MONO}" font-size="12" fill="{MUTED}">'
                          f'{dt.date.fromisoformat(ws):%b}</text>')
    seen.clear()

    body = [
        f'<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>',
        '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{LIME}" stop-opacity=".45"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="area"><path d="{area}"/></clipPath></defs>',
        f'<text x="40" y="48" font-family="{SANS}" font-size="22" font-weight="800" fill="{TEXT}">Contributions per week</text>',
        f'<text x="40" y="70" font-family="{MONO}" font-size="13" fill="{MUTED}">last 12 months · public + private repos · '
        f'{fmt(s["contrib"])} total</text>',
        *[f'<line x1="{left}" x2="{right}" y1="{y:.0f}" y2="{y:.0f}" stroke="{LINE}"/>' for y in (top, (top + base) / 2, base)],
        f'<g class="ar"><path d="{area}" fill="url(#g)"/><g clip-path="url(#area)">{p2}{p1}</g></g>',
        f'<path class="ln" pathLength="1" d="{line}" fill="none" stroke="{LIME}" stroke-width="2.5" stroke-linejoin="round"/>',
        f'<circle class="pl" cx="{px:.1f}" cy="{py:.1f}" r="5" fill="none" stroke="{PINK}" stroke-width="2"/>',
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{PINK}"/>',
        f'<text x="{min(px, right - 150) - 10:.0f}" y="{py - 14:.0f}" text-anchor="end" font-family="{MONO}" font-size="13" '
        f'fill="{PINK}">peak week: {peak}</text>',
        *months,
    ]
    return svg(w, h, "".join(css), "".join(body), "Contributions per week, last 12 months")


def rhythm(s):
    w, h = 1200, 300
    css = ["@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}",
           ".bar{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow 1.2s cubic-bezier(.2,.8,.2,1) forwards}",
           "@keyframes slide{from{transform:scaleX(0)}to{transform:scaleX(1)}}",
           ".tube{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:slide 1.4s cubic-bezier(.2,.8,.2,1) forwards}"]
    body = [f'<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>']

    # left: languages by commits
    total = sum(n for _, n in s["langs"]) or 1
    langs = [(k, n) for k, n in s["langs"] if n / total >= 0.01][:4]
    colors = [LIME, PINK, "#7cc4ff", "#ffb347"]
    body.append(f'<text x="40" y="52" font-family="{SANS}" font-size="22" font-weight="800" fill="{TEXT}">What I commit in</text>')
    body.append(f'<text x="40" y="74" font-family="{MONO}" font-size="13" fill="{MUTED}">share of my commits, last 12 months{s["asof_note"]}</text>')
    tw = 480
    for i, (k, n) in enumerate(langs):
        y = 110 + i * 46
        pct = n / total
        c, p = wave(tw, 6, 3, 60, 22, "#000", 0.18, 3 + i)
        css.append(c)
        body.append(
            f'<text x="40" y="{y}" font-family="{SANS}" font-size="15" font-weight="600" fill="{TEXT}">{k}</text>'
            f'<text x="{40 + tw}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="14" fill="{colors[i]}">{pct:.0%}</text>'
            f'<g transform="translate(40 {y + 9})"><clipPath id="t{i}"><rect width="{tw}" height="16" rx="8"/></clipPath>'
            f'<g clip-path="url(#t{i})"><rect width="{tw}" height="16" fill="{CARD}"/>'
            f'<g class="tube" style="animation-delay:{0.15 * i:.2f}s"><svg width="{tw * pct:.1f}" height="16">'
            f'<rect width="100%" height="16" fill="{colors[i]}"/>{p}</svg></g></g>'
            f'<rect x=".5" y=".5" width="{tw - 1}" height="15" rx="7.5" fill="none" stroke="{LINE}"/></g>')

    # right: weekday rhythm
    names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    order = [1, 2, 3, 4, 5, 6, 0]
    top_day = max(range(7), key=lambda i: s["weekday"][i])
    peak = max(s["weekday"]) or 1
    x0, base, bh, bw, gap = 640, 250, 140, 54, 22
    body.append(f'<text x="{x0}" y="52" font-family="{SANS}" font-size="22" font-weight="800" fill="{TEXT}">When I ship</text>')
    body.append(f'<text x="{x0}" y="74" font-family="{MONO}" font-size="13" fill="{MUTED}">contributions by weekday · busiest: '
                f'{names[top_day]}</text>')
    for j, d in enumerate(order):
        v = s["weekday"][d]
        hh = max(4, bh * v / peak)
        x = x0 + j * (bw + gap)
        col = LIME if d == top_day else "#3a4150"
        c, p = wave(bw, 4, 3, 36, hh + 4, "#ffffff", 0.16 if d == top_day else 0.06, 2.5 + j * 0.3)
        css.append(c)
        body.append(
            f'<g class="bar" style="animation-delay:{0.07 * j:.2f}s"><svg x="{x}" y="{base - hh:.1f}" width="{bw}" height="{hh:.1f}">'
            f'<clipPath id="b{j}"><rect width="{bw}" height="{hh:.1f}" rx="8"/></clipPath>'
            f'<g clip-path="url(#b{j})"><rect width="{bw}" height="{hh:.1f}" fill="{col}"/>{p}</g></svg></g>'
            f'<text x="{x + bw / 2}" y="{base - hh - 8:.1f}" text-anchor="middle" font-family="{MONO}" font-size="12" '
            f'fill="{LIME if d == top_day else MUTED}">{v}</text>'
            f'<text x="{x + bw / 2}" y="{base + 22}" text-anchor="middle" font-family="{MONO}" font-size="12.5" fill="{MUTED}">{names[d]}</text>')
    return svg(w, h, "".join(css), "".join(body), "Languages and weekly rhythm")


def footer():
    w, h = 1200, 150
    css, body = [], []
    for args in [(w, 60, 12, 340, h, PINK, 0.10, 14, True), (w, 72, 10, 260, h, LIME, 0.12, 10), (w, 86, 8, 200, h, LIME, 0.14, 7)]:
        c, p = wave(*args)
        css.append(c)
        body.append(p)
    body.append(f'<text x="600" y="128" text-anchor="middle" font-family="{MONO}" font-size="17" fill="{TEXT}" font-weight="700">'
                f'himanshusoni.dev</text>')
    return svg(w, h, "".join(css), f'<clipPath id="box"><rect width="{w}" height="{h}" rx="18"/></clipPath>'
               f'<g clip-path="url(#box)"><rect width="{w}" height="{h}" fill="{BG}"/>{"".join(body)}</g>', "himanshusoni.dev")


def merge_private(s):
    """Commit counts, repo count and languages need a token that can see the private repos.

    A full token (restrictedContributionsCount == 0) refreshes the cache. The daily Action only has
    GITHUB_TOKEN, so it reuses the cached numbers and the cards say how old they are.
    Calendar numbers (contributions, streaks, weekdays, the weekly chart) stay live either way,
    because the profile shares private contribution counts.
    """
    cache = OUT / "private-stats.json"
    if s["restricted"] == 0:
        cache.write_text(json.dumps({"commits": s["commits"], "repos": s["repos"], "langs": s["langs"],
                                     "asof": dt.date.today().isoformat()}, indent=2) + "\n")
        s["asof_note"] = ""
    elif cache.exists():
        c = json.loads(cache.read_text())
        s.update(commits=c["commits"], repos=c["repos"], langs=c["langs"])
        s["asof_note"] = f" (as of {dt.date.fromisoformat(c['asof']):%b %Y})"
    else:
        raise SystemExit("token cannot see private repos and there is no private-stats.json yet")


def main():
    s = collect()
    OUT.mkdir(exist_ok=True)
    merge_private(s)
    OUT.mkdir(exist_ok=True)
    (OUT / "header.svg").write_text(header())
    (OUT / "numbers.svg").write_text(numbers(s))
    (OUT / "activity.svg").write_text(activity(s))
    (OUT / "rhythm.svg").write_text(rhythm(s))
    (OUT / "footer.svg").write_text(footer())
    print(json.dumps({k: v for k, v in s.items() if k not in ("weekly", "week_start")}, default=str))


if __name__ == "__main__":
    main()
