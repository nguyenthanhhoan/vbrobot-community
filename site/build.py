"""Build the public static website without importing plugin or SDK code."""
import ast
import html
import json
import os
import re
import shutil
from pathlib import Path
from urllib.parse import quote

from content import CORE_ASSETS, CORE_VERSION, GUIDES, INSTALL, REPO, UI
import content_3d as C3
import content_secure as CS

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = SITE / "dist"
BASE = "/vbrobot-community/"
LANGS = ("vi", "en")
E = html.escape
ASSETS = ("style.css", "logo.svg", "app.js", "sim.js")
MEDIA = SITE / "media"
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
       "media-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'")
PAGES = {"home": "", "simulator": "simulator/", "physics": "3d/", "security": "security/", "docs": "docs/", "examples": "examples/", "api": "api/", "contribute": "contribute/"}
NL = "\n"


# ------------------------------------------------------------------ inputs
def read_text(relative, limit=262144):
    path = ROOT / relative
    current = path
    while current != ROOT:
        if current.is_symlink():
            raise ValueError("Symlink forbidden")
        current = current.parent
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Source too large")
    return raw.decode("utf-8")


def catalog():
    items = []
    for path in sorted((ROOT / "plugins").glob("*/manifest.json")):
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("Symlink forbidden")
        with path.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("Manifest too large")
        item = json.loads(raw)
        if item["name"] != path.parent.name:
            raise ValueError("Manifest name mismatch")
        items.append(item)
    return items


def examples_catalog():
    items = json.loads(read_text("examples/catalog.json"))
    for item in items:
        if set(item) != {"file", "profile", "title", "summary", "tags"}:
            raise ValueError("Invalid example entry")
        if not re.fullmatch(r"[0-9]{2}_[a-z0-9_]+\.py", item["file"]) or not (ROOT / "examples" / item["file"]).is_file():
            raise ValueError("Missing example " + item["file"])
    return items


def profiles():
    data = json.loads(read_text("site/profiles.json"))
    for item in data:
        if set(item) != {"name", "title", "summary", "unit", "joints"}:
            raise ValueError("Invalid profile entry")
        for name, low, high, speed in item["joints"]:
            if not (isinstance(name, str) and low <= 0 <= high and low < high and speed > 0):
                raise ValueError("Invalid joint entry")
    return data


def signature(fn):
    args = [a.arg for a in fn.args.posonlyargs + fn.args.args if a.arg not in ("self", "cls")]
    if fn.args.vararg:
        args.append("*" + fn.args.vararg.arg)
    elif fn.args.kwonlyargs:
        args.append("*")
    args += [a.arg for a in fn.args.kwonlyargs]
    return "(" + ", ".join(args) + ")"


def api_sections():
    modules = []
    wanted = {"plugin", "capabilities", "profiles", "sandbox", "telemetry", "testing", "local_runner"}
    for path in sorted((ROOT / "sdk/src/vbrobot_community").glob("*.py")):
        if path.stem not in wanted:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        members = []
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and not node.name.startswith("_"):
                methods = []
                if isinstance(node, ast.ClassDef):
                    for m in node.body:
                        if isinstance(m, ast.FunctionDef) and not m.name.startswith("_"):
                            methods.append((m.name, signature(m), ast.get_docstring(m) or ""))
                sig = signature(node) if isinstance(node, ast.FunctionDef) else ""
                kind = "class" if isinstance(node, ast.ClassDef) else "def"
                members.append((node.name, kind, sig, ast.get_docstring(node) or "", methods))
        modules.append((path.stem, ast.get_docstring(tree) or "", members))
    return modules


# ------------------------------------------------------------------ helpers
def inline(text):
    out = E(text)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', out)


TOKEN = re.compile(r"""(?P<c>\#[^\n]*)|(?P<s>"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')|(?P<n>\b\d+(?:\.\d+)?\b)|(?P<w>[A-Za-z_][A-Za-z0-9_-]*)""")
KEYWORDS = {
    "python": {"from", "import", "class", "def", "return", "for", "in", "if", "else", "try", "except", "as",
               "with", "not", "and", "or", "True", "False", "None", "self", "lambda", "print"},
    "bash": {"for", "do", "done", "in", "echo", "cd", "git", "python3", "py", "gh", "source", "vbrobot-community"},
    "json": {"true", "false", "null"},
    "c": {"static", "void", "const", "float", "unsigned", "int", "for", "return", "if", "else", "struct"},
}


def highlight(value, lang):
    words = KEYWORDS.get(lang, set())
    parts, last = [], 0
    for m in TOKEN.finditer(value):
        parts.append(E(value[last:m.start()]))
        kind, text = m.lastgroup, m.group()
        if kind == "c" and lang in ("python", "bash", "toml", "text"):
            parts.append(f'<span class="t-c">{E(text)}</span>')
        elif kind == "s" and lang != "text":
            cls = "t-k" if lang == "json" and value[m.end():m.end() + 1] == ":" else "t-s"
            parts.append(f'<span class="{cls}">{E(text)}</span>')
        elif kind == "n" and lang != "text":
            parts.append(f'<span class="t-n">{E(text)}</span>')
        elif kind == "w" and text in words:
            parts.append(f'<span class="t-w">{E(text)}</span>')
        else:
            parts.append(E(text))
        last = m.end()
    parts.append(E(value[last:]))
    return "".join(parts)


def code(value, lang="bash", title=None, t=None, code_id=None):
    t = t or UI["en"]
    ident = f' id="{code_id}"' if code_id else ""
    return (f'<figure class="code"><figcaption><span>{E(title or lang)}</span><button type="button" class="copy" data-copy '
            f'data-done="{E(t["copied"])}">{E(t["copy"])}</button></figcaption>'
            f'<pre><code data-lang="{E(lang)}"{ident}>{highlight(value, lang)}</code></pre></figure>')


def tr(value, lang):
    return value[lang] if isinstance(value, dict) else value


ICONS = {
    "box": "M4 9l12-6 12 6v14l-12 6-12-6z M4 9l12 6 12-6 M16 15v14",
    "shield": "M16 3l11 5v9c0 6-11 12-11 12S5 23 5 17V8z M11 16l4 4 7-8",
    "gauge": "M5 22a11 11 0 1 1 22 0 M16 22l6-8 M3 26h26",
    "stop": "M10 3h12l7 7v12l-7 7H10l-7-7V10z M11 11h10v10H11z",
    "term": "M3 6h26v20H3z M8 12l5 4-5 4 M17 20h7",
    "ci": "M8 5v22 M24 5v8l-16 8 M20 9l4 4 4-4",
    "lock": "M8 14h16v14H8z M11 14v-4a5 5 0 0 1 10 0v4 M16 19v4",
    "code": "M11 9l-7 7 7 7 M21 9l7 7-7 7 M18 5l-4 22",
    "users": "M11 15a5 5 0 1 0 0-10 5 5 0 0 0 0 10z M2 28c0-5 4-8 9-8s9 3 9 8 M22 5a5 5 0 0 1 0 10 M24 20c4 1 6 4 6 8",
    "chain": "M13 19l6-6 M10 15l-3 3a4.5 4.5 0 0 0 7 7l3-3 M22 17l3-3a4.5 4.5 0 0 0-7-7l-3 3",
    "chip": "M9 9h14v14H9z M13 13h6v6h-6z M13 4v5 M19 4v5 M13 23v5 M19 23v5 M4 13h5 M4 19h5 M23 13h5 M23 19h5",
}
GITHUB = ('<svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="M8 0C3.6 0 0 3.6 0 8c0 3.5 2.3 6.5 5.5 7.6.4.1.5-.2.5-.4v-1.4c-2.2.5-2.7-1-2.7-1-.4-.9-.9-1.2-.9-1.2-.7-.5.1-.5.1-.5.8.1 1.2.8 1.2.8.7 1.3 1.9.9 2.3.7.1-.5.3-.9.5-1.1-1.8-.2-3.6-.9-3.6-4 0-.9.3-1.6.8-2.1-.1-.2-.4-1 .1-2.1 0 0 .7-.2 2.2.8.6-.2 1.3-.3 2-.3s1.4.1 2 .3c1.5-1 2.2-.8 2.2-.8.4 1.1.2 1.9.1 2.1.5.6.8 1.3.8 2.1 0 3.1-1.9 3.7-3.6 3.9.3.3.5.8.5 1.5v2.2c0 .2.1.5.6.4C13.7 14.5 16 11.5 16 8c0-4.4-3.6-8-8-8z"/></svg>')


