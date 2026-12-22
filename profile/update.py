"""Redraws the profile images from live GitHub activity. Standard library only.

  python profile/update.py              fetch from GitHub (needs GITHUB_TOKEN), then draw
  python profile/update.py data.json    draw from a saved data file
"""
import datetime as dt, json, os, sys, urllib.request
from collections import Counter
from pathlib import Path

# ---------- edit these ----------
USER = "SumanBR321"
NAME = "SUMAN B R"
ROLE = "Full-stack developer"
BIO = "I build web apps and data tools, from the database to the interface."
TOOLS = ["typescript", "react", "next.js", "tailwind", "python", "fastapi", "postgres", "docker"]
HIDE_REPOS = {USER, "LMS"}
HIDE_LANGS = {"CMake", "Jupyter Notebook", "Batchfile", "Dockerfile", "Procfile"}
SLEEP_AFTER = 10  # days without a contribution before the cat naps
# --------------------------------

HERE = Path(__file__).parent
G = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
BG, LINE, DIM, TEXT, SAND, GREEN, AMBER, RUST, BLUE, ROSE = (
    "#0d1117", "#262c33", "#8a8577", "#b5ae9c", "#dccda6", "#86bb86", "#dba94f", "#d27f61", "#7fa9c4", "#c08aa6")
HEAT = ["#1a2026", "#2b4a3a", "#477a55", "#86b06a", "#d3cf74"]
HUES = [GREEN, AMBER, RUST, BLUE, ROSE, DIM]


# ---------- data ----------
def gql(query):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"})
    out = json.load(urllib.request.urlopen(req, timeout=60))
    if out.get("errors"):
        raise SystemExit(f"GitHub API error: {out['errors']}")
    return out["data"]["user"]


def fetch():
    today = dt.datetime.now(dt.timezone.utc).date()
    created = int(gql(f'{{user(login:"{USER}"){{createdAt}}}}')["createdAt"][:4])
    fields = ("totalCommitContributions totalPullRequestContributions totalIssueContributions totalPullRequestReviewContributions "
              "contributionCalendar{weeks{contributionDays{date contributionCount}}}")
    spans = "".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{{fields}}} '
                    for y in range(created, today.year + 1))
    u = gql(f'''{{user(login:"{USER}"){{last:contributionsCollection{{{fields}}} {spans}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,orderBy:{{field:PUSHED_AT,direction:DESC}}){{
        nodes{{name pushedAt primaryLanguage{{name}} languages(first:20){{edges{{size node{{name}}}}}}}}}}}}}}''')
    years = [u[f"y{y}"] for y in range(created, today.year + 1)]
    days = {d["date"]: d["contributionCount"] for c in years + [u["last"]] for w in c["contributionCalendar"]["weeks"]
            for d in w["contributionDays"] if d["contributionCount"]}
    keys = dict(commits="totalCommitContributions", prs="totalPullRequestContributions",
                issues="totalIssueContributions", reviews="totalPullRequestReviewContributions")
    langs, cutoff = Counter(), (today - dt.timedelta(730)).isoformat()
    for r in u["repositories"]["nodes"]:
        if r["pushedAt"] and r["pushedAt"][:10] >= cutoff:
            for e in r["languages"]["edges"]:
                langs[e["node"]["name"]] += e["size"]
    return dict(today=today.isoformat(), days=days, langs=langs.most_common(),
                year={k: u["last"][f] for k, f in keys.items()}, all={k: sum(c[f] for c in years) for k, f in keys.items()},
                recent=[[r["pushedAt"][:10], r["name"], (r["primaryLanguage"] or {}).get("name")]
                        for r in u["repositories"]["nodes"] if r["pushedAt"]])


def streaks(days):
    """Longest run of consecutive active days."""
    best = run = 0
    prev = None
    for d in sorted(dt.date.fromisoformat(x) for x, n in days.items() if n):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, run), d
    return best


def ago(date, today):
    n = max(0, (today - dt.date.fromisoformat(date)).days)
    return "today" if n == 0 else "yesterday" if n == 1 else f"{n} days ago" if n < 60 else f"{n // 30} months ago"


