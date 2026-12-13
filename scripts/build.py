"""Draws every card in cards/. `--live` first refreshes the data from the GitHub API."""
import base64, datetime as dt, io, json, os, sys, urllib.request
from xml.sax.saxutils import escape
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageOps, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = "AymaneLoussal"
PANEL, PAPER = "#161616", "#ececec"
THEMES = {
    "dark":  dict(BG="#161b22", INK="#f0efea", RED="#e5383f", GREY="#9da3ad", PANEL="#090c10", EMPTY="#262c36",
                  SHADES=["#5c2226", "#93292f", "#e5383f", "#ff8a8f"], SHINE=.07, OUT="cards/dark", DARK=True),
    "light": dict(BG="#ececec", INK="#161616", RED="#a51116", GREY="#6d6b66", PANEL="#161616", EMPTY="#dcdbd6",
                  SHADES=["#e0b4ac", "#cd6f66", "#a51116", "#5f070b"], SHINE=.28, OUT="cards/light", DARK=False),
}
globals().update(THEMES["dark"])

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
    def draw(self, s, x, y, size, fill=None, track=0, anim=None, anchor="start"):
        fill = fill or INK
        if anchor == "end": x -= self.width(s, size, track)
        out = []
        for i, (dx, k, d) in enumerate(self.glyphs(s, size, track)):
            p = f'<path transform="translate({x+dx:.1f} {y}) scale({k:.5f} {-k:.5f})" d="{d}" fill="{fill}"/>'
            if anim is not None: p = f'<g class="t" style="animation-delay:{anim+i*.07:.2f}s">{p}</g>'
            out.append(p)
        return "".join(out)

HEAD = Font("Anton-Regular.ttf"); MONO = Font("mono.ttf")

CSS = """<style>.draw{stroke-dasharray:1;animation:draw 4s ease-in-out infinite}@keyframes draw{0%{stroke-dashoffset:1}55%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:-1}}.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}@keyframes pulse{from{transform:scale(.4);opacity:1}to{transform:scale(2.4);opacity:0}}.blink{animation:blink 3s ease-in-out infinite}@keyframes blink{0%,100%{opacity:.15}40%,60%{opacity:1}}.drift{animation:drift 3s ease-in-out infinite alternate}@keyframes drift{to{transform:translate(var(--x),var(--y))}}.fill{transform-box:fill-box;transform-origin:left;animation:fill 3.6s ease-in-out infinite alternate}@keyframes fill{from{transform:scaleX(.12)}}.flip{transform-box:fill-box;transform-origin:center;animation:flip 4s ease-in-out infinite}@keyframes flip{0%,70%,100%{transform:scaleX(1)}85%{transform:scaleX(.05)}}.role{opacity:0;animation:role 9s linear infinite}@keyframes role{0%{opacity:0;transform:translateY(14px)}4%,29%{opacity:1;transform:none}33%,100%{opacity:0;transform:translateY(-14px)}}.t{animation:t .35s steps(2) both}@keyframes t{from{opacity:0}}
.f{animation:f .8s ease-out both}@keyframes f{from{opacity:0;transform:translateY(10px)}}
.g{transform-box:fill-box;transform-origin:bottom;animation:g .9s ease-out both}@keyframes g{from{transform:scaleY(0)}}
.s{transform-box:fill-box;transform-origin:center;animation:s 24s linear infinite}@keyframes s{to{transform:rotate(360deg)}}
.rise{animation:rise .9s cubic-bezier(.16,1,.3,1) both}@keyframes rise{from{transform:translateY(150px)}}
.wipe{transform-box:fill-box;animation:wipe 1s cubic-bezier(.77,0,.18,1) both}@keyframes wipe{from{transform:scaleX(0)}}
.lift{transform-box:fill-box;transform-origin:top;animation:lift 1.1s cubic-bezier(.77,0,.18,1) both}@keyframes lift{to{transform:scaleY(0)}}
.scan{animation:scan 5s ease-in-out 2.4s infinite both}@keyframes scan{0%{transform:translateY(0);opacity:0}5%,55%{opacity:1}60%,100%{transform:translateY(var(--d));opacity:0}}
.run{animation:run 22s linear infinite}@keyframes run{to{transform:translateX(var(--d))}}
.zoom{transform-box:fill-box;transform-origin:center;animation:zoom 12s ease-in-out infinite alternate}@keyframes zoom{to{transform:scale(1.14)}}
.shine{animation:shine 6s ease-in-out infinite both}@keyframes shine{0%,60%{transform:translateX(-160px) skewX(-18deg)}90%,100%{transform:translateX(1000px) skewX(-18deg)}}
.hot{opacity:0;animation:hot 7.5s linear infinite}@keyframes hot{0%,14%{opacity:1}20%,100%{opacity:0}}
.wave{animation:wave 6s ease-in-out infinite}@keyframes wave{0%,12%,100%{opacity:1}6%{opacity:.35}}
.nudge{animation:nudge 1.8s ease-in-out infinite}@keyframes nudge{50%{transform:translate(4px,-4px)}}
.roll{animation:roll 9s ease-in-out infinite alternate}@keyframes roll{to{transform:translateX(var(--d))}}
.spin{transform-box:fill-box;transform-origin:center;animation:s 2.2s linear infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.scan,.lift,.shine,.hot,.mv{display:none}.draw{stroke-dasharray:none}.role1{opacity:1}}</style>"""