def icon(name, size=28):
    return (f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 32 32" aria-hidden="true"><path d="{ICONS[name]}" '
            'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def ci_badge():
    status = os.environ.get("COMMUNITY_CI_STATUS", "unknown")
    if status not in ("success", "failure", "pending", "unknown"):
        status = "unknown"
    return f'<a class="chip" data-ci="{status}" href="{REPO}/actions/workflows/ci.yml"><span class="dot"></span>CI: {status}</a>'


def url(lang, page, fragment=""):
    return f"{BASE}{lang}/{PAGES[page]}" + (f"#{fragment}" if fragment else "")


def flow(t):
    return '<ol class="flow">' + "".join(
        f'<li><span class="num">{i + 1}</span><h3>{E(a)}</h3><p>{E(b)}</p></li>' for i, (a, b) in enumerate(t["workflow"])) + "</ol>"


def tabs_block(entries, lang, key):
    buttons, panels = [], []
    for i, (label, value) in enumerate(entries):
        tid = f"{key}-{i}"
        selected = "true" if i == 0 else "false"
        buttons.append(f'<button type="button" role="tab" id="tab-{tid}" aria-controls="panel-{tid}" aria-selected="{selected}" '
                       f'tabindex="{0 if i == 0 else -1}">{E(tr(label, lang))}</button>')
        hidden = "" if i == 0 else " hidden"
        panels.append(f'<div role="tabpanel" id="panel-{tid}" aria-labelledby="tab-{tid}"{hidden}>{code(value, "bash", "terminal", UI[lang])}</div>')
    return f'<div class="tabs" data-tabs><div role="tablist">{"".join(buttons)}</div>{"".join(panels)}</div>'


def page_head(kicker, title, body, extra=""):
    return (f'<section class="page-head"><div class="wrap"><p class="kicker">{E(kicker)}</p><h1>{E(title)}</h1>'
            f'<p class="lead">{E(body)}</p>{extra}</div></section>')


# ------------------------------------------------------------------ layout
def layout(lang, page, content, title, description, data=None, scripts=("app.js",)):
    t = UI[lang]
    other = "en" if lang == "vi" else "vi"
    targets = [("simulator", ""), ("physics", ""), ("security", ""), ("docs", ""), ("examples", ""), ("home", "plugins"), ("api", ""),
               ("contribute", "")]
    labels = [t["nav"][0], C3.T[lang]["nav"], CS.T[lang]["nav"], *t["nav"][1:]]
    nav = []
    for label, (name, frag) in zip(labels, targets):
        current = ' aria-current="page"' if name == page and not frag else ""
        nav.append(f'<a href="{url(lang, name, frag)}"{current}>{E(label)}</a>')
    script_tags = "".join(f'<script defer src="{BASE}{s}"></script>' for s in scripts)
    data_tag = ""
    if data is not None:
        payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        data_tag = f'<script type="application/json" id="profiles-data">{payload}</script>'
    known = page if page in PAGES else "home"
    alternates = "".join(f'<link rel="alternate" hreflang="{l}" href="{url(l, known)}">' for l in LANGS) if page in PAGES else ""
    foot_links = [(url(lang, "docs"), t["nav"][1]), (url(lang, "examples"), t["nav"][2]), (url(lang, "simulator"), t["nav"][0]),
                  (url(lang, "physics"), C3.T[lang]["nav"]), (url(lang, "security"), CS.T[lang]["nav"]), (url(lang, "api"), "API"), (url(lang, "contribute"), t["nav"][5]), (f"{REPO}/discussions", t["discussions"]), (f"{REPO}/issues", "Issues"),
                  (f"{REPO}/blob/main/SECURITY.md", "Security"), (f"{REPO}/blob/main/CODE_OF_CONDUCT.md", "Code of Conduct"),
                  (f"{REPO}/blob/main/LICENSE", "Apache-2.0")]
    footer_nav = "".join(f'<a href="{h}">{E(l)}</a>' for h, l in foot_links)
    brand = f'<img src="{BASE}logo.svg" width="32" height="32" alt=""><span>VBrobot <b>Community</b></span>'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{E(title)}</title>
<meta name="description" content="{E(description)}">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(description)}">
<meta name="theme-color" content="#0b1b2e">
{alternates}
<link rel="icon" href="{BASE}logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{BASE}style.css">
{script_tags}
</head>
<body data-page="{page}" data-root="no">
<a class="skip" href="#main">{E(t['skip'])}</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{url(lang, 'home')}">{brand}</a>
    <button class="menu" type="button" aria-expanded="false" aria-controls="site-nav">{E(t['menu'])}</button>
    <nav id="site-nav" aria-label="{E(t['menu'])}">{''.join(nav)}</nav>
    <div class="header-actions">
      <a class="lang" data-lang="{other}" href="{url(other, known)}" hreflang="{other}">{other.upper()}</a>
      <a class="gh" href="{REPO}" aria-label="GitHub">{GITHUB}</a>
    </div>
  </div>
</header>
<main id="main">
{content}
</main>
<footer class="site-footer">
  <div class="wrap footer-inner">
    <div><a class="brand" href="{url(lang, 'home')}">{brand}</a>
    <p>{E(t['footer_note'])}</p><p class="muted small">{E(t['safety'])}</p></div>
    <nav aria-label="Footer">{footer_nav}</nav>
  </div>
