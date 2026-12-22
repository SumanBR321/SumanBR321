"""Redraws the profile images from live GitHub activity. Standard library only.

  python profile/update.py              fetch from GitHub (needs GITHUB_TOKEN), then draw
  python profile/update.py data.json    draw from a saved data file
"""
import datetime as dt, json, os, random, sys, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

# ---------- edit these ----------
USER = "SumanBR321"
NAME = "SUMAN B R"
ROLE = "Product development"
BIO = "I care about the whole product: the problem it solves, how it feels to use and the code behind it."
TOOLS = ["typescript", "react", "next.js", "tailwind", "python", "fastapi", "postgres", "docker"]
HIDE_REPOS = {USER}  # repos to leave out of "recent work"
HIDE_LANGS = {"CMake", "Jupyter Notebook", "Batchfile", "Dockerfile", "Procfile"}
UTC_OFFSET = 5.5  # your time zone in hours, so days change at your midnight
SLEEP_AFTER = 5  # days without a contribution before both cats fall asleep
# --------------------------------

HERE = Path(__file__).parent
G = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
ART = json.loads((HERE / "cat.json").read_text(encoding="utf-8"))
BG, LINE, DIM, TEXT, SAND, GREEN, AMBER, RUST, BLUE, ROSE = (
    "#0d1117", "#262c33", "#8a8577", "#b5ae9c", "#dccda6", "#86bb86", "#dba94f", "#d27f61", "#7fa9c4", "#c08aa6")
HEAT = ["#1a2026", "#2b4a3a", "#477a55", "#86b06a", "#d3cf74"]
HUES = [GREEN, AMBER, RUST, BLUE, ROSE, DIM]


# ---------- data ----------
def ask(query, token):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": "bearer " + token, "User-Agent": "profile-readme"})
    out = json.load(urllib.request.urlopen(req, timeout=60))
    if out.get("errors"):
        raise ValueError("; ".join(e.get("type") or "error" for e in out["errors"]))
    return out["data"]


def gql(query):
    """PROFILE_TOKEN can see private repos. If it is missing or expired, carry on with public data."""
    if os.environ.get("PROFILE_TOKEN"):
        try:
            return ask(query, os.environ["PROFILE_TOKEN"])
        except (urllib.error.HTTPError, ValueError) as e:
            print(f"::warning::PROFILE_TOKEN did not work ({e}). Private repos are left out until it is replaced.")
    return ask(query, os.environ["GITHUB_TOKEN"])


def branch_commits(repos, user_id, since):
    """GitHub's calendar only counts commits on a repo's default branch. This finds the rest: your commits
    on branches that are not merged yet. Copies left behind by a rebase or cherry-pick are counted once."""
    found, skipped = {}, 0
    for r in repos:
        if r["pushedAt"][:10] < since.isoformat(): continue
        where = f'repository(owner:{json.dumps(r["owner"]["login"])},name:{json.dumps(r["name"])})'
        try:
            repo = gql(f'{{{where}{{defaultBranchRef{{name}} refs(refPrefix:"refs/heads/",first:50){{nodes{{name}}}}}}}}')["repository"]
            main = (repo["defaultBranchRef"] or {}).get("name")
            heads = [b["name"] for b in repo["refs"]["nodes"] if b["name"] != main]
            if not main or not heads: continue
            fields = "nodes{oid messageHeadline author{date user{login}}}"
            compare = " ".join(f"b{i}:compare(headRef:{json.dumps(b)}){{commits(first:100){{{fields}}}}}" for i, b in enumerate(heads))
            ref = gql(f'''{{{where}{{defaultBranchRef{{{compare}
              target{{... on Commit{{history(first:100,since:"{since}T00:00:00Z",author:{{id:"{user_id}"}}){{{fields}}}}}}}}}}}}}''')["repository"]["defaultBranchRef"]
        except (urllib.error.HTTPError, ValueError, KeyError, TypeError):
            skipped += 1  # never print which one: it may be private
            continue
        key = lambda c: (c["author"]["date"], c["messageHeadline"])
        counted = {key(c) for c in ref["target"]["history"]["nodes"]}
        for i in range(len(heads)):
            for c in (ref[f"b{i}"] or {"commits": {"nodes": []}})["commits"]["nodes"]:
                mine = (c["author"]["user"] or {}).get("login") == USER
                if mine and key(c) not in counted and c["author"]["date"][:10] >= since.isoformat():
                    found[key(c)] = c["author"]["date"][:10]
    if skipped: print(f"::warning::Could not read the branches of {skipped} repo(s). PROFILE_TOKEN needs read access to Contents.")
    print(f"{len(found)} commits added from unmerged branches")
    return Counter(found.values())