def save(name, w, h, body, label, inset=0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
           f'{CSS}<rect x="{inset}" y="6" width="{w-2*inset}" height="{h-12}" rx="14" fill="{BG}"/>{body}</svg>\n')
    open(path(OUT, name + ".svg"), "w").write(svg)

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
                if DARK: v = .8 * (1 - v)
                cells.append((c, ramp[int(v * (len(ramp) - 3))]))
        if cells:
            xs = " ".join(f"{x+c*cw:.1f}" for c, _ in cells)
            out.append(f'<text class="t" style="animation-delay:{.4+r*.025:.2f}s" x="{xs}" y="{y+r*lh:.1f}">{escape("".join(ch for _, ch in cells))}</text>')
    return f'<g font-family="Menlo,Consolas,DejaVu Sans Mono,monospace" font-size="{size}" font-weight="700" fill="{INK}">{"".join(out)}</g>', rows * lh

def rise(font, text, x, y, size, fill, delay, track=1):
    """Letters slide up one by one from behind a mask."""
    cid = f"m{int(y)}"; out = f'<clipPath id="{cid}"><rect x="0" y="{y-size*1.12:.0f}" width="900" height="{size*1.17:.0f}"/></clipPath><g clip-path="url(#{cid})">'
    for i, ch in enumerate(text):
        out += f'<g class="rise" style="animation-delay:{delay+i*.07:.2f}s">{font.draw(ch, x, y, size, fill)}</g>'
        x += font.width(ch, size, track)
    return out + "</g>"

def shine(w, h, delay=0, y=6):
    cid = f"sh{w}{h}"
    return (f'<clipPath id="{cid}"><rect x="4" y="{y}" width="{w-8}" height="{h-12}" rx="14"/></clipPath><g clip-path="url(#{cid})">'
            f'<rect class="shine" style="animation-delay:{delay}s" x="0" y="0" width="90" height="{h}" fill="#fff" opacity="{SHINE}"/></g>')

def star(cx, cy, r):
    p = f"M{cx} {cy-r}Q{cx} {cy} {cx+r} {cy}Q{cx} {cy} {cx} {cy+r}Q{cx} {cy} {cx-r} {cy}Q{cx} {cy} {cx} {cy-r}Z"
    return f'<path class="s" d="{p}" fill="{RED}" opacity=".16"/>'