</footer>
{data_tag}
</body>
</html>
"""


# ------------------------------------------------------------------ pages
def distributed_intro(lang):
    if lang == "vi":
        title = "Một robot, nhiều vi xử lý"
        body = ("Tách tay, chân, đế và quan sát thành các nhóm xử lý độc lập. "
                "Trong VBrobot Core 1.5.0, DistributedHil lấy mẫu một lần mỗi robot, "
                "gửi đồng thời cho các MCU và chỉ ghép lệnh khi cả tick hợp lệ. "
                "Một hoặc nhiều bộ não giám sát có thể phủ quyết tick.")
        guide, example = "Đọc hướng dẫn và cấu hình", "Xem ví dụ chạy hai robot"
    else:
        title = "One robot, multiple processors"
        body = ("Split arms, legs, base and observation into independent processor groups. "
                "In VBrobot Core 1.5.0, DistributedHil samples each robot once, "
                "exchanges data with all MCUs concurrently and combines only complete, valid ticks. "
                "One or more central reviewers can veto a tick.")
        guide, example = "Read the configuration guide", "See the two-robot example"
    return (f'<section class="band"><div class="wrap"><div class="section-head">'
            f'<h2>{E(title)}</h2><p>{E(body)}</p></div><div class="actions">'
            f'<a class="btn primary" href="{url(lang, "docs", "distributed-hil")}">{E(guide)}</a>'
            f'<a class="btn" href="{url(lang, "examples", "ex-60")}">{E(example)}</a>'
            f'</div></div></section>')


def home(lang, items, profs):
    t = UI[lang]
    out = []
    stats = "".join(f'<div><strong>{E(n)}</strong><span>{E(l)}</span></div>' for n, l in t["stats"])
    out.append(f"""<section class="hero"><div class="wrap hero-grid">
<div class="hero-copy"><p class="kicker">{E(t['hero_kicker'])}</p><h1>{E(t['hero_title'])}</h1><p class="lead">{E(t['hero_body'])}</p>
<div class="actions"><a class="btn primary" href="#quickstart">{E(t['cta_start'])}</a><a class="btn" href="{url(lang, 'simulator')}">{E(t['cta_sim'])}</a></div>
<p class="chips">{ci_badge()}<span class="chip">Python 3.10+</span><span class="chip">Apache-2.0</span><span class="chip">SIL only</span></p></div>
<figure class="hero-visual"><div class="window"><div class="window-bar"><span></span><span></span><span></span><b id="hero-sim-label">{E(profs[0]['title'][lang])}</b></div>
<canvas id="hero-sim" width="640" height="400" role="img" aria-label="{E(t['sim_title'])}"></canvas></div></figure>
</div></section>
<section class="stats"><div class="wrap stats-grid">{stats}</div></section>""")

    t3 = C3.T[lang]
    teaser = "".join(f'<li>{icon(ic, 22)}<span><b>{E(a)}</b> — {E(b)}</span></li>' for ic, a, b in t3["features"][:4])
    out.append(f'<section id="sim3d"><div class="wrap home-3d"><div class="section-head"><p class="kicker">{E(t3["kicker"])}</p>'
               f'<h2>{E(t3["home_title"])}</h2><p>{E(t3["home_body"])}</p><ul class="teaser">{teaser}</ul>'
               f'<div class="actions"><a class="btn primary" href="{url(lang, "physics")}">{E(t3["home_cta"])}</a>'
               f'<a class="btn" href="{url(lang, "physics", "start")}">{E(t3["cta_flash"])}</a></div></div>'
               f'<video autoplay muted loop playsinline preload="metadata" poster="{BASE}media/{C3.VIDEOS[0][0]}.jpg" width="960" height="540" '
               f'aria-label="{E(t3["hero_caption"])}"><source src="{BASE}media/{C3.VIDEOS[0][0]}.mp4" type="video/mp4"></video></div></section>')

    out.append(distributed_intro(lang))

    cards = "".join(
        f'<a class="profile-card" href="{url(lang, "simulator", "p-" + p["name"])}">'
        f'<canvas data-mini="{E(p["name"])}" width="320" height="200" aria-hidden="true"></canvas>'
        f'<div><h3>{E(p["title"][lang])}</h3><p>{E(p["summary"][lang])}</p>'
        f'<p class="meta"><code>{E(p["name"])}</code> · {len(p["joints"])} joints</p></div></a>'
        for p in profs)
    out.append(f'<section id="profiles" class="band"><div class="wrap"><div class="section-head"><h2>{E(t["profiles_title"])}</h2>'
               f'<p>{E(t["profiles_body"])}</p></div><div class="profile-grid">{cards}</div></div></section>')

    layer_icons = ("lock", "code", "users")
    layers = "".join(f'<li class="layer layer-{i}">{icon(layer_icons[i])}<div><h3>{E(a)}</h3><p class="tag">{E(b)}</p><p>{E(c)}</p></div></li>'
                     for i, (a, b, c) in enumerate(t["layers"]))
    out.append(f'<section id="overview"><div class="wrap split"><div class="section-head"><h2>{E(t["arch_title"])}</h2><p>{E(t["arch_body"])}</p>'
               f'<a class="link-arrow" href="{url(lang, "docs", "architecture")}">{E(t["guide_cta"])} →</a></div>'
               f'<ol class="layers">{layers}</ol></div></section>')

    feature_icons = ("box", "shield", "gauge", "stop", "term", "ci")
    features = "".join(f'<article class="feature">{icon(feature_icons[i])}<h3>{E(a)}</h3><p>{E(b)}</p></article>'
                       for i, (a, b) in enumerate(t["features"]))
    out.append(f'<section id="features" class="band"><div class="wrap"><div class="section-head"><h2>{E(t["features_title"])}</h2></div>'
               f'<div class="feature-grid">{features}</div></div></section>')

    counts = {}
    for item in examples_catalog():
        counts[item["profile"]] = counts.get(item["profile"], 0) + 1
    titles = {p["name"]: p["title"][lang] for p in profs}
    chips = "".join(f'<a class="chip" href="{url(lang, "examples", "ex-catalog")}">{E(titles.get(k, t["ex_multi"]))} · {n}</a>'
                    for k, n in counts.items())
    out.append(f'<section id="examples-teaser"><div class="wrap split"><div class="section-head"><h2>{E(t["ex_home_title"])}</h2>'
               f'<p>{E(t["ex_home_body"])}</p><p><a class="btn primary" href="{url(lang, "examples")}">{E(t["ex_home_cta"])} →</a></p></div>'
               f'<div><p class="chips">{chips}</p>{code("python3 examples/01_industrial_pick_and_place.py", "bash", "terminal", t)}</div></div></section>')

    s1, s2, s3 = t["quick_steps"]
    install = tabs_block([("macOS / Linux", INSTALL), ("Windows", INSTALL.replace("python3", "py"))], lang, "qs")
    scaffold = code("vbrobot-community new-plugin my-plugin", "bash", "terminal", t)
    sample = code(NL.join(["from vbrobot_community.plugin import Plugin", "", "class MyPlugin(Plugin):",
                           "    def on_tick(self, context):", "        state = context.telemetry()"]), "python", "my-plugin/plugin.py", t)
    run = code(NL.join(["vbrobot-community validate my-plugin",
                        "vbrobot-community run my-plugin --trust-local --profile humanoid --ticks 50 --seed 42"]), "bash", "terminal", t)
    out.append(f"""<section id="quickstart"><div class="wrap"><div class="section-head"><h2>{E(t['quick_title'])}</h2><p>{E(t['quick_body'])}</p></div>