def fetch():
    """Private repos count towards languages and recent work, but their names are dropped here,
    so they can never reach an image or a log."""
    zone = dt.timezone(dt.timedelta(hours=UTC_OFFSET))
    today = dt.datetime.now(zone).date()
    u = gql(f'''{{user(login:"{USER}"){{id
      contributionsCollection{{contributionCalendar{{weeks{{contributionDays{{date contributionCount}}}}}}}}
      repositories(first:100,ownerAffiliations:[OWNER,COLLABORATOR],isFork:false,orderBy:{{field:PUSHED_AT,direction:DESC}}){{
        nodes{{name owner{{login}} pushedAt isPrivate primaryLanguage{{name}} languages(first:20){{edges{{size node{{name}}}}}}}}}}}}}}''')["user"]
    days = {d["date"]: d["contributionCount"] for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"] if d["contributionCount"]}
    every = [r for r in u["repositories"]["nodes"] if r and r["pushedAt"]]
    for r in every:  # GitHub reports push times in UTC
        r["pushedAt"] = dt.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00")).astimezone(zone).isoformat()
    extra = branch_commits(every, u["id"], today - dt.timedelta(364))
    for d, n in extra.items():
        days[d] = days.get(d, 0) + n
    repos = [r for r in every if r["owner"]["login"] == USER]
    langs, cutoff = Counter(), (today - dt.timedelta(730)).isoformat()
    for r in repos:
        if r["pushedAt"][:10] >= cutoff:
            for e in r["languages"]["edges"]:
                langs[e["node"]["name"]] += e["size"]
    recent = []
    for r in repos:
        if r["name"] in HIDE_REPOS: continue
        date, lang = r["pushedAt"][:10], (r["primaryLanguage"] or {}).get("name")
        if not r["isPrivate"]:
            recent.append([date, r["name"], lang])
        elif recent and recent[-1][1].endswith(("private repo", "private repos")):  # several in a row share one line
            n = int((recent[-1][1].split()[0]).replace("private", "1")) + 1
            seen = [x for x in (recent[-1][2] or "").split(", ") if x]
            recent[-1][1:] = [f"{n} private repos", ", ".join(seen + [lang] * (bool(lang) and lang not in seen and len(seen) < 3))]
        else:
            recent.append([date, "private repo", lang])
    return dict(today=today.isoformat(), days=days, langs=langs.most_common(), recent=recent, extra=sum(extra.values()))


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
            f'<defs>{defs}</defs><style>{css}</style>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="8" fill="{BG}" stroke="{LINE}"/>{"".join(s.out)}</svg>', encoding="utf-8")


def wrap(t, n):
    rows = [""]
    for w in t.split():
        if len(rows[-1]) + len(w) + 1 > n and rows[-1]: rows.append("")
        rows[-1] = (rows[-1] + " " + w).strip()
    return rows