def hero():
    art, h = ascii_portrait(510, 40)
    H = max(480, int(h) + 60) + 52
    b = "".join(f'<path d="M{x} 6V{H-58}" stroke="{INK}" opacity=".05"/>' for x in range(60, 900, 60))
    b += star(520, 150, 170) + art
    b += f'<rect x="44" y="44" width="10" height="10" fill="{RED}"/>' + MONO.draw("FULL-STACK DEVELOPER · SAFI, MOROCCO", 66, 54, 13, GREY, 1)
    b += rise(HEAD, "AYMANE", 40, 210, 132, RED, .2) + rise(HEAD, "LOUSSAL", 40, 352, 132, RED, .65)
    b += HEAD.draw("THREE WORLDS. ONE IDENTITY.", 44, 394, 25, INK, 1.5, anim=1.2)
    for i, s in enumerate(["REST APIs.", "full-stack web apps.", "browser games."]):
        b += f'<g class="role role{i+1}" style="animation-delay:{i*3}s">{HEAD.draw(s.upper(), 44 + HEAD.width("I BUILD ", 24, 1), 436, 24, RED, 1)}</g>'
    b += HEAD.draw("I BUILD ", 44, 436, 24, INK, 1) + MONO.draw("Studying at YouCode (UM6P), 2025-2027.", 44, 464, 12.5, GREY)
    b += f'<g class="scan" style="--d:{h:.0f}px"><rect x="505" y="34" width="360" height="22" fill="{RED}" opacity=".12"/><rect x="505" y="55" width="360" height="2" fill="{RED}"/></g>'
    words = "JAVASCRIPT  ✦  TYPESCRIPT  ✦  REACT  ✦  NODE.JS  ✦  LARAVEL  ✦  MONGODB  ✦  DOCKER  ✦  "
    words = words.replace("✦", "/"); L = HEAD.width(words, 22, 2)
    b += f'<rect x="0" y="{H-58}" width="900" height="44" fill="{INK}"/><g class="run" style="--d:-{L:.0f}px">'
    b += HEAD.draw(words, 20, H-28, 22, BG, 2) + HEAD.draw(words, 20+L, H-28, 22, BG, 2) + HEAD.draw(words, 20+2*L, H-28, 22, BG, 2) + "</g>"
    save("hero", 900, H, b, "Aymane Loussal, full-stack developer in Safi, Morocco. Three worlds, one identity.")

def stack():
    cols = [("LANGUAGES", "JavaScript TypeScript PHP Java C"), ("FRONTEND", "React Next.js Tailwind_CSS Vite Leaflet"),
            ("BACKEND", "Node.js Express NestJS Laravel REST_APIs"), ("DATA & TOOLS", "MongoDB PostgreSQL MySQL Docker GitHub_Actions")]
    b = HEAD.draw("THE STACK", 44, 66, 34, INK, 1)
    b += MONO.draw("EX-INTERN @ EPS EDUCATION · SUMMER 2026", 856, 62, 12, GREY, 1, anchor="end")
    for i, (t, items) in enumerate(cols):
        x = 44 + i*208
        g = f'<rect class="wipe" style="animation-delay:{.2+i*.15}s" x="{x}" y="92" width="188" height="3" fill="{RED}"/>' + MONO.draw(t, x, 116, 12, RED, 1)
        for j, s in enumerate(items.split()):
            word = s.replace("_", " "); y = 154 + j*33
            g += f'<g class="f" style="animation-delay:{.4+i*.12+j*.09:.2f}s">{HEAD.draw(word, x, y, 22, INK, .6)}'
            g += f'<g class="hot" style="animation-delay:{2+j*1.5+i*.25:.2f}s">{HEAD.draw(word, x, y, 22, RED, .6)}</g></g>'
        b += f'<g class="f" style="animation-delay:{i*.15}s">{g}</g>'
    save("stack", 900, 320, b, "Stack: " + ", ".join(c[1].replace("_", " ") for c in cols))

def world(name, num, title, lines, img, center):
    b = f'<clipPath id="c"><rect x="14" y="16" width="272" height="250" rx="8"/></clipPath>'
    b += f'<image href="{photo(img, 272, 250, center)}" x="14" y="16" width="272" height="250" class="zoom"/>'
    b = b.replace('<image ', '<g clip-path="url(#c)"><image ') + f'<rect class="lift" style="animation-delay:{int(num)*.25}s" x="14" y="16" width="272" height="250" fill="{RED}"/></g>'
    b += MONO.draw(num, 18, 294, 12, RED, 1) + HEAD.draw(title, 18, 332, 32, INK, 1)
    for i, s in enumerate(lines): b += MONO.draw(s, 18, 356 + i*17, 11, GREY)
    save("world-" + name, 300, 396, b + shine(300, 396, int(num)*.5), f"{title}: {' '.join(lines)}", 4)