<ol class="steps"><li><h3>{E(s1)}</h3>{install}</li><li><h3>{E(s2)}</h3>{scaffold}{sample}</li>
<li><h3>{E(s3)}</h3>{run}<p class="callout warn">{inline(t['trust_note'])}</p></li></ol>
<p><a class="link-arrow" href="{url(lang, 'docs')}">{E(t['guide_cta'])} →</a></p></div></section>""")

    caps = sorted({c for item in items for c in item["capabilities"]})
    options = "".join(f"<option>{E(c)}</option>" for c in caps)
    plugin_cards = []
    for item in items:
        badges = "".join(f'<span class="cap">{E(c)}</span>' for c in item["capabilities"])
        source = f'{REPO}/tree/main/plugins/{quote(item["name"], safe="")}'
        plugin_cards.append(
            f'<article class="plugin" data-plugin="{E(",".join(item["capabilities"]), quote=True)}">'
            f'<header><h3>{E(item["name"])}</h3><span class="ver">v{E(item["version"])}</span></header>'
            f'<p>{E(item["description"])}</p><p class="caps">{badges}</p>'
            f'<footer><span class="muted">{E(item["author"])} · {E(item["license"])}</span><a href="{source}">{E(t["source"])} →</a></footer></article>')
    out.append(f"""<section id="plugins" class="band"><div class="wrap"><div class="section-head"><h2>{E(t['catalog_title'])}</h2><p>{E(t['catalog_body'])}</p></div>
<div class="filters"><label><span class="sr">{E(t['search'])}</span><input id="search" type="search" placeholder="{E(t['search'])}…" autocomplete="off"></label>
<label><span class="sr">Capability</span><select id="capability"><option value="">{E(t['all'])}</option>{options}</select></label>
<span id="plugin-count" class="muted" role="status">{len(items)} / {len(items)}</span></div>
<div class="plugin-grid">{''.join(plugin_cards)}</div></div></section>""")

    out.append(f'<section id="workflow"><div class="wrap"><div class="section-head"><h2>{E(t["workflow_title"])}</h2></div>{flow(t)}'
               f'<p><a class="link-arrow" href="{url(lang, "contribute")}">{E(t["contribute"])} →</a></p></div></section>')
    out.append(f"""<section id="community" class="cta-band"><div class="wrap cta-inner"><div><h2>{E(t['community_title'])}</h2><p>{E(t['community_body'])}</p></div>
<div class="actions"><a class="btn primary" href="{REPO}/discussions">{E(t['discussions'])}</a><a class="btn" href="{REPO}/issues/new/choose">{E(t['issues'])}</a></div></div></section>""")
    return "".join(out)


def simulator(lang, profs):
    t = UI[lang]
    tabs = "".join(
        f'<button type="button" role="tab" id="p-{E(p["name"])}" data-profile="{E(p["name"])}" aria-controls="sim-panel" '
        f'aria-selected="false" tabindex="-1"><b>{E(p["title"][lang])}</b><span>{E(p["name"])} · {len(p["joints"])}</span></button>'
        for p in profs)
    heads = "".join(f'<th scope="col">{E(t[k])}</th>' for k in ("joints", "range", "position", "velocity"))
    help_items = "".join(f"<li>{inline(x)}</li>" for x in t["sim_help"])
    command = code("", "bash", t["cli_equiv"], t, code_id="sim-cmd")
    return page_head("SIL · JavaScript", t["sim_title"], t["sim_body"]) + f"""
<section class="sim"><div class="wrap">
<div class="sim-tabs" role="tablist" aria-label="Profiles">{tabs}</div>
<div class="sim-layout" id="sim-panel" role="tabpanel">
  <div class="sim-stage">
    <div class="sim-headline"><div><h2 id="sim-title"></h2><p id="sim-summary" class="muted"></p></div><span id="sim-status" class="status" role="status" data-state="idle"></span></div>
    <canvas id="sim-canvas" width="640" height="400" role="img" aria-label="{E(t['sim_title'])}"></canvas>
    <div class="controls">
      <button type="button" class="btn primary" id="sim-play">▶ {E(t['play'])}</button>
      <button type="button" class="btn" id="sim-pause">❚❚ {E(t['pause'])}</button>
      <button type="button" class="btn danger" id="sim-stop">■ {E(t['stop'])}</button>
      <button type="button" class="btn ghost" id="sim-reset">↺ {E(t['reset'])}</button>
      <label class="rate">{E(t['rate'])} <input id="sim-rate" type="range" min="0.25" max="3" step="0.25" value="1"><output id="sim-rate-out">1×</output></label>
    </div>
    <div class="controls secondary">
      <button type="button" class="btn ghost" id="sim-violate">⚠ {E(t['violate'])}</button>
      <button type="button" class="btn ghost" id="sim-record">● {E(t['record'])}</button><span id="sim-record-out" class="muted" role="status"></span>
    </div>
    {command}
  </div>
  <aside class="sim-side">
    <p id="sim-meta" class="meta"></p>
    <div class="table-wrap"><table class="joints"><thead><tr>{heads}</tr></thead><tbody id="sim-joints"></tbody></table></div>
    <h3>{E(t['log'])}</h3><ol id="sim-log" class="log" aria-live="polite"></ol>
    <ul class="help">{help_items}</ul>
  </aside>
</div></div></section>"""


EX_INSTALL = (f"git clone {REPO}.git && cd vbrobot-community\n"
              f"python3 -m pip install ./sdk mujoco==3.3.7 pillow imageio imageio-ffmpeg vbrobot-core=={CORE_VERSION} \\\n"
              f"  --find-links {CORE_ASSETS}\n"
              "python3 examples/01_industrial_pick_and_place.py\n"
              "python3 -m unittest discover -s tests/examples -v")


def examples(lang, profs):
    t = UI[lang]
    items = examples_catalog()
    titles = {p["name"]: p["title"][lang] for p in profs}
    steps = "".join(f'<li><span class="num">{i + 1}</span><h3>{E(a)}</h3><p>{E(b)}</p></li>' for i, (a, b) in enumerate(t["ex_how_steps"]))
    bridge = code(read_text("examples/bridge.py").rstrip("\n"), "python", "examples/bridge.py", t)
    sil_steps = "".join(f'<li><span class="num">{i + 1}</span><h3>{E(a)}</h3><p>{E(b)}</p></li>' for i, (a, b) in enumerate(t["ex_sil_steps"]))
    sil_bridge = code(read_text("examples/sil_bridge.py").rstrip("\n"), "python", "examples/sil_bridge.py", t)
    hil_steps = "".join(f'<li><span class="num">{i + 1}</span><h3>{E(a)}</h3><p>{E(b)}</p></li>' for i, (a, b) in enumerate(t["ex_hil_steps"]))
    physics_bridge = code(read_text("examples/physics_bridge.py").rstrip("\n"), "python", "examples/physics_bridge.py", t)
    options = "".join(f'<option value="{E(k)}">{E(titles.get(k, t["ex_multi"]))}</option>'
                      for k in dict.fromkeys(i["profile"] for i in items))
    cards = []
    for item in items:
        number, label = item["file"][:2], titles.get(item["profile"], t["ex_multi"])
        tags = "".join(f'<span class="cap">{E(x)}</span>' for x in item["tags"])
        source = f'{REPO}/blob/main/examples/{quote(item["file"], safe="")}'
        cards.append(
            f'<article class="plugin example" id="ex-{number}" data-example="{E(item["profile"])}">'
            f'<header><span class="ex-num">{number}</span><span class="ver">{E(label)}</span></header>'
            f'<h3>{E(item["title"][lang])}</h3><p>{E(item["summary"][lang])}</p><p class="caps">{tags}</p>'
            f'<footer><code class="ex-cmd">examples/{E(item["file"])}</code><a href="{source}">{E(t["source"])} →</a></footer></article>')
    featured = code(read_text("examples/01_industrial_pick_and_place.py").rstrip("\n"), "python",
                    "examples/01_industrial_pick_and_place.py", t)
    return page_head(f"vbrobot-core {CORE_VERSION} · SIL", t["ex_title"], t["ex_body"]) + distributed_intro(lang) + f"""
