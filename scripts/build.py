"""Draws every card in cards/. `--live` first refreshes the data from the GitHub API."""
import base64, datetime as dt, io, json, os, sys, urllib.request
from xml.sax.saxutils import escape
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageOps, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = "AymaneLoussal"
BG, INK, RED, GREY = "#ececec", "#161616", "#a51116", "#6d6b66"

def path(*p): return os.path.join(ROOT, *p)

class Font:
    """Text is drawn as outlines, so it looks the same on every device."""
    def __init__(self, f):
        t = TTFont(path("fonts", f)); self.set = t.getGlyphSet(); self.cmap = t.getBestCmap(); self.em = t["head"].unitsPerEm
    def glyphs(self, s, size, track=0):
        x, k = 0, size / self.em
        for ch in s:
            g = self.set[self.cmap.get(ord(ch), ".notdef")]; pen = SVGPathPen(self.set); g.draw(pen)
            yield x, k, pen.getCommands(); x += g.width * k + track
    def width(self, s, size, track=0):
        return sum(self.set[self.cmap.get(ord(c), ".notdef")].width * size / self.em + track for c in s)
    def draw(self, s, x, y, size, fill=INK, track=0, anim=None, anchor="start"):
        if anchor == "end": x -= self.width(s, size, track)
        out = []
        for i, (dx, k, d) in enumerate(self.glyphs(s, size, track)):
            p = f'<path transform="translate({x+dx:.1f} {y}) scale({k:.5f} {-k:.5f})" d="{d}" fill="{fill}"/>'
            if anim is not None: p = f'<g class="t" style="animation-delay:{anim+i*.07:.2f}s">{p}</g>'
            out.append(p)
        return "".join(out)

HEAD = Font("Anton-Regular.ttf"); MONO = Font("mono.ttf")

CSS = """<style>.t{animation:t .35s steps(2) both}@keyframes t{from{opacity:0}}
.f{animation:f .8s ease-out both}@keyframes f{from{opacity:0;transform:translateY(10px)}}
.g{transform-box:fill-box;transform-origin:bottom;animation:g .9s ease-out both}@keyframes g{from{transform:scaleY(0)}}
.s{transform-box:fill-box;transform-origin:center;animation:s 24s linear infinite}@keyframes s{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"""

def save(name, w, h, body, label, inset=0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
           f'{CSS}<rect x="{inset}" y="6" width="{w-2*inset}" height="{h-12}" rx="14" fill="{BG}"/>{body}</svg>\n')
    open(path("cards", name + ".svg"), "w").write(svg)