# ---------- drawing ----------
class Svg:
    def __init__(s): s.out, s.used = [], set()

    def add(s, x): s.out.append(x)

    def text(s, t, x, y, size=14, fill=TEXT, bold=False, anchor="l"):
        """Text is drawn as shapes, so it looks the same on every device."""
        k, f = size / 1000, "b" if bold else "r"
        w = len(t) * .6 * size
        x -= w if anchor == "r" else w / 2 if anchor == "m" else 0
        uses = []
        for i, c in enumerate(t):
            if c == " ": continue
            if c not in G[f]: c = "?"
            s.used.add((f, c))
            uses.append(f'<use href="#{f}{ord(c)}" x="{i * 600}"/>')
        s.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:g} -{k:g})">{"".join(uses)}</g>')
        return x + w

    def rect(s, x, y, w, h, fill="none", rx=0, stroke=None, extra=""):
        s.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"' + (f' rx="{rx}"' if rx else "") +
              (f' stroke="{stroke}"' if stroke else "") + f"{extra}/>")

    def save(s, name, w, h, title, css=""):
        defs = "".join(f'<path id="{f}{ord(c)}" d="{G[f][c]}"/>' for f, c in sorted(s.used))
        (HERE / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t"><title id="t">{title}</title>'
            f'<defs>{defs}</defs><style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="8" fill="{BG}" stroke="{LINE}"/>{"".join(s.out)}</svg>', encoding="utf-8")


def wrap(t, n):
    rows = [""]
    for w in t.split():
        if len(rows[-1]) + len(w) + 1 > n and rows[-1]: rows.append("")
        rows[-1] = (rows[-1] + " " + w).strip()
    return rows


def coding_cat(s, x, y, scale, asleep):
    """A line-art cat behind a laptop. It types, blinks and flicks its tail."""
    eyes = ('<path d="M120 98q8 7 16 0M164 98q8 7 16 0"/>' if asleep else
            f'<g class="ey" fill="{SAND}" stroke="none"><ellipse cx="128" cy="98" rx="4.5" ry="6"/><ellipse cx="172" cy="98" rx="4.5" ry="6"/></g>')
    s.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})" fill="none" stroke="{SAND}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
          '<path class="tl" d="M232 214C268 214 284 186 270 160C262 145 268 130 282 130"/>'
          '<path d="M92 138C84 118 84 92 92 74L88 34L122 56C140 50 160 50 178 56L212 34L208 74C216 92 216 118 208 138"/>'
          f'{eyes}<path d="M146 112h8l-4 4zM150 116v4q-6 6 -12 2M150 120q6 6 12 2"/>'
          f'<path stroke="{DIM}" stroke-width="2" d="M76 106l-26 -5M76 116l-26 4M224 106l26 -5M224 116l26 4"/>'
          f'<rect x="70" y="138" width="160" height="98" rx="8" fill="{BG}"/>'
          f'<path class="pa" fill="{BG}" d="M46 236v-9a10 10 0 0 1 20 0v9"/><path class="pb" fill="{BG}" d="M234 236v-9a10 10 0 0 1 20 0v9"/>'
          '<path d="M34 236H266"/></g>')
    s.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})">'); s.text("</>", 150, 197, 30, GREEN, True, "m"); s.add("</g>")
    if asleep:
        for i, z in enumerate((14, 18, 23)):
            s.add(f'<g class="z z{i}">'); s.text("z", x + (228 + 18 * i) * scale, y + (76 - 20 * i) * scale, z, GREEN, True); s.add("</g>")
        return "@keyframes z{0%,100%{opacity:.15}50%{opacity:1}}.z{animation:z 3s ease-in-out infinite}.z1{animation-delay:.5s}.z2{animation-delay:1s}"
    return ("@keyframes tap{0%,100%{transform:none}50%{transform:translateY(-5px)}}.pa,.pb{animation:tap .42s ease-in-out infinite}.pb{animation-delay:-.21s}"
            "@keyframes blink{0%,94%,100%{transform:none}97%{transform:scaleY(.1)}}.ey{transform-origin:150px 98px;animation:blink 4.5s infinite}"
            "@keyframes tail{0%,100%{transform:none}50%{transform:rotate(9deg)}}.tl{transform-origin:232px 214px;animation:tail 3s ease-in-out infinite}")


def header(d, small):
    s, today = Svg(), dt.date.fromisoformat(d["today"])
    last = max((k for k, n in d["days"].items() if n), default=d["today"])
    asleep = (today - dt.date.fromisoformat(last)).days >= SLEEP_AFTER
    W, H = (440, 510) if small else (846, 290)

    def about(x, y, w):
        s.text("$ cat suman.md", x, y, 13, DIM)
        s.text(NAME, x, y + 42, 34, SAND, True)
        s.text(ROLE, x, y + 72, 16, AMBER, True); y += 102
        for r in wrap(BIO, int(w / 8.4)): s.text(r, x, y, 14); y += 23
        y += 4; cx = x
        for i, t in enumerate(TOOLS):
            tw = len(t) * 7.2 + 18
            if cx + tw > x + w: cx, y = x, y + 33
            s.rect(cx, y, tw, 25, stroke=LINE, rx=3); s.text(t, cx + 9, y + 17, 12, HUES[i % 5]); cx += tw + 8
    if small:
        about(24, 38, W - 48); css = coding_cat(s, 82, 262, .92, asleep)
    else:
        css = coding_cat(s, 34, 2, 1, asleep); about(384, 54, 434)
    s.save(f"header{'-small' * small}.svg", W, H, f"{NAME}. {ROLE}. {BIO} A line-drawn cat {'naps behind' if asleep else 'types on'} a laptop.", css)