<section id="ex-run"><div class="wrap split"><div class="section-head"><h2>{E(t['ex_run_title'])}</h2><p>{E(t['ex_run_body'])}</p>
<p class="callout warn">{E(t['safety'])}</p></div><div>{code(EX_INSTALL, "bash", "terminal", t)}</div></div></section>
<section id="ex-how" class="band"><div class="wrap"><div class="section-head"><h2>{E(t['ex_how_title'])}</h2><p>{E(t['ex_how_body'])}</p></div>
<ol class="flow flow-5">{steps}</ol><details class="source-details"><summary>{E(t['ex_bridge_show'])}</summary>{bridge}</details></div></section>
<section id="ex-sil"><div class="wrap"><div class="section-head"><h2>{E(t['ex_sil_title'])}</h2><p>{E(t['ex_sil_body'])}</p></div>
<ol class="flow flow-5">{sil_steps}</ol><details class="source-details"><summary>{E(t['ex_sil_show'])}</summary>{sil_bridge}</details></div></section>
<section id="ex-hil" class="band"><div class="wrap"><div class="section-head"><h2>{E(t['ex_hil_title'])}</h2><p>{E(t['ex_hil_body'])}</p></div>
<ol class="flow flow-5">{hil_steps}</ol><details class="source-details"><summary>{E(t['ex_hil_show'])}</summary>{physics_bridge}</details></div></section>
<section id="ex-catalog"><div class="wrap"><div class="section-head"><h2>{E(t['ex_catalog_title'])}</h2></div>
<div class="filters"><label><span class="sr">{E(t['ex_search'])}</span><input id="ex-search" type="search" placeholder="{E(t['ex_search'])}…" autocomplete="off"></label>
<label><span class="sr">Profile</span><select id="ex-profile"><option value="">{E(t['ex_all'])}</option>{options}</select></label>
<span id="ex-count" class="muted" role="status">{len(items)} / {len(items)}</span></div>
<div class="plugin-grid">{''.join(cards)}</div></div></section>
<section id="ex-featured" class="band"><div class="wrap"><div class="section-head"><h2>{E(t['ex_featured_title'])}</h2><p>{E(t['ex_featured_body'])}</p></div>{featured}</div></section>"""


# ------------------------------------------------------------------ 3D physics & HIL
def video_card(stem, script, title, body, t3, lang, big=False):
    src = f"{BASE}media/{stem}"
    cmd = f"python3 examples/{script}"
    return (f'<figure class="video-card{" big" if big else ""}"><video controls muted loop playsinline preload="none" '
            f'poster="{src}.jpg" width="960" height="540"><source src="{src}.mp4" type="video/mp4"></video>'
            f'<figcaption><h3>{E(title)}</h3><p>{E(body)}</p><p class="ex-run"><code>{E(cmd)}</code>'
            f'<a href="{REPO}/blob/main/examples/{quote(script, safe="")}">{E(t3["source"])} →</a></p></figcaption></figure>')


def hil_diagram(t3):
    def box(x, title, items, cls):
        rows = "".join(f'<text x="{x + 24}" y="{120 + 34 * i}" class="d-item">• {E(v)}</text>' for i, v in enumerate(items))
        return (f'<rect x="{x}" y="40" width="330" height="230" rx="16" class="d-box {cls}"/>'
                f'<text x="{x + 24}" y="80" class="d-title">{E(title)}</text>{rows}')
    return (f'<figure class="hil-diagram"><svg viewBox="0 0 900 300" role="img" aria-label="HIL">'
            f'<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" class="d-head"/></marker></defs>'
            f'{box(20, t3["diagram_pc"], t3["diagram_pc_items"], "pc")}{box(550, t3["diagram_board"], t3["diagram_board_items"], "board")}'
            f'<line x1="360" y1="125" x2="540" y2="125" class="d-line" marker-end="url(#arr)"/>'
            f'<text x="450" y="112" class="d-label">SENSOR(k)</text>'
            f'<line x1="540" y1="185" x2="360" y2="185" class="d-line" marker-end="url(#arr)"/>'
            f'<text x="450" y="212" class="d-label">COMMAND(k)</text>'
            f'<text x="450" y="290" class="d-note">{E(t3["diagram_link"])}</text></svg></figure>')


def code_tabs(entries, key, t):
    buttons, panels = [], []
    for i, (label, value, lang_, title) in enumerate(entries):
        tid = f"{key}-{i}"
        buttons.append(f'<button type="button" role="tab" id="tab-{tid}" aria-controls="panel-{tid}" '
                       f'aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{E(label)}</button>')
        panels.append(f'<div role="tabpanel" id="panel-{tid}" aria-labelledby="tab-{tid}"{"" if i == 0 else " hidden"}>'
                      f'{code(value, lang_, title, t)}</div>')
    return f'<div class="tabs" data-tabs><div role="tablist">{"".join(buttons)}</div>{"".join(panels)}</div>'


def physics3d(lang):
    t, t3 = UI[lang], C3.T[lang]
    hero_stem = C3.REAL_VIDEOS[0][0]
    hero_title, hero_body = t3["videos"][hero_stem]
    hero = (f'<section class="hero hero-3d"><div class="wrap hero-grid"><div class="hero-copy"><p class="kicker">{E(t3["kicker"])}</p>'
            f'<h1>{E(t3["title"])}</h1><p class="lead">{E(t3["lead"])}</p>'
            f'<div class="actions"><a class="btn primary" href="#start">{E(t3["cta_start"])}</a>'
            f'<a class="btn" href="#flash">{E(t3["cta_flash"])}</a><a class="btn ghost" href="#videos">{E(t3["cta_examples"])}</a></div>'
            f'<p class="chips"><span class="chip">MuJoCo 3</span><span class="chip">ESP32 · STM32 · Arduino · RP2040</span>'
            f'<span class="chip">Raspberry Pi · Jetson</span><span class="chip">Linux · macOS</span></p></div>'
            f'<figure class="hero-visual"><div class="window"><div class="window-bar"><span></span><span></span><span></span>'
            f'<b>{E(hero_title)}</b></div><video autoplay muted loop playsinline preload="metadata" poster="{BASE}media/{hero_stem}.jpg" '
            f'width="960" height="540"><source src="{BASE}media/{hero_stem}.mp4" type="video/mp4"></video></div>'
            f'<figcaption class="muted small">{E(t3["hero_caption"])}</figcaption></figure></div></section>')
    hero += distributed_intro(lang)
    features = "".join(f'<div class="feature">{icon(ic)}<h3>{E(a)}</h3><p>{E(b)}</p></div>' for ic, a, b in t3["features"])
    names = {p: p for p, _, _ in C3.ROBOTS}
    robots = "".join(
        f'<figure class="robot-card"><img src="{BASE}media/robot-{p}.jpg" width="640" height="400" loading="lazy" alt="{E(p)}">'
        f'<figcaption><b>{E(names[p])}</b><span>{n} {E(t3["joints"])} · {m:g} {E(t3["mass"])}</span></figcaption></figure>'
        for p, n, m in C3.ROBOTS)
    videos = "".join(video_card(stem, script, *t3["videos"][stem], t3, lang) for stem, script in C3.VIDEOS)
    real = "".join(
        f'<figure class="robot-card"><img src="{BASE}media/real-{n}.jpg" width="640" height="360" loading="lazy" alt="{E(title)}">'
        f'<figcaption><b>{E(title)}</b><span>{E(j)} {E(t3["real_joints"])} · {m:g} {E(t3["mass"])}</span>'
        f'<span><code>{E(app)}</code> · {E(lic)}</span></figcaption></figure>'
        for n, title, j, m, app, lic in C3.REAL)
    real_videos = "".join(video_card(stem, script, *t3["videos"][stem], t3, lang) for stem, script in C3.REAL_VIDEOS[1:])
    arch = "".join(f'<li><span class="num">{i + 1}</span><h3>{E(a)}</h3><p>{E(b)}</p></li>' for i, (a, b) in enumerate(t3["arch_steps"]))
    head = "".join(f"<th scope=\"col\">{E(h)}</th>" for h in t3["boards_head"])
    rows = "".join("<tr>" + "".join(f"<td>{E(c) if k != 1 else '<code>' + E(c) + '</code>'}</td>" for k, c in enumerate(r)) + "</tr>"
                   for r in C3.BOARDS)
    apps = "".join(f'<li><code>{E(a)}</code><span>{E(b)}</span></li>' for a, b in t3["apps"])
    flash = code_tabs([(C3.FLASH[k][0], C3.flash_cmd(k, C3.FLASH_APPS[k]), "bash", "terminal") for k in C3.FLASH], "flash", t)
    blocks = [
        code_tabs([(t3["tab_unix"], C3.INSTALL_UNIX, "bash", "terminal"), (t3["tab_win"], C3.INSTALL_WIN, "bash", "PowerShell")], "inst", t),
        code(C3.RUN_3D, "bash", "terminal", t),
        code(C3.VIRTUAL_MCU, "bash", "terminal", t),
        f'<div id="flash">{flash}</div>',
        code(C3.RUN_BOARD, "bash", "terminal", t),
        code_tabs([("C · firmware", C3.USER_C, "c", "hil/firmware/src/main.cpp"),
                   ("Python · SBC", C3.USER_PY, "python", "hil/sbc/vbhil_client.py")], "user", t),
    ]
    steps = "".join(f'<li><h3>{E(a)}</h3><p>{E(b)}</p>{blk}</li>' for (a, b), blk in zip(t3["steps"], blocks))
    trouble = "".join(f"<tr><td>{E(a)}</td><td>{inline(b)}</td></tr>" for a, b in t3["trouble"])
    th = "".join(f"<th scope=\"col\">{E(h)}</th>" for h in t3["trouble_head"])
    return hero + f"""
