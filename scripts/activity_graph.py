import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

USER = os.environ.get("GH_USER", "riavinod10")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT", "profile/activity-graph.svg")
DAYS = 31

W, H = 900, 340
L, R, T, B = 64, 28, 66, 58
BG, BORDER, GRID, AXIS = "#0d1117", "#30363d", "#1f2630", "#8b949e"
PINK, PURPLE, TITLE = "#f59cc2", "#a78bfa", "#f59cc2"


def fetch():
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=DAYS + 1)
    query = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": query, "variables": {"u": USER, "f": start.isoformat(), "t": end.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "activity-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    days.sort()
    return days[-DAYS:]


def nice_max(v):
    if v <= 4:
        return 4
    for step in (2, 5, 10, 20, 50, 100):
        if v <= step * 4:
            return step * 4
    return ((v // 100) + 1) * 100


def smooth(pts):
    if len(pts) < 2:
        return ""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        bottom = H - B
        c1 = (c1[0], min(c1[1], bottom))
        c2 = (c2[0], min(c2[1], bottom))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def render(days):
    counts = [c for _, c in days]
    ymax = nice_max(max(counts) if counts else 0)
    pw, ph = W - L - R, H - T - B
    n = len(days)
    xs = [L + pw * i / (n - 1) for i in range(n)]
    pts = [(xs[i], T + ph - ph * counts[i] / ymax) for i in range(n)]
    line = smooth(pts)
    area = f"{line} L{pts[-1][0]:.1f},{T + ph} L{pts[0][0]:.1f},{T + ph} Z"
    total = sum(counts)
    first = datetime.strptime(days[0][0], "%Y-%m-%d").strftime("%d %b")
    last = datetime.strptime(days[-1][0], "%Y-%m-%d").strftime("%d %b")

    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{USER} contribution graph">')
    o.append(f"""<defs>
<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{PINK}" stop-opacity=".45"/><stop offset=".6" stop-color="{PURPLE}" stop-opacity=".12"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></linearGradient>
<linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{PURPLE}"/><stop offset=".5" stop-color="{PINK}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>
<filter id="g" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="c"><rect x="{L}" y="{T - 10}" width="0" height="{ph + 20}"><animate attributeName="width" from="0" to="{pw + 10}" dur="2.2s" begin=".2s" fill="freeze" calcMode="spline" keySplines=".4 0 .2 1" keyTimes="0;1"/></rect></clipPath>
</defs>
<style>
text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
.t{{font-size:18px;font-weight:600;fill:{TITLE}}}
.s{{font-size:12px;fill:{AXIS}}}
.ax{{font-size:11px;fill:{AXIS}}}
.lb{{font-size:11px;fill:{AXIS};letter-spacing:.06em}}
.p{{opacity:0;animation:f .35s ease-out forwards}}
@keyframes f{{to{{opacity:1}}}}
</style>""")
    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{BG}" stroke="{BORDER}"/>')
    o.append(f'<text x="{W / 2}" y="34" text-anchor="middle" class="t">Ria\'s Contribution Graph</text>')
    o.append(f'<text x="{W / 2}" y="52" text-anchor="middle" class="s">{total} contributions · {first} – {last}</text>')
    for k in range(5):
        v = ymax * k / 4
        y = T + ph - ph * k / 4
        o.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W - R}" y2="{y:.1f}" stroke="{GRID}"/>')
        o.append(f'<text x="{L - 10}" y="{y + 4:.1f}" text-anchor="end" class="ax">{int(v)}</text>')
    for i, (ds, _) in enumerate(days):
        o.append(f'<line x1="{xs[i]:.1f}" y1="{T}" x2="{xs[i]:.1f}" y2="{T + ph}" stroke="{GRID}" stroke-opacity=".55"/>')
        o.append(f'<text x="{xs[i]:.1f}" y="{T + ph + 18}" text-anchor="middle" class="ax">{int(ds[-2:])}</text>')
    o.append(f'<text x="{L + pw / 2}" y="{H - 12}" text-anchor="middle" class="lb">DAYS</text>')
    o.append(f'<text transform="translate(20 {T + ph / 2}) rotate(-90)" text-anchor="middle" class="lb">CONTRIBUTIONS</text>')
    o.append(f'<g clip-path="url(#c)"><path d="{area}" fill="url(#a)"/><path d="{line}" fill="none" stroke="url(#l)" stroke-width="3" stroke-linecap="round" filter="url(#g)"/></g>')
    for i, (x, y) in enumerate(pts):
        delay = 0.2 + 2.2 * (x - L) / pw
        o.append(f'<circle class="p" style="animation-delay:{delay:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{BG}" stroke="{PINK if counts[i] else PURPLE}" stroke-width="2"/>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        import random
        random.seed(4)
        today = date.today()
        days = [((today - timedelta(days=DAYS - 1 - i)).isoformat(), random.choice([0, 0, 0, 1, 2, 3, 5, 8])) for i in range(DAYS)]
    else:
        days = fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(days))



if __name__ == "__main__":
    main()