def title():
    w = HEAD.width("SELECTED WORK", 36, 1.5)
    save("title-work", 900, 90, HEAD.draw("SELECTED WORK", 44, 60, 36, RED, 1.5, anim=0) + f'<rect class="wipe" style="animation-delay:.9s" x="44" y="70" width="{w:.0f}" height="4" fill="{INK}"/>' +
         MONO.draw("CLICK A CARD TO OPEN THE CODE", 856, 54, 12, GREY, 1, anchor="end"), "Selected work")

REPOS = [("geoassist", "GEOASSIST", ["Report site breakdowns and", "assign nearby technicians."], "REACT · EXPRESS · MONGODB"),
         ("toolshare", "TOOLSHARE", ["Equipment booking with", "three user roles."], "REACT · EXPRESS · DOCKER"),
         ("factoryflow", "FACTORYFLOW", ["Production management", "REST API and dashboards."], "NODE.JS · MONGODB"),
         ("ftmball", "FTMBALL", ["Football team manager:", "formations, matches, chat."], "LARAVEL · TAILWIND"),
         ("aetherion", "AETHERION", ["Card battle game against", "a rival AI."], "VANILLA JAVASCRIPT"),
         ("linkup", "LINKUP", ["Social network with posts", "and friend requests."], "LARAVEL · ALPINE.JS")]

def repos():
    for i, (slug, name, lines, tech) in enumerate(REPOS):
        b = illustration(slug) + MONO.draw(f"{i+1:02d}", 18, 138, 12, RED, 1) + f'<g class="nudge">{MONO.draw("↗", 430, 140, 16, INK, anchor="end")}</g>'
        b += HEAD.draw(name, 18, 176, 34, INK, 1)
        b += MONO.draw(" ".join(lines), 18, 200, 11.5, GREY)
        b += f'<rect class="wipe" style="animation-delay:.6s" x="18" y="213" width="32" height="3" fill="{RED}"/>' + MONO.draw(tech, 60, 219, 10.5, INK, .5)
        save("project-" + slug, 450, 240, b + shine(450, 240, i*.5), f"{name}: {' '.join(lines)}", 4)