<section id="physics" class="band"><div class="wrap"><div class="section-head"><h2>{E(t3['features_title'])}</h2><p>{E(t3['features_body'])}</p></div>
<div class="feature-grid">{features}</div></div></section>
<section id="robots"><div class="wrap"><div class="section-head"><h2>{E(t3['robots_title'])}</h2><p>{E(t3['robots_body'])}</p></div>
<div class="robot-grid">{robots}</div></div></section>
<section id="real" class="band"><div class="wrap"><div class="section-head"><h2>{E(t3['real_title'])}</h2><p>{E(t3['real_body'])}</p></div>
<div class="robot-grid real-grid">{real}</div>
<h3 class="sub-head">{E(t3['real_videos_title'])}</h3><div class="video-grid">{real_videos}</div>
<p class="muted small">{E(t3['real_note'])} <a href="{REPO}/tree/main/models">models/</a></p></div></section>
<section id="videos"><div class="wrap"><div class="section-head"><h2>{E(t3['videos_title'])}</h2><p>{E(t3['videos_body'])}</p></div>
<div class="video-grid">{videos}</div></div></section>
<section id="hil" class="band"><div class="wrap"><div class="section-head"><h2>{E(t3['arch_title'])}</h2><p>{E(t3['arch_body'])}</p></div>
{hil_diagram(t3)}<ol class="flow flow-5">{arch}</ol></div></section>
<section id="boards"><div class="wrap"><div class="section-head"><h2>{E(t3['boards_title'])}</h2><p>{E(t3['boards_body'])}</p></div>
<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>
<h3 class="sub-head">{E(t3['apps_title'])}</h3><p class="muted">{E(t3['apps_body'])}</p><ul class="app-list">{apps}</ul></div></section>
<section id="start" class="band"><div class="wrap"><div class="section-head"><h2>{E(t3['guide_title'])}</h2><p>{E(t3['guide_body'])}</p></div>
<ol class="guide-steps">{steps}</ol></div></section>
<section id="api-3d"><div class="wrap"><div class="section-head"><h2>{E(t3['code_title'])}</h2><p>{E(t3['code_body'])}</p></div>
{code_tabs([("HIL + 3D", C3.HOST_PY, "python", "host.py"), ("Real model", C3.IMPORT_PY, "python", "import_real.py"), ("Video", C3.RENDER_PY, "python", "record.py")], "api3d", t)}</div></section>
<section id="trouble" class="band"><div class="wrap"><div class="section-head"><h2>{E(t3['trouble_title'])}</h2></div>
<div class="table-wrap"><table><thead><tr>{th}</tr></thead><tbody>{trouble}</tbody></table></div></div></section>
<section class="cta-band"><div class="wrap cta-inner"><div><h2>{E(t3['cta_title'])}</h2><p>{E(t3['cta_body'])}</p></div>
<div class="actions"><a class="btn primary" href="{REPO}/tree/main/hil">{E(t3['cta_repo'])}</a>
<a class="btn" href="{REPO}/blob/main/hil/PROTOCOL.md">{E(t3['cta_protocol'])}</a></div></div></section>"""


def secure_diagram(ts):
    items = "".join(f'<text x="742" y="{176 + 30 * i}" class="d-item">• {E(v)}</text>' for i, v in enumerate(ts["diagram_part_items"]))
    nodes = (f'<rect x="20" y="120" width="200" height="150" rx="16" class="d-box pc"/>'
             f'<text x="40" y="160" class="d-title">{E(ts["diagram_centre"])}</text><text x="40" y="190" class="d-item">vbc1-…</text>'
             f'<rect x="380" y="100" width="190" height="80" rx="14" class="d-box board"/>'
             f'<text x="398" y="135" class="d-title">{E(ts["diagram_robot"])} A</text><text x="398" y="162" class="d-item">vbr1-…</text>'
             f'<rect x="380" y="220" width="190" height="80" rx="14" class="d-box board"/>'
             f'<text x="398" y="255" class="d-title">{E(ts["diagram_robot"])} B</text><text x="398" y="282" class="d-item">vbr1-…</text>'
             f'<rect x="720" y="110" width="160" height="190" rx="16" class="d-box pc"/>'
             f'<text x="742" y="146" class="d-title">{E(ts["diagram_parts"])}</text>{items}')
    links = ('<line x1="222" y1="170" x2="376" y2="140" class="d-line" marker-end="url(#arr2)" marker-start="url(#arr2)"/>'
             '<line x1="222" y1="220" x2="376" y2="260" class="d-line" marker-end="url(#arr2)" marker-start="url(#arr2)"/>'
             '<line x1="475" y1="184" x2="475" y2="216" class="d-line" marker-end="url(#arr2)" marker-start="url(#arr2)"/>'
             '<line x1="574" y1="140" x2="716" y2="180" class="d-line" marker-end="url(#arr2)" marker-start="url(#arr2)"/>')
    labels = (f'<text x="298" y="318" class="d-label">{E(ts["diagram_session"])}</text>'
              f'<text x="560" y="204" class="d-note">{E(ts["diagram_peer"])}</text>'
              f'<text x="800" y="330" class="d-label">{E(ts["diagram_bus"])}</text>')
    ledger = (f'<rect x="20" y="20" width="860" height="52" rx="12" class="d-box ledger"/>'
              f'<text x="450" y="52" class="d-label">{E(ts["diagram_ledger"])}</text>'
              '<line x1="120" y1="74" x2="120" y2="116" class="d-dash"/><line x1="475" y1="74" x2="475" y2="96" class="d-dash"/>'
              '<line x1="800" y1="74" x2="800" y2="106" class="d-dash"/>')
    return (f'<figure class="hil-diagram secure-diagram"><svg viewBox="0 0 900 340" role="img" aria-label="{E(ts["layers_title"])}">'
            f'<defs><marker id="arr2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" class="d-head"/></marker></defs>{ledger}{nodes}{links}{labels}</svg></figure>')


def security(lang):
    t, ts = UI[lang], CS.T[lang]
    stem, script = CS.VIDEO
    hero = (f'<section class="hero hero-3d"><div class="wrap hero-grid"><div class="hero-copy"><p class="kicker">{E(ts["kicker"])}</p>'
            f'<h1>{E(ts["title"])}</h1><p class="lead">{E(ts["lead"])}</p>'
            f'<div class="actions"><a class="btn primary" href="#layers">{E(ts["cta_how"])}</a>'
            f'<a class="btn" href="#start">{E(ts["cta_try"])}</a><a class="btn ghost" href="#examples-secure">{E(ts["cta_examples"])}</a></div>'
            f'<p class="chips"><span class="chip">Ed25519 · X25519</span><span class="chip">ChaCha20-Poly1305 · BLAKE2s</span>'
            f'<span class="chip">UDP · TCP · MQTT · ROS 2</span><span class="chip">CAN FD · UART · SPI</span></p></div>'
            f'<figure class="hero-visual"><div class="window"><div class="window-bar"><span></span><span></span><span></span>'
            f'<b>{E(ts["video_title"])}</b></div><video autoplay muted loop playsinline preload="metadata" poster="{BASE}media/{stem}.jpg" '
            f'width="960" height="540"><source src="{BASE}media/{stem}.mp4" type="video/mp4"></video></div>'
            f'<figcaption class="muted small">{E(ts["hero_caption"])}</figcaption></figure></div></section>')
    icons = {"ledger": "chain", "session": "lock", "bus": "chip"}
    layers = "".join(
        f'<article class="layer-card">{icon(icons[k])}<h3>{E(title)}</h3><p class="muted">{E(sub)}</p>'
        f'<ul>{"".join(f"<li>{E(b)}</li>" for b in bullets)}</ul></article>'
        for k, title, sub, bullets in ts["layers"])
    ah = "".join(f'<th scope="col">{E(h)}</th>' for h in ts["attacks_head"])
    arows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td><span class=\"chip\">{E(c)}</span></td></tr>" for a, b, c in ts["attacks"])
    ph = "".join(f'<th scope="col">{E(h)}</th>' for h in ts["perf_head"])
    prows = "".join(f"<tr><td>{E(a)}</td><td><b>{E(b)}</b></td></tr>" for a, b in ts["perf"])
    standards = "".join(f'<span class="chip">{E(x)}</span>' for x in ts["standards"])
    cards = "".join(
        f'<article class="ex-card"><p class="kicker">{E(f[:2])}</p><h3>{E(ts["examples"][k][0])}</h3><p>{E(ts["examples"][k][1])}</p>'
        f'<p class="ex-run"><code>python3 examples/{E(f)}</code><a href="{REPO}/blob/main/examples/{quote(f, safe="")}">'
        f'{E(ts["source"])} →</a></p></article>' for f, k in CS.EXAMPLES)
    video = video_card(stem, script, ts["video_title"], ts["video_body"], ts, lang, big=True)
    deploy = "".join(f"<li>{E(x)}</li>" for x in ts["deploy"])
    return hero + f"""