def photo(f, w, h, center=(.5, .3)):
    im = ImageOps.fit(Image.open(path("photos", f)).convert("RGB"), (w*2, h*2), centering=center)
    im = ImageEnhance.Contrast(ImageOps.grayscale(im)).enhance(1.1); b = io.BytesIO(); im.save(b, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

def ascii_portrait(x, y, cols=104, size=6.2):
    src = Image.open(path("photos", "portrait.jpg")).convert("RGBA")
    im = ImageOps.grayscale(Image.alpha_composite(Image.new("RGBA", src.size, "white"), src).convert("RGB"))
    im = im.crop(ImageOps.invert(im).point(lambda v: 255 if v > 14 else 0).getbbox())
    im = im.crop((0, 0, im.width, int(im.height * .8)))
    cw, lh = size * .6, size * .98
    rows = round(im.height / im.width * cols * cw / lh)
    small = ImageEnhance.Contrast(im.resize((cols, rows), Image.LANCZOS)).enhance(1.25)
    ramp, out = "@%#W8&MBQ0OZmqdbkhao*+=~-:. ", []
    for r in range(rows):
        cells = []
        for c in range(cols):
            v = small.getpixel((c, r))
            if v < 238:
                v = (v / 238) ** .55
                cells.append((c, ramp[int(v * (len(ramp) - 3))]))
        if cells:
            xs = " ".join(f"{x+c*cw:.1f}" for c, _ in cells)
            out.append(f'<text class="t" style="animation-delay:{.4+r*.025:.2f}s" x="{xs}" y="{y+r*lh:.1f}">{escape("".join(ch for _, ch in cells))}</text>')
    return f'<g font-family="Menlo,Consolas,DejaVu Sans Mono,monospace" font-size="{size}" font-weight="700" fill="{INK}">{"".join(out)}</g>', rows * lh

def star(cx, cy, r):
    p = f"M{cx} {cy-r}Q{cx} {cy} {cx+r} {cy}Q{cx} {cy} {cx} {cy+r}Q{cx} {cy} {cx-r} {cy}Q{cx} {cy} {cx} {cy-r}Z"
    return f'<path class="s" d="{p}" fill="{RED}" opacity=".16"/>'

def hero():
    art, h = ascii_portrait(510, 40)
    H = max(480, int(h) + 60)
    b = star(520, 150, 170) + art
    b += f'<rect x="44" y="44" width="10" height="10" fill="{RED}"/>' + MONO.draw("FULL-STACK DEVELOPER · SAFI, MOROCCO", 66, 54, 13, GREY, 1)
    b += HEAD.draw("AYMANE", 40, 210, 132, RED, 1, anim=.1) + HEAD.draw("LOUSSAL", 40, 352, 132, RED, 1, anim=.6)
    b += HEAD.draw("THREE WORLDS. ONE IDENTITY.", 44, 394, 25, INK, 1.5, anim=1.2)
    for i, s in enumerate(["I build web apps and REST APIs in JavaScript and PHP.", "Studying at YouCode (UM6P), 2025-2027."]):
        b += MONO.draw(s, 44, 426 + i*20, 12.5, GREY)
    save("hero", 900, H, b, "Aymane Loussal, full-stack developer in Safi, Morocco. Three worlds, one identity.")

def stack():
    cols = [("LANGUAGES", "JavaScript TypeScript PHP Java C"), ("FRONTEND", "React Next.js Tailwind_CSS Vite Leaflet"),
            ("BACKEND", "Node.js Express NestJS Laravel REST_APIs"), ("DATA & TOOLS", "MongoDB PostgreSQL MySQL Docker GitHub_Actions")]
    b = HEAD.draw("THE STACK", 44, 66, 34, INK, 1)
    b += MONO.draw("EX-INTERN @ EPS EDUCATION · SUMMER 2026", 856, 62, 12, GREY, 1, anchor="end")
    for i, (t, items) in enumerate(cols):
        x = 44 + i*208
        g = f'<rect x="{x}" y="92" width="188" height="3" fill="{RED}"/>' + MONO.draw(t, x, 116, 12, RED, 1)
        for j, s in enumerate(items.split()):
            g += HEAD.draw(s.replace("_", " "), x, 154 + j*33, 22, INK, .6)
        b += f'<g class="f" style="animation-delay:{i*.15}s">{g}</g>'
    save("stack", 900, 320, b, "Stack: " + ", ".join(c[1].replace("_", " ") for c in cols))

def world(name, num, title, lines, img, center):
    b = f'<clipPath id="c"><rect x="14" y="16" width="272" height="250" rx="8"/></clipPath>'
    b += f'<image href="{photo(img, 272, 250, center)}" x="14" y="16" width="272" height="250" clip-path="url(#c)"/>'
    b += MONO.draw(num, 18, 294, 12, RED, 1) + HEAD.draw(title, 18, 332, 32, INK, 1)
    for i, s in enumerate(lines): b += MONO.draw(s, 18, 356 + i*17, 11, GREY)
    save("world-" + name, 300, 396, f'<g class="f">{b}</g>', f"{title}: {' '.join(lines)}", 4)

def title():
    save("title-work", 900, 90, HEAD.draw("SELECTED WORK", 44, 60, 36, RED, 1.5, anim=0) +
         MONO.draw("CLICK A CARD TO OPEN THE CODE", 856, 54, 12, GREY, 1, anchor="end"), "Selected work")

REPOS = [("geoassist", "GEOASSIST", ["Report site breakdowns and", "assign nearby technicians."], "REACT · EXPRESS · MONGODB"),
         ("toolshare", "TOOLSHARE", ["Equipment booking with", "three user roles."], "REACT · EXPRESS · DOCKER"),
         ("factoryflow", "FACTORYFLOW", ["Production management", "REST API and dashboards."], "NODE.JS · MONGODB"),
         ("ftmball", "FTMBALL", ["Football team manager:", "formations, matches, chat."], "LARAVEL · TAILWIND"),
         ("aetherion", "AETHERION", ["Card battle game against", "a rival AI."], "VANILLA JAVASCRIPT"),
         ("linkup", "LINKUP", ["Social network with posts", "and friend requests."], "LARAVEL · ALPINE.JS")]

def repos():
    for i, (slug, name, lines, tech) in enumerate(REPOS):
        b = MONO.draw(f"{i+1:02d}", 18, 40, 12, RED, 1) + MONO.draw("↗", 282, 40, 14, INK, anchor="end")
        b += HEAD.draw(name, 18, 82, 30, INK, 1)
        for j, s in enumerate(lines): b += MONO.draw(s, 18, 108 + j*17, 11.5, GREY)
        b += f'<rect x="18" y="142" width="32" height="3" fill="{RED}"/>' + MONO.draw(tech, 18, 166, 10.5, INK, .5)
        save("repo-" + slug, 300, 188, f'<g class="f" style="animation-delay:{(i%3)*.15}s">{b}</g>', f"{name}: {' '.join(lines)}", 4)

def fetch():
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    r = json.load(urllib.request.urlopen(req, timeout=30))
    weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    json.dump({"source": "GitHub", "updated": dt.date.today().isoformat(), "days": days}, open(path("data", "contributions.json"), "w"))

def activity():
    data = json.load(open(path("data", "contributions.json")))
    today = dt.date.fromisoformat(data["updated"]); days = data["days"]
    start = today - dt.timedelta(days=(today.weekday()+1) % 7 + 52*7)
    span = [start + dt.timedelta(i) for i in range((today-start).days + 1)]
    n = {d: days.get(d.isoformat(), 0) for d in span}
    shades = ["#dcdbd6", "#e0b4ac", "#cd6f66", RED, "#5f070b"]
    b = HEAD.draw("EVERY COMMIT COUNTS", 44, 62, 32, INK, 1) + MONO.draw("FROM " + data["source"].upper(), 856, 58, 12, GREY, 1, anchor="end")
    last = None
    for i, d in enumerate(span):
        w, r = divmod(i, 7); v = n[d]; lvl = 0 if not v else 1 if v < 3 else 2 if v < 6 else 3 if v < 10 else 4
        b += f'<rect class="t" style="animation-delay:{w*.02:.2f}s" x="{44+w*15.4:.1f}" y="{86+r*15.4:.1f}" width="12.4" height="12.4" rx="2.5" fill="{shades[lvl]}"/>'
        if r == 0 and d.month != last:
            if 0 < w < 51: b += MONO.draw(d.strftime("%b"), 44+w*15.4, 212, 11, GREY)
            last = d.month
    save("heatmap", 900, 232, b, "Commit calendar for the last year")

    months = {}
    for d in span: months[(d.year, d.month)] = months.get((d.year, d.month), 0) + n[d]
    months = list(months.items())[-12:]; top = max(v for _, v in months) or 1
    total = sum(n.values()); word = "CONTRIBUTIONS" if data["source"] == "GitHub" else "COMMITS"
    best = cur = 0
    for d in span:
        cur = cur + 1 if n[d] else 0; best = max(best, cur)
    b = MONO.draw("THE LAST 12 MONTHS", 44, 48, 12, GREY, 1) + HEAD.draw(f"{total:,} {word}", 44, 100, 44, RED, 1)
    for i, ((y, m), v) in enumerate(months):
        x, h = 44 + i*48, max(3, 130*v/top)
        b += f'<rect class="g" style="animation-delay:{i*.06:.2f}s" x="{x}" y="{270-h:.1f}" width="36" height="{h:.1f}" rx="3" fill="{RED if v == top else INK}"/>'
        b += MONO.draw(dt.date(y, m, 1).strftime("%b"), x+6, 292, 11, GREY)
    for i, (v, s) in enumerate([(sum(1 for v in n.values() if v), "active days"), (best, "days in the longest streak"), (max(n.values()), "on the busiest day")]):
        y = 82 + i*84
        b += HEAD.draw(str(v), 660, y, 44, INK, 1) + MONO.draw(s, 660, y+22, 11.5, GREY)
    save("activity", 900, 316, b, f"{total} {word.lower()} in the last 12 months")

if __name__ == "__main__":
    if "--live" in sys.argv: fetch()
    hero(); stack(); title(); repos(); activity()
    world("dev", "01", "DEVELOPMENT", ["Full-stack web apps", "and REST APIs."], "dev.webp", (0, 0))
    world("modeling", "02", "MODELING", ["In front of the camera,", "and behind it."], "modeling-02.jpg", (.5, .1))
    world("football", "03", "FOOTBALL", ["Winger / midfielder,", "Difaa Safi."], "football.jpg", (.5, .25))