def tactics():
    """A request drawn as a football move."""
    W, H = 900, 430
    b = f'<rect x="0" y="6" width="{W}" height="{H-12}" rx="14" fill="{PANEL}"/>'
    b += HEAD.draw("HOW I PLAY A REQUEST", 44, 60, 32, PAPER, 1) + MONO.draw("TACTICS BOARD", 856, 56, 12, "#9b9892", 2, anchor="end")
    line = 'fill="none" stroke="#ececec" stroke-opacity=".22" stroke-width="2"'
    b += (f'<rect x="44" y="84" width="812" height="312" {line}/><path d="M450 84V396" {line}/><circle cx="450" cy="240" r="56" {line}/>'
          f'<rect x="44" y="164" width="92" height="152" {line}/><rect x="764" y="164" width="92" height="152" {line}/>')
    pts = [(130, 240, "REACT", "interface"), (300, 140, "ROUTES", "Express / Nest"), (450, 300, "AUTH", "JWT + roles"),
           (610, 150, "SERVICES", "business logic"), (770, 240, "DATABASE", "Mongo / SQL")]
    move = "M" + " L".join(f"{x} {y}" for x, y, *_ in pts)
    move += " Q450 40 130 240"
    b += f'<path d="{move}" fill="none" stroke="{RED}" stroke-width="2.5" stroke-dasharray="7 9"><animate attributeName="stroke-dashoffset" from="32" to="0" dur="1s" repeatCount="indefinite"/></path>'
    for i, (x, y, n, d) in enumerate(pts):
        b += f'<circle class="pulse" style="animation-delay:{i*.4}s" cx="{x}" cy="{y}" r="22" fill="none" stroke="{RED}" stroke-width="2"/>'
        b += f'<circle cx="{x}" cy="{y}" r="22" fill="{PAPER}"/>' + HEAD.draw(str([7, 8, 6, 10, 1][i]), x - HEAD.width(str([7, 8, 6, 10, 1][i]), 20)/2, y+8, 20, PANEL)
        b += HEAD.draw(n, x - HEAD.width(n, 17, 1)/2, y+48, 17, PAPER, 1) + MONO.draw(d, x - MONO.width(d, 10.5)/2, y+64, 10.5, "#9b9892")
    b += (f'<g class="mv"><circle r="10" fill="{RED}" stroke="#fff" stroke-width="2.5">'
          f'<animateMotion dur="7s" repeatCount="indefinite" path="{move}"/></circle></g>')
    open(path(OUT, "tactics.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="How a request moves: React, routes, auth, services, database and back">{CSS}{b}</svg>\n')

def illustration(slug):
    """A small moving picture for each project, drawn in a 418 x 92 strip."""
    o = f'<rect x="16" y="18" width="418" height="92" rx="8" fill="{PANEL}"/>'
    dim = 'stroke="#ececec" stroke-opacity=".25"'
    if slug == "geoassist":
        o += "".join(f'<path d="M{x} 18V110" {dim}/>' for x in range(56, 420, 52)) + f'<path d="M16 48H434M16 80H434" {dim}/>'
        o += f'<path class="draw" pathLength="1" d="M60 90L108 90L108 48L264 48L264 80L368 80L368 40" fill="none" stroke="{RED}" stroke-width="4"/>'
        for x, y, d in [(60, 90, 0), (368, 40, 1)]:
            o += f'<circle class="pulse" style="animation-delay:{d}s" cx="{x}" cy="{y}" r="8" fill="{RED}"/><circle cx="{x}" cy="{y}" r="6" fill="{PAPER}"/>'
    elif slug == "toolshare":
        for i in range(36):
            c, r = i % 12, i // 12
            booked = (i*7) % 5 < 2
            o += f'<rect {"class=\"blink\" style=\"animation-delay:%.1fs\"" % ((c+r)*.2) if booked else ""} x="{34+c*32}" y="{29+r*25}" width="26" height="20" rx="4" fill="{RED if booked else "#34332f"}"/>'
    elif slug == "factoryflow":
        for cx, r in [(70, 26), (122, 18)]:
            o += f'<g class="spin" style="animation-duration:{r/3:.0f}s"><circle cx="{cx}" cy="64" r="{r}" fill="none" stroke="{PAPER}" stroke-width="9" stroke-dasharray="8 6"/><circle cx="{cx}" cy="64" r="{r-9}" fill="{RED}"/></g>'
        for i in range(3):
            o += f'<rect x="176" y="{36+i*22}" width="234" height="10" rx="5" fill="#34332f"/><rect class="fill" style="animation-delay:{i*.7}s" x="176" y="{36+i*22}" width="{234-i*44}" height="10" rx="5" fill="{RED if i == 0 else PAPER}"/>'
    elif slug == "ftmball":
        o += f'<rect x="28" y="26" width="394" height="76" fill="none" {dim}/><path d="M225 26V102" {dim}/><circle cx="225" cy="64" r="22" fill="none" {dim}/>'
        for i, (x, y) in enumerate([(60, 64), (120, 40), (120, 88), (188, 64), (276, 38), (300, 82), (380, 58)]):
            o += f'<circle class="drift" style="--x:{(-1)**i*18}px;--y:{(-1)**(i//2)*9}px;animation-delay:{i*.3}s" cx="{x}" cy="{y}" r="7" fill="{RED if i < 4 else PAPER}"/>'
    elif slug == "aetherion":
        for i in range(5):
            x = 84 + i*58
            o += f'<g class="flip" style="animation-delay:{i*.35}s"><rect x="{x}" y="28" width="46" height="72" rx="6" fill="{RED if i == 2 else PAPER}"/>{star(x+23, 64, 14).replace("opacity=\".16\"", "").replace(RED, PAPER if i == 2 else RED)}</g>'
    else:
        nodes = [(56, 80), (122, 40), (188, 86), (248, 48), (318, 82), (388, 42)]
        d = "M" + " L".join(f"{x} {y}" for x, y in nodes)
        o += f'<path d="{d}" fill="none" {dim} stroke-width="2"/><path class="draw" pathLength="1" d="{d}" fill="none" stroke="{RED}" stroke-width="3"/>'
        for i, (x, y) in enumerate(nodes):
            o += f'<circle class="pulse" style="animation-delay:{i*.3}s" cx="{x}" cy="{y}" r="9" fill="none" stroke="{PAPER}"/><circle cx="{x}" cy="{y}" r="8" fill="{PAPER}"/>'
    return o

def switch():
    """A wall light switch: the rocker shows which theme you are on."""
    on = not DARK
    b = f'<rect x="24" y="18" width="52" height="72" rx="10" fill="{PAPER}" stroke="{GREY}" stroke-width="1.5"/>'
    b += f'<rect x="38" y="30" width="24" height="48" rx="5" fill="{PANEL}"/>'
    b += f'<rect x="41" y="{33 if on else 54}" width="18" height="21" rx="3" fill="{RED if on else "#8b8f97"}"/>'
    b += f'<circle class="pulse" cx="96" cy="40" r="6" fill="{RED}"/><circle cx="96" cy="40" r="5" fill="{RED}"/>'
    b += HEAD.draw("LIGHTS ON" if on else "LIGHTS OFF", 112, 50, 26, INK, 1)
    b += MONO.draw("click to switch off" if on else "click to switch on", 91, 78, 11.5, GREY)
    save("switch", 300, 108, b, "Switch to dark mode" if on else "Switch to light mode", 4)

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
    shades = [EMPTY] + SHADES
    b = HEAD.draw("EVERY COMMIT COUNTS", 44, 62, 32, INK, 1) + MONO.draw("FROM " + data["source"].upper(), 856, 58, 12, GREY, 1, anchor="end")
    last = None
    for i, d in enumerate(span):
        w, r = divmod(i, 7); v = n[d]; lvl = 0 if not v else 1 if v < 3 else 2 if v < 6 else 3 if v < 10 else 4
        b += f'<rect class="{"wave" if v else "t"}" style="animation-delay:{w*.07:.2f}s" x="{44+w*15.4:.1f}" y="{82+r*15.4:.1f}" width="12.4" height="12.4" rx="2.5" fill="{shades[lvl]}"/>'
        if r == 0 and d.month != last:
            if 0 < w < 51: b += MONO.draw(d.strftime("%b"), 44+w*15.4, 204, 11, GREY)
            last = d.month
    ball = (f'<circle r="9" fill="{PAPER}" stroke="{PANEL}" stroke-width="1.5"/><path d="M0 -4L3.8 -1.2 2.4 3.2-2.4 3.2-3.8 -1.2Z" fill="{PANEL}"/>'
            f'<path d="M0 -4V-9M3.8 -1.2L8.6 -2.8M2.4 3.2L5.3 7.3M-2.4 3.2L-5.3 7.3M-3.8 -1.2L-8.6 -2.8" stroke="{PANEL}" stroke-width="1.2"/>')
    b += f'<g transform="translate(52 226)"><g class="roll" style="--d:796px"><g class="spin">{ball}</g></g></g>'
    save("heatmap", 900, 250, b, "Commit calendar for the last year")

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
    save("activity", 900, 316, b + shine(900, 316, 1), f"{total} {word.lower()} in the last 12 months")

if __name__ == "__main__":
    if "--live" in sys.argv: fetch()
    for theme in THEMES.values():
        globals().update(theme); os.makedirs(path(OUT), exist_ok=True)
        switch()
        hero(); stack(); tactics(); title(); repos(); activity()
        world("dev", "01", "DEVELOPMENT", ["Full-stack web apps", "and REST APIs."], "dev.webp", (0, 0))
        world("modeling", "02", "MODELING", ["In front of the camera,", "and behind it."], "modeling-02.jpg", (.5, .1))
        world("football", "03", "FOOTBALL", ["Winger / midfielder,", "Difaa Safi."], "football.jpg", (.5, .25))