def coding_cat(s, x, y, scale, asleep):
    """A line-art cat in a hoodie. It nods to its music while code scrolls across its glasses."""
    code = "".join(f'<path d="M{104 + (i * 7) % 13} {70 + i * 7}h{10 + (i * 11) % 19}M{160 + (i * 5) % 11} {70 + i * 7}h{9 + (i * 13) % 21}"/>' for i in range(14))
    s.add(f'<clipPath id="g"><path d="M98 88H145L140 112L112 116L101 106ZM202 88H155L160 112L188 116L199 106Z"/></clipPath>'
          f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})" fill="none" stroke="{SAND}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
          '<path class="tl" d="M238 236C286 232 296 196 276 172"/>'
          '<path d="M106 150C78 160 58 184 50 238M194 150C222 160 242 184 250 238"/>'
          '<g class="nd">'
          '<path d="M124 46C138 34 162 34 176 46"/>'
          f'<path fill="{BG}" d="M93 84L84 16L130 54H170L216 16L207 84L208 112L186 144L162 158H138L114 144L92 112Z"/>'
          f'<path stroke="{DIM}" stroke-width="2" d="M99 60L95 36L112 50M201 60L205 36L188 50"/>'
          f'<rect x="76" y="78" width="16" height="38" rx="6" fill="{AMBER}" stroke="none"/><rect x="208" y="78" width="16" height="38" rx="6" fill="{AMBER}" stroke="none"/>'
          f'<g clip-path="url(#g)" stroke="{DIM if asleep else GREEN}" stroke-width="2.5"><g class="cd">{code}</g></g>'
          '<path d="M98 88H145L140 112L112 116L101 106ZM202 88H155L160 112L188 116L199 106ZM145 92H155"/>'
          '<path d="M145 127H155L150 133ZM150 133V138L161 141"/></g>'
          '<path d="M106 150C122 182 178 182 194 150M134 174V196M166 174V190"/>'
          f'<path fill="{BG}" d="M88 196H212Q218 196 219 202L225 238H75L81 202Q82 196 88 196Z"/><path d="M30 238H270"/></g>')
    s.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})">'); s.text(">", 141, 224, 20, GREEN, True, "m")
    s.add(f'<rect class="cu" x="151" y="221" width="13" height="3" fill="{GREEN}"/></g>')
    if asleep:
        for i, z in enumerate((14, 18, 23)):
            s.add(f'<g class="z z{i}">'); s.text("z", x + (232 + 16 * i) * scale, y + (72 - 20 * i) * scale, z, GREEN, True); s.add("</g>")
        return "@keyframes z{0%,100%{opacity:.15}50%{opacity:1}}.z{animation:z 3s ease-in-out infinite}.z1{animation-delay:.5s}.z2{animation-delay:1s}"
    return ("@keyframes nod{0%,100%{transform:none}50%{transform:translateY(4px)}}.nd{animation:nod .7s ease-in-out infinite}"
            "@keyframes code{to{transform:translateY(-42px)}}.cd{animation:code 5s linear infinite alternate}"
            "@keyframes cur{50%{opacity:0}}.cu{animation:cur 1.1s step-end infinite}"
            "@keyframes tail{0%,100%{transform:none}50%{transform:rotate(-7deg)}}.tl{transform-origin:238px 236px;animation:tail 3.4s ease-in-out infinite}")


def header(d, small):
    s, today = Svg(), dt.date.fromisoformat(d["today"])
    last = max((k for k, n in d["days"].items() if n), default=d["today"])
    asleep = (today - dt.date.fromisoformat(last)).days >= SLEEP_AFTER
    W, H = (440, 540) if small else (846, 290)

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
        about(24, 38, W - 48); css = coding_cat(s, 82, 292, .92, asleep)
    else:
        css = coding_cat(s, 34, 2, 1, asleep); about(384, 54, 434)
    s.save(f"header{'-small' * small}.svg", W, H, f"{NAME}. {ROLE}. {BIO} A line-drawn cat in glasses and headphones {'naps' if asleep else 'codes'} at a laptop.", css)