KIT = dict(
    a="...........#..#.\n#..........####.\n#.........#####.\n##........##.##.\n.#..###########.\n.#############..\n..############..\n..###########...\n..#.#.....#.#...\n.#...#...#...#..",
    b="...........#..#.\n.#.........####.\n##........#####.\n#.........##.##.\n##..###########.\n.#############..\n..############..\n..###########...\n...##.....##....\n...#.......#....",
    c="......#..#.\n......####.\n......#.#.#\n......####.\n.....####..\n....#####..\n...######..\n#..######..\n##.######..\n.#######.#.",
    d="......#..#.\n......####.\n......#.#.#\n......####.\n.....####..\n....#####..\n#..######..\n##.######..\n.#.######..\n.#######.#.")


def kitten(s, key, x, base, px=2):
    rows = KIT[key].split("\n")
    s.add('<path shape-rendering="crispEdges" fill="%s" d="%s"/>' % (SAND, "".join(
        f"M{x + i * px:g} {base - (len(rows) - j) * px:g}h{px}v{px}h-{px}z" for j, r in enumerate(rows) for i, c in enumerate(r) if c == "#")))


def activity(d, small):
    s, today, days = Svg(), dt.date.fromisoformat(d["today"]), d["days"]
    W, weeks = (440, 26) if small else (846, 53)
    step = 15; x0 = (W - weeks * step + 3) / 2; y0 = 62
    start = today - dt.timedelta((today.weekday() + 1) % 7 + 7 * (weeks - 1))
    shown = [(start + dt.timedelta(i)) for i in range((today - start).days + 1)]
    vals = sorted(days.get(x.isoformat(), 0) for x in shown if days.get(x.isoformat()))
    q = [vals[int(len(vals) * f)] for f in (.25, .5, .75)] if vals else [1, 2, 3]
    month, lx = None, -99
    for i, x in enumerate(shown):
        n = days.get(x.isoformat(), 0); lv = 0 if not n else 1 + sum(n > t for t in q)
        cx, cy = x0 + i // 7 * step, y0 + i % 7 * step
        s.rect(cx, cy, 12, 12, HEAT[lv], 2)
        if i % 7 == 0 and x.month != month:
            if month is not None and cx - lx > 30: s.text(x.strftime("%b"), cx, y0 + 7 * step + 15, 12, DIM); lx = cx
            month = x.month
    total = sum(days.get(x.isoformat(), 0) for x in shown)
    y = y0 + 7 * step + 42
    s.text(f"{total} contributions in the last {'6 months' if small else 'year'}", x0, y, 13)
    if not small:
        e = W - x0; s.text("more", e, y, 12, DIM, anchor="r")
        for i, c in enumerate(HEAT): s.rect(e - 34 - (5 - i) * 15 - 3, y - 10, 12, 12, c, 2)
        s.text("less", e - 34 - 5 * 15 - 9, y, 12, DIM, anchor="r")
    end, dist = W - x0 - 26, W - x0 + 20
    s.add('<g class="w"><g class="wk"><g class="wa">'); kitten(s, "a", end - 6, y0 - 3); s.add('</g><g class="wb" opacity="0">'); kitten(s, "b", end - 6, y0 - 3)
    s.add('</g></g></g><g class="si"><g class="sa">'); kitten(s, "c", end, y0 - 3); s.add('</g><g class="sb" opacity="0">'); kitten(s, "d", end, y0 - 3); s.add("</g></g>")
    s.out.insert(0, f'<clipPath id="c"><rect width="{W}" height="400" rx="8"/></clipPath><style>.wk{{opacity:0}}</style><g clip-path="url(#c)">'); s.add("</g>")
    T = 9 if small else 14
    css = (f"@keyframes w{{from{{transform:translateX(-{dist:.0f}px)}}to{{transform:none}}}}@keyframes on{{0%{{opacity:1}}100%{{opacity:0}}}}@keyframes off{{0%{{opacity:0}}100%{{opacity:1}}}}"
           f"@keyframes p{{0%{{opacity:1}}50%{{opacity:0}}}}@keyframes r{{0%{{opacity:0}}50%{{opacity:1}}}}@keyframes u{{0%{{opacity:1}}70%{{opacity:0}}85%{{opacity:1}}}}@keyframes v{{0%{{opacity:0}}70%{{opacity:1}}85%{{opacity:0}}}}"
           f".w{{animation:w {T}s linear both}}.wk{{animation:on {T}s step-end both}}.si{{animation:off {T}s step-end both}}"
           ".wa{animation:p .5s step-end infinite}.wb{animation:r .5s step-end infinite}.sa{animation:u 3s step-end infinite}.sb{animation:v 3s step-end infinite}")
    s.save(f"activity{'-small' * small}.svg", W, y + 20, f"Contribution calendar: {total} contributions. A kitten walks along the top and sits down at today.", css)