<section id="layers" class="band"><div class="wrap"><div class="section-head"><h2>{E(ts['layers_title'])}</h2><p>{E(ts['layers_body'])}</p></div>
{secure_diagram(ts)}<div class="layer-grid">{layers}</div>
<p class="chips standards"><b>{E(ts['standards_title'])}:</b> {standards}</p></div></section>
<section id="attacks"><div class="wrap"><div class="section-head"><h2>{E(ts['attacks_title'])}</h2><p>{E(ts['attacks_body'])}</p></div>
<div class="table-wrap"><table><thead><tr>{ah}</tr></thead><tbody>{arows}</tbody></table></div></div></section>
<section id="perf" class="band"><div class="wrap"><div class="section-head"><h2>{E(ts['perf_title'])}</h2><p>{E(ts['perf_body'])}</p></div>
<div class="table-wrap"><table><thead><tr>{ph}</tr></thead><tbody>{prows}</tbody></table></div></div></section>
<section id="examples-secure"><div class="wrap"><div class="section-head"><h2>{E(ts['examples_title'])}</h2><p>{E(ts['examples_body'])}</p></div>
<div class="video-grid single">{video}</div><div class="ex-grid">{cards}</div></div></section>
<section id="code-secure" class="band"><div class="wrap"><div class="section-head"><h2>{E(ts['code_title'])}</h2><p>{E(ts['code_body'])}</p></div>
{code_tabs([("Ledger", CS.LEDGER_PY, "python", "ledger.py"), ("Session", CS.SESSION_PY, "python", "session.py"), ("Part bus", CS.BUS_PY, "python", "bus.py")], "sec", t)}</div></section>
<section id="start"><div class="wrap"><div class="section-head"><h2>{E(ts['start_title'])}</h2><p>{E(ts['start_body'])}</p></div>
{code(CS.INSTALL, "bash", "terminal", t)}
<h3 class="sub-head">{E(ts['deploy_title'])}</h3><ul class="check-list">{deploy}</ul></div></section>
<section class="cta-band"><div class="wrap cta-inner"><div><h2>{E(ts['cta_title'])}</h2><p>{E(ts['cta_body'])}</p></div>
<div class="actions"><a class="btn primary" href="{REPO}/tree/main/examples">{E(ts['cta_repo'])}</a>
<a class="btn" href="{REPO}/releases/tag/core-v1.5.1">{E(ts['cta_release'])}</a></div></div></section>"""


def render_block(block, lang):
    kind = block[0]
    t = UI[lang]
    if kind == "p":
        return f"<p>{inline(tr(block[1], lang))}</p>"
    if kind == "h3":
        return f"<h3>{E(tr(block[1], lang))}</h3>"
    if kind in ("note", "warn"):
        return f'<p class="callout {kind}">{inline(tr(block[1], lang))}</p>'
    if kind in ("ul", "ol"):
        return f"<{kind}>" + "".join(f"<li>{inline(x)}</li>" for x in tr(block[1], lang)) + f"</{kind}>"
    if kind == "code":
        return code(block[2], block[1], block[1], t)
    if kind == "source":
        return code(read_text(block[1]).rstrip("\n"), block[2], block[1], t)
    if kind == "tabs":
        return tabs_block(block[1], lang, "install")
    if kind == "table":
        head, rows = tr(block[1], lang)
        thead = "".join(f'<th scope="col">{inline(h)}</th>' for h in head)
        tbody = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows)
        return f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>'
    raise ValueError("Unknown block " + kind)


def docs_shell(lang, toc_title, toc, body):
    t = UI[lang]
    return (f'<div class="wrap docs"><aside class="toc"><nav aria-label="{E(t["on_page"])}"><p class="toc-title">{E(toc_title)}</p>'
            f'<ol>{toc}</ol></nav></aside><article class="prose">{body}</article></div>')


def docs(lang):
    t = UI[lang]
    toc = "".join(f'<li><a href="#{g["id"]}">{E(g["title"][lang])}</a></li>' for g in GUIDES)
    body = "".join(f'<section id="{g["id"]}" class="doc-section"><h2>{E(g["title"][lang])}</h2>'
                   + "".join(render_block(b, lang) for b in g["blocks"]) + "</section>" for g in GUIDES)
    return page_head("Docs", t["docs_title"], t["docs_body"]) + docs_shell(lang, t["on_page"], toc, body)


def api(lang):
    t = UI[lang]
    modules = api_sections()
    toc = "".join(f'<li><a href="#mod-{m}">{E(m)}</a></li>' for m, _, _ in modules)
    body = []
    for name, doc, members in modules:
        body.append(f'<section id="mod-{name}" class="doc-section"><h2><code>vbrobot_community.{E(name)}</code></h2><p>{E(doc)}</p>')
        for member, kind, sig, mdoc, methods in members:
            body.append(f'<div class="api-item"><h3><span class="kw">{kind}</span> <code>{E(member)}{E(sig)}</code></h3><p>{E(mdoc)}</p>')
            if methods:
                body.append("<dl>" + "".join(f"<dt><code>{E(m)}{E(s)}</code></dt><dd>{E(d) or '—'}</dd>" for m, s, d in methods) + "</dl>")
            body.append("</div>")
        body.append("</section>")
    return page_head("API", t["api_title"], t["api_body"]) + docs_shell(lang, "Modules", toc, "".join(body))


def contribute(lang):
    t = UI[lang]
    guide = next(g for g in GUIDES if g["id"] == "contribute")
    checks = "".join(f'<li><label><input type="checkbox"> {E(c)}</label></li>' for c in t["checks"])
    links = [(f"{REPO}/blob/main/CONTRIBUTING.md", "CONTRIBUTING.md"),
             (f"{REPO}/blob/main/.github/PULL_REQUEST_TEMPLATE.md", "Pull request template"),
             (f"{REPO}/discussions", t["discussions"]), (f"{REPO}/issues/new/choose", t["issues"])]
    link_items = "".join(f'<li><a href="{h}">{E(l)} →</a></li>' for h, l in links)
    blocks = "".join(render_block(b, lang) for b in guide["blocks"])
    return page_head("Pull request · CI · Review", t["contrib_title"], t["contrib_body"]) + f"""
