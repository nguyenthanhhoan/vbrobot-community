"""Build public documentation without importing plugin or SDK code."""
import ast
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = SITE / "dist"
REPO = "https://github.com/nguyenthanhhoan/vbrobot-community"
BASE = "/vbrobot-community/"
E = html.escape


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


def api_docs():
    parts = []
    for path in sorted((ROOT / "sdk/src/vbrobot_community").glob("*.py")):
        if path.stem not in {"plugin", "capabilities", "sandbox", "telemetry", "testing", "local_runner"}:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        parts.append("<h3>" + E(path.stem) + "</h3><p>" + E(ast.get_docstring(tree) or "") + "</p>")
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and not node.name.startswith("_"):
                parts.append("<h4>" + E(node.name) + "</h4><p>" + E(ast.get_docstring(node) or "") + "</p>")
                if isinstance(node, ast.ClassDef):
                    for method in node.body:
                        if isinstance(method, ast.FunctionDef) and not method.name.startswith("_"):
                            parts.append("<p><code>" + E(method.name) + "</code> — " + E(ast.get_docstring(method) or "") + "</p>")
    return "".join(parts)


def page(lang, content, title="VBrobot Community"):
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><link rel="stylesheet" href="{BASE}style.css"></head>
<body><header><a href="{BASE}">VBrobot Community</a><nav aria-label="Language"><a href="{BASE}vi/">Tiếng Việt</a> · <a href="{BASE}en/">English</a></nav></header>
<main>{content}</main><footer>VBrobot Community · Simulation only · <a href="{REPO}">GitHub</a></footer></body></html>"""


def build():
    if OUT.is_symlink():
        raise ValueError("Output symlink forbidden")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    items = catalog()
    (OUT / "catalog.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copyfile(SITE / "style.css", OUT / "style.css")
    for lang in ("vi", "en"):
        data = json.loads((SITE / (lang + ".json")).read_text(encoding="utf-8"))
        sections = [f'<section class="hero"><p class="eyebrow">COMMUNITY SDK / 0.1.0</p><h1>{E(data["hero"])}</h1><p>{E(data["intro"])}</p><a class="cta" href="#quickstart">{E(data["start"])}</a></section>']
        for key in ("features", "quickstart", "contribute", "community"):
            section = data[key]
            sections.append(f'<section id="{key}"><h2>{E(section["title"])}</h2><p>{E(section["body"])}</p>')
            if key == "quickstart":
                sections.append("<pre><code>" + E("python -m pip install git+" + REPO + ".git#subdirectory=sdk\nvbrobot-community new-plugin my-plugin\nvbrobot-community validate my-plugin\nvbrobot-community run my-plugin --trust-local --ticks 10 --seed 42") + "</code></pre>")
            if key == "community":
                sections.append(f'<p><a href="{REPO}/issues">Issues</a> · <a href="{REPO}/discussions">Discussions</a></p>')
            sections.append("</section>")
        sections.append(f'<section id="plugins"><h2>{E(data["catalog"])}</h2><p>{E(data["catalog_note"])}</p><div class="grid">')
        for item in items:
            sections.append(f'<article><h3>{E(item["name"])}</h3><p>{E(item["description"])}</p><p>{E(item["version"])} · {E(item["license"])}</p><p>{E(", ".join(item["capabilities"]))}</p></article>')
        sections.append("</div></section>")
        sections.append(f'<section id="api"><h2>{E(data["api"])}</h2>{api_docs()}</section>')
        target = OUT / lang
        target.mkdir()
        (target / "index.html").write_text(page(lang, "".join(sections)), encoding="utf-8")
    (OUT / "index.html").write_text(page("vi", '<h1>VBrobot Community</h1><p>Chọn ngôn ngữ / Choose language</p><p><a href="vi/">Tiếng Việt</a> · <a href="en/">English</a></p>'), encoding="utf-8")
    (OUT / "404.html").write_text(page("en", f'<h1>404</h1><p>Không tìm thấy trang / Page not found.</p><a href="{BASE}">Home / Trang chủ</a>'), encoding="utf-8")
    (OUT / ".nojekyll").touch()


if __name__ == "__main__":
    build()