def stats(d, small):
    s, today, days = Svg(), dt.date.fromisoformat(d["today"]), d["days"]
    W = 440 if small else 846
    cut = (today - dt.timedelta(364)).isoformat(); yr = {k: n for k, n in days.items() if k >= cut}

    def numbers(x, y, w):
        s.text("numbers", x, y, 14, SAND, True); s.text("year", x + w - 88, y, 12, DIM, anchor="r"); s.text("all time", x + w, y, 12, DIM, anchor="r"); y += 32
        rows = [(n, d["year"].get(k, 0), d["all"].get(k, 0)) for k, n in (("commits", "commits"), ("prs", "pull requests"), ("reviews", "reviews"), ("issues", "issues"))]
        rows = [r for r in rows if r[2]] + [("active days", sum(n > 0 for n in yr.values()), sum(n > 0 for n in days.values())), ("longest streak", streaks(yr), streaks(days))]
        for n, a, b in rows[:5]:
            s.text(n, x, y, 14); s.text(f"{a:,}", x + w - 88, y, 14, SAND, True, "r"); s.text(f"{b:,}", x + w, y, 14, SAND, True, "r"); y += 26
        return y

    def languages(x, y, w):
        s.text("languages", x, y, 14, SAND, True); s.text("last 2 years", x + w, y, 12, DIM, anchor="r")
        ls = [(k, v) for k, v in d["langs"] if k not in HIDE_LANGS]; tot = sum(v for _, v in ls) or 1
        top = ls[:5]; rest = sum(v for _, v in ls[5:])
        if rest: top.append(("other", rest))
        cx, y = x, y + 18; room = w - 2 * (len(top) - 1)
        for i, (k, v) in enumerate(top): s.rect(cx, y, room * v / tot, 10, HUES[i], 2); cx += room * v / tot + 2
        y += 40
        for i, (k, v) in enumerate(top):
            a, b = x + (i % 2) * w / 2, y + i // 2 * 28
            s.rect(a, b - 10, 10, 10, HUES[i], 2); e = s.text(k, a + 18, b, 14); s.text(f"{v / tot:.0%}", e + 8, b, 14, DIM)
        return y + (len(top) + 1) // 2 * 28

    def recent(x, y, w):
        s.text("recent work", x, y, 14, SAND, True); y += 32
        for date, name, lang in [r for r in d["recent"] if r[1] not in HIDE_REPOS][:4]:
            n = int((w - 105) / 8.4); s.text(name if len(name) <= n else name[:n - 2] + "..", x, y, 14); s.text(ago(date, today), x + w, y, 12, DIM, anchor="r")
            s.text(lang or "", x, y + 18, 12, DIM); y += 44
        return y

    def rhythm(x, y, w):
        s.text("weekly rhythm", x, y, 14, SAND, True); s.text("last year", x + w, y, 12, DIM, anchor="r")
        c = Counter(dt.date.fromisoformat(k).weekday() for k, n in yr.items() for _ in range(n)); m = max(c.values(), default=1) or 1
        base, bw = y + 154, 32; gap = (w - 7 * bw) / 6
        for i, t in enumerate("mon tue wed thu fri sat sun".split()):
            h = 104 * c[i] / m; bx = x + i * (bw + gap)
            if h: s.add(f'<path fill="{AMBER if c[i] == m else GREEN}" d="M{bx:.1f} {base}v-{max(h - 3, 0):.1f}q0 -3 3 -3h{bw - 6}q3 0 3 3v{max(h - 3, 0):.1f}z"/>')
            s.text(str(c[i]), bx + bw / 2, base - h - 7, 12, TEXT, anchor="m"); s.text(t, bx + bw / 2, base + 18, 12, DIM, anchor="m")
        s.rect(x, base, w, 1, LINE)
        return base + 36
    if small:
        y = 38
        for f in (numbers, languages, rhythm, recent): y = f(24, y, W - 48) + 24
        H = y - 18
    else:
        a, b, w = 28, 452, 366
        y = max(numbers(a, 40, w), languages(b, 40, w)) + 28; H = max(recent(a, y, w), rhythm(b, y, w)) + 2
    top = ", ".join(f"{k} {v / (sum(x for _, x in d['langs']) or 1):.0%}" for k, v in d["langs"][:3])
    s.save(f"stats{'-small' * small}.svg", W, round(H), f"Live GitHub stats. {d['year'].get('commits', 0)} commits in the last year. Top languages: {top}.")


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else fetch()
    for small in (False, True):
        header(data, small); activity(data, small); stats(data, small)