<section><div class="wrap">{flow(t)}</div></section>
<section class="band"><div class="wrap split"><div class="prose">{blocks}
<p><a class="link-arrow" href="{url(lang, 'docs', 'develop')}">{E(t['guide_cta'])} →</a></p></div>
<div class="card"><h2>{E(t['checklist'])}</h2><ul class="checks">{checks}</ul><ul class="links">{link_items}</ul></div></div></section>"""


def build():
    if OUT.is_symlink():
        raise ValueError("Output symlink forbidden")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    items, profs = catalog(), profiles()
    (OUT / "catalog.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "profiles.json").write_text(json.dumps(profs, ensure_ascii=False, indent=2), encoding="utf-8")
    for asset in ASSETS:
        shutil.copyfile(SITE / asset, OUT / asset)
    (OUT / "media").mkdir()
    for media in sorted(MEDIA.iterdir()):
        if media.suffix in (".mp4", ".jpg") and media.is_file() and not media.is_symlink():
            shutil.copyfile(media, OUT / "media" / media.name)
    sim_scripts = ("app.js", "sim.js")
    for lang in LANGS:
        t = UI[lang]
        pages = {
            "home": (home(lang, items, profs), "VBrobot Community", t["tagline"], profs, sim_scripts),
            "simulator": (simulator(lang, profs), f"{t['sim_title']} — VBrobot Community", t["sim_body"], profs, sim_scripts),
            "physics": (physics3d(lang), f"{C3.T[lang]['nav']} — {C3.T[lang]['home_title']} — VBrobot Community",
                        C3.T[lang]["lead"], None, ("app.js",)),
            "security": (security(lang), f"{CS.T[lang]['nav']} — {CS.T[lang]['title']} — VBrobot Community",
                         CS.T[lang]["lead"], None, ("app.js",)),
            "docs": (docs(lang), f"{t['docs_title']} — VBrobot Community", t["docs_body"], None, ("app.js",)),
            "examples": (examples(lang, profs), f"{t['ex_title']} — VBrobot Community", t["ex_body"], None, ("app.js",)),
            "api": (api(lang), f"{t['api_title']} — VBrobot Community", t["api_body"], None, ("app.js",)),
            "contribute": (contribute(lang), f"{t['contrib_title']} — VBrobot Community", t["contrib_body"], None, ("app.js",)),
        }
        for name, (content, title, description, data, scripts) in pages.items():
            target = OUT / lang / PAGES[name]
            target.mkdir(parents=True, exist_ok=True)
            (target / "index.html").write_text(layout(lang, name, content, title, description, data, scripts), encoding="utf-8")
    root = layout("vi", "home", home("vi", items, profs), "VBrobot Community", UI["vi"]["tagline"], profs, sim_scripts)
    (OUT / "index.html").write_text(root.replace('data-root="no"', 'data-root="yes"', 1), encoding="utf-8")
    actions = f'<div class="actions"><a class="btn primary" href="{BASE}vi/">Trang chủ</a><a class="btn" href="{BASE}en/">Home</a></div>'
    missing = page_head("404", "404", "Trang không tồn tại · Page not found", actions)
    (OUT / "404.html").write_text(layout("en", "404", missing, "404 — VBrobot Community", "Page not found"), encoding="utf-8")
    (OUT / ".nojekyll").touch()


if __name__ == "__main__":
    build()