class Cat:
    """Lives on top of the heat map, and its mood follows the contributions below it.

    busy     contributed today or yesterday    potters about, taps cells, hops down into the map, takes one nap
    calm     2 days ago                        slower, sits and washes more, naps twice
    sleepy   3 days ago or more                mostly asleep, wakes for a short stroll
    asleep   SLEEP_AFTER days ago or more      does not get up

    An image on GitHub cannot run scripts, so the whole routine is worked out here and written as one long CSS loop.
    The same day and the same activity always give the same routine, so nothing is redrawn without a reason."""
    SPEED = 25  # pixels a second. This is how far its legs really step, so the paws do not slide
    PAINT = (AMBER, RUST, BLUE, ROSE)

    def __init__(c, seed, x0, step, weeks, idle, last=7):
        c.rng, c.x0, c.step, c.weeks, c.last = random.Random(seed), x0, step, weeks, last  # last: days so far this week
        c.mood = "asleep" if idle >= SLEEP_AFTER else "sleepy" if idle >= 3 else "calm" if idle == 2 else "busy"
        c.pace = 1 if c.mood == "busy" else .8
        c.t, c.dir, c.row = 0, 1, 0  # row 0 is the top edge, 1 to 6 are inside the map
        c.x = c.stand(c.rng.randint(weeks // 3, weeks * 2 // 3)) - 22
        c.pos, c.turns, c.lift, c.shown, c.cells, c.naps = [(0, c.x)], [(0, 1)], [(0, 0)], {}, [], []

    def stand(c, col): return c.x0 + col * c.step + 6

    def secs(c, low, high): return round(c.rng.uniform(low, high), 2)

    def show(c, pose, secs):
        c.shown.setdefault(pose, []).append((c.t, c.t + secs)); c.t += secs
        c.pos.append((c.t, c.x))

    def face(c, d):
        if d != c.dir: c.dir = d; c.turns.append((c.t, d))

    def turn(c, d):
        if d != c.dir: c.show("look", c.secs(.8, 1.4)); c.face(d)  # looks back before it turns round

    def go(c, x):
        if abs(x - c.x) < 2: return
        c.turn(1 if x > c.x else -1)
        secs = abs(x - c.x) / (c.SPEED * c.pace); c.x = x; c.show("walk", secs)

    def ahead(c, cols=0):
        """The column under the paw, or that many columns further on. None if that is off the map."""
        col = round((c.x + c.dir * 22 - c.x0 - 6) / c.step) + c.dir * cols
        return col if 0 <= col < c.weeks - (c.row >= c.last) else None

    def wander(c):
        """A short walk of random length, now and then a longer one. Any spot will do as a place to stop."""
        far = c.rng.random() < .25; cols = c.rng.randint(8, 16) if far and c.weeks > 40 else c.rng.randint(3, 7)
        d = c.dir if c.rng.random() < .6 else -c.dir
        if not 0 <= round((c.x + d * 22 - c.x0 - 6) / c.step) + d * cols < c.weeks - 1: d = -d
        col = min(max(round((c.x + d * 22 - c.x0 - 6) / c.step) + d * cols, 0), c.weeks - 2)
        c.go(c.stand(col) - d * 22)

    def tap(c):
        """Fills the one cell under the paw. Sometimes a second touch clears it, sometimes it is left to fade."""
        if c.ahead() is None: c.turn(-c.dir)
        col, row = c.ahead(), c.row
        c.show("tap1", c.secs(.5, .9)); on = c.t; c.show("tap2", .5); c.show("sit", c.secs(2.5, 5))
        again = c.rng.random() < .5
        if again: c.show("tap1", .6)
        c.cells.append((col, row, on, c.t, c.rng.choice(c.PAINT)))
        if again: c.show("tap2", .5)
        c.show("sit", c.secs(1.5, 4))

    def hop(c, row):
        """Jumps to another row, two columns along."""
        if c.ahead(2) is None: c.turn(-c.dir)
        c.show("crouch", c.secs(.9, 1.6)); a, b = c.row * c.step, row * c.step; secs = .5 + abs(b - a) / 200
        c.lift += [(c.t, a), (c.t + secs * .4, min(a, b) - 8), (c.t + secs, b)]
        c.x += c.dir * 2 * c.step; c.row = row; c.show("jump", secs); c.show("sit", c.secs(1, 2.5))

    def explore(c):
        """Climbs down to a random box in the map, plays with it, and climbs back out."""
        row = c.rng.randint(1, 6)
        if row > 3: c.hop(row // 2)
        c.hop(row); c.tap(); c.rest(c.rng.choice(("lick", "sit", "look")))
        if c.rng.random() < .4: c.wander(); c.tap()
        if row > 3: c.hop(row // 2)
        c.hop(0)

    def nap(c, secs):
        c.show("sit", c.secs(1.5, 3)); c.naps.append((c.t, c.t + secs, c.x + c.dir * 16)); c.show("nap", secs)
        c.show("stretch", c.secs(1.6, 2.4)); c.show("sit", c.secs(2, 4))

    def rest(c, kind):
        if kind == "lick":
            c.show("sit", c.secs(.8, 2)); c.show("lick", c.secs(3, 6))
            if c.rng.random() < .5: c.show("look", c.secs(.8, 1.6)); c.show("lick", c.secs(2, 4))
            c.show("sit", c.secs(1.5, 4))
        elif kind == "look": c.show("sit", c.secs(2, 4)); c.show("look", c.secs(1.2, 2.5)); c.show("sit", c.secs(2, 5))
        elif kind == "stretch": c.show("stretch", c.secs(1.8, 2.6)); c.show("sit", c.secs(2, 4))
        else: c.show("sit", c.secs(5, 11))

    def routine(c):
        home = c.x
        if c.mood == "asleep":
            c.naps.append((0, 24, c.x + 16)); c.show("nap", 24)
            return c
        if c.mood == "sleepy":
            c.naps.append((0, 30, c.x + 16)); c.show("nap", 30); acts = ["stretch", "lick", "sit"]; walks = 1
        elif c.mood == "calm": acts = ["lick", "sit", "look", "tap", "nap", "lick", "sit", "explore", "stretch", "nap"]; walks = 4
        else: acts = ["tap", "tap", "explore", "explore", "lick", "lick", "lick", "sit", "sit", "look", "stretch", "nap"]; walks = 6
        if c.mood != "sleepy": c.rng.shuffle(acts)
        walk = set(c.rng.sample(range(len(acts)), walks))
        for i, a in enumerate(acts):
            if i in walk: c.wander()
            if a == "nap": c.nap(c.secs(9, 14))
            elif a in ("tap", "explore"): getattr(c, a)()
            else: c.rest(a)
        c.go(home); c.x = home; c.turn(1); c.show("sit", c.secs(1.5, 3))
        return c

    def draw(c, s, y0):
        """Adds the cat and its lit cells to the drawing and returns the CSS that moves them."""
        T, css = c.t, []
        pc = lambda t: f"{min(max(t / T, 0), 1) * 100:.3f}%"

        def steps(name, spans, T=T, secs=T):
            ks = {0.0: 0}
            for a, b in spans: ks[round(b / T * 100, 3)] = 0
            for a, b in spans: ks[round(a / T * 100, 3)] = 1
            css.append(f"@keyframes {name}{{{''.join(f'{k}%{{opacity:{v}}}' for k, v in sorted(ks.items()))}}}.{name}{{animation:{name} {secs:.2f}s step-end infinite}}")
        for i, (col, row, on, off, colour) in enumerate(c.cells):  # a flat fill, exactly the size of the cell
            s.add(f'<rect class="q{i}" opacity="0" x="{c.x0 + col * c.step:.1f}" y="{y0 + row * c.step}" width="12" height="12" rx="2" fill="{colour}"/>')
            css.append(f"@keyframes q{i}{{0%,{pc(on)}{{opacity:0}}{pc(on + .15)},{pc(off)}{{opacity:1}}{pc(off + .3)},100%{{opacity:0}}}}.q{i}{{animation:q{i} {T:.2f}s linear infinite}}")
        for i, (a, b, x) in enumerate(c.naps):
            s.add(f'<g class="n{i}" opacity="0">')
            for k in range(3): s.add(f'<g class="z{k}">'); s.text("z", x + k * 9, y0 - 28 - k * 9, 11 + k * 2, GREEN, True); s.add("</g>")
            s.add("</g>"); steps(f"n{i}", [(a, b)])
        css.append("@keyframes zz{0%,100%{opacity:.1}50%{opacity:1}}" + "".join(f".z{k}{{animation:zz 2.4s ease-in-out {k * .4:.1f}s infinite}}" for k in range(3)))
        s.add(f'<g transform="translate(0 {y0 - 1})"><g class="cx" transform="translate({c.pos[0][1]:.1f} 0)"><g class="cy"><g class="cf">')
        for pose, spans in c.shown.items():
            s.add(f'<g class="m-{pose}"' + ("" if spans[0][0] == 0 else ' opacity="0"') + ">"); steps(f"m-{pose}", spans)
            frames = ART["poses"][pose]; length = max(b for f in frames for _, b in f["at"])
            beat = length / 100 / (c.pace if pose == "walk" else 1)
            for i, f in enumerate(frames):
                s.add(f'<g class="{pose}{i}"' + (' opacity="0"' if i else "") + f">{c.pixels(f)}</g>")
                if len(frames) > 1: steps(f"{pose}{i}", f["at"], length, beat)
            s.add("</g>")
        s.add("</g></g></g></g>")
        css.append(".cf{transform-origin:0 0}")
        path = lambda pts, f: "".join(f"{k}{{transform:{f(v)}}}" for k, v in {pc(t): v for t, v in pts}.items())
        css.append(f"@keyframes cx{{{path(c.pos, lambda v: f'translateX({v:.1f}px)')}}}.cx{{animation:cx {T:.2f}s linear infinite}}")
        css.append(f"@keyframes cy{{{path(c.lift + [(T, 0)], lambda v: f'translateY({v}px)')}}}.cy{{animation:cy {T:.2f}s ease-out infinite}}")
        css.append(f"@keyframes cf{{{path(c.turns + [(T, 1)], lambda v: f'scaleX({v})')}}}.cf{{animation:cf {T:.2f}s step-end infinite}}")
        return "".join(css)

    @staticmethod
    def pixels(f):
        """Turns rows of letters into one path per colour, joining neighbours so there are no seams."""
        out, p = [], ART["pixel"]
        for ink, colour in ART["ink"].items():
            d = ""
            for j, row in enumerate(f["rows"]):
                i = 0
                while i < len(row):
                    n = i
                    while n < len(row) and row[n] == ink: n += 1
                    if n > i: d += f"M{f['x'] + i} {f['y'] + j}h{n - i}v1h{i - n}z"
                    i = max(n, i + 1)
            if d: out.append(f'<path fill="{colour}" d="{d}"/>')
        return f'<g transform="scale({p})" shape-rendering="crispEdges">{"".join(out)}</g>'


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
    s.text(f"{total} contributions in the last {'6 months' if small else 'year'}" + (", all branches" if d.get("extra") else ""), x0, y, 13)
    if not small:
        e = W - x0; s.text("more", e, y, 12, DIM, anchor="r")
        for i, c in enumerate(HEAT): s.rect(e - 34 - (5 - i) * 15 - 3, y - 10, 12, 12, c, 2)
        s.text("less", e - 34 - 5 * 15 - 9, y, 12, DIM, anchor="r")
    idle = (today - dt.date.fromisoformat(max(days, default="2000-01-01"))).days
    cat = Cat(f"{today}/{sum(days.values())}", x0, step, weeks, idle, len(shown) - 7 * (weeks - 1)).routine(); css = cat.draw(s, y0)
    doing = {"asleep": "is fast asleep on top", "sleepy": "naps on top"}.get(cat.mood, "potters about, tapping cells, licking its paws and napping")
    s.save(f"activity{'-small' * small}.svg", W, y + 20, f"Contribution calendar: {total} contributions. A cat {doing}.", css)


def stats(d, small):
    s, today, days = Svg(), dt.date.fromisoformat(d["today"]), d["days"]
    W = 440 if small else 846
    cut = (today - dt.timedelta(364)).isoformat(); yr = {k: n for k, n in days.items() if k >= cut}

    def numbers(x, y, w):
        s.text("numbers", x, y, 14, SAND, True); s.text("last year", x + w, y, 12, DIM, anchor="r"); y += 32
        for n, v in (("contributions", sum(yr.values())), ("active days", sum(n > 0 for n in yr.values())),
                     ("longest streak", f"{streaks(yr)} days"), ("most in one day", max(yr.values(), default=0))):
            s.text(n, x, y, 14); s.text(f"{v:,}" if isinstance(v, int) else v, x + w, y, 14, SAND, True, "r"); y += 26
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
        for date, name, lang in d["recent"][:4]:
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
    s.save(f"stats{'-small' * small}.svg", W, round(H), f"Live GitHub stats. {sum(yr.values())} contributions in the last year, public and private. Top languages: {top}.")


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else fetch()
    for small in (False, True):
        header(data, small); activity(data, small); stats(data, small)
