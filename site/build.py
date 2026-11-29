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


def page(lang, content, title="VBrobot Community", root=False):
    vi = lang == "vi"
    labels = ["Giới thiệu","Tính năng","Bắt đầu","Plugin","Tài liệu API","Đóng góp","Cộng đồng"] if vi else ["Overview","Features","Quick start","Plugins","API docs","Contribute","Community"]
    links = ["#overview","#features","#quickstart","#plugins","api/","contribute/","#community"]
    nav = "".join(f'<a href="{BASE}{lang}/{link}">{label}</a>' for label,link in zip(labels,links))
    footer = " · ".join(f'<a href="{REPO}/blob/main/{file}">{label}</a>' for file,label in [("LICENSE","Apache-2.0"),("SECURITY.md","Security"),("CODE_OF_CONDUCT.md","Code of Conduct")])
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="VBrobot Community — public robotics SDK and SIL simulation"><meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="Simulation-only community robotics SDK"><link rel="icon" href="{BASE}logo.svg"><link rel="stylesheet" href="{BASE}style.css"><script defer src="{BASE}app.js"></script></head>
<body data-root="{'yes' if root else 'no'}"><a class="skip" href="#main">Skip to content</a><header><a href="{BASE}"><img src="{BASE}logo.svg" width="36" height="36" alt=""> VBrobot Community</a><nav aria-label="Navigation">{nav}</nav><div><a data-lang="vi" href="{BASE}vi/">VI</a> · <a data-lang="en" href="{BASE}en/">EN</a></div></header><main id="main">{content}</main><footer>{footer} · <a href="{REPO}">GitHub</a></footer></body></html>"""


def ci_badge():
    import os
    status = os.environ.get("COMMUNITY_CI_STATUS", "unknown")
    if status not in ("success", "failure", "pending", "unknown"):
        status = "unknown"
    return f'<span class="badge" data-ci="{status}">CI: {status} (build snapshot)</span>'


def code(value):
    return '<div class="code"><button data-copy type="button">Copy</button><pre><code>'+E(value)+'</code></pre></div>'


def feature_icon(index):
    paths = [
        "M4 9l12-6 12 6v14l-12 6-12-6z M4 9l12 6 12-6 M16 15v14",
        "M5 26h22 M9 26v-7l9-7-5-7 M18 12l8 4",
        "M16 3l11 5v9c0 6-11 12-11 12S5 23 5 17V8z M11 16l4 4 7-8",
        "M10 3h12l7 7v12l-7 7H10l-7-7V10z M11 11h10v10H11z",
        "M3 6h26v20H3z M8 12l5 4-5 4 M17 20h7",
        "M8 5v22 M24 5v8l-16 8 M20 9l4 4 4-4",
        "M3 4h11v11H3z M18 4h11v11H18z M3 19h11v10H3z M18 19h11v10H18z",
    ]
    return f'<svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><path d="{paths[index]}" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>'


def contribution(lang):
    vi = lang == "vi"
    steps = ["Fork","Plugin","PR","CI","Review","Merge","Website"]
    diagram = '<svg class="architecture" viewBox="0 0 640 220" role="img" aria-label="Fork to website contribution workflow">'
    for i, step in enumerate(steps):
        x, y = 12 + (i % 4)*157, 20 + (i//4)*110
        diagram += f'<rect x="{x}" y="{y}" width="130" height="55" rx="8" fill="none" stroke="currentColor"/><text x="{x+65}" y="{y+33}" text-anchor="middle" fill="currentColor">{step}</text>'
        if i not in (3,6):
            diagram += f'<path d="M{x+130} {y+27}h25l-6 -5m6 5l-6 5" fill="none" stroke="currentColor"/>'
    diagram += '<path d="M548 75v30H77v25l-5-6m5 6l5-6" fill="none" stroke="currentColor"/></svg>'
    checks = ["Manifest hợp lệ","Kiểm thử mã tin cậy","Quyền tối thiểu","Không chứa mã private","Không điều khiển phần cứng"] if vi else ["Valid manifest","Trusted code tested","Least privilege","No private code","No hardware control"]
    return '<h1>'+("Đóng góp" if vi else "Contribute")+'</h1>'+diagram+'<h2>Checklist</h2><ul>'+''.join('<li><label><input type="checkbox"> '+E(c)+'</label></li>' for c in checks)+f'</ul><a href="{REPO}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>'


def home(lang, items):
    vi = lang == "vi"
    d = json.loads((SITE / (lang+".json")).read_text(encoding="utf-8"))
    def tr(a,b): return a if vi else b
    parts = [f'<section class="hero"><img src="{BASE}logo.svg" width="80" height="80" alt="VBrobot"><p class="eyebrow">COMMUNITY SDK / 0.1.0</p><h1>{E(d["hero"])}</h1><p>{E(d["intro"])}</p><a class="cta" href="#quickstart">{E(d["start"])}</a> <a class="cta" href="{REPO}">GitHub</a><p class="badges"><a href="{REPO}/actions/workflows/ci.yml">{ci_badge()}</a> · v0.1.0 · Apache-2.0 · Python 3.10+</p></section>']
    parts.append('<section id="overview"><h2>'+tr("Giới thiệu","Overview")+'</h2><p>'+tr("Nền tảng hướng tới học tập, phát triển và thử nghiệm robot cho sinh viên, nhà phát triển và doanh nghiệp.","A platform for robotics learning, development and experimentation for students, developers and businesses.")+'</p><svg class="architecture" viewBox="0 0 640 160" role="img" aria-label="Private core separate from public SDK, plugins and SIL"><g fill="none" stroke="currentColor"><rect x="10" y="20" width="180" height="50" rx="8"/><path d="M205 10v140" stroke-dasharray="5 5"/><rect x="220" y="20" width="200" height="50" rx="8"/><rect x="440" y="20" width="190" height="50" rx="8"/><path d="M420 45h20M535 70v35"/><rect x="440" y="105" width="190" height="45" rx="8"/></g><g fill="currentColor" text-anchor="middle" font-size="15"><text x="100" y="50">Private core</text><text x="320" y="50">Community SDK</text><text x="535" y="50">Plugin</text><text x="535" y="133">Sandbox SIL</text></g></svg><strong>Simulation only</strong></section>')
    features = [("Sandbox SIL","SIL sandbox"),("Robot đa cấu hình","Robot profiles"),("Quyền mặc định từ chối","Deny-by-default capabilities"),("STOP một chiều","Latched STOP"),("CLI","CLI"),("CI tự kiểm thử","Automated CI"),("Danh mục plugin","Plugin catalog")]
    descriptions = d["feature_descriptions"]
    if len(descriptions) != len(features):
        raise ValueError("Expected one description per feature card")
    parts.append('<section id="features"><h2>'+E(d["features"]["title"])+'</h2><div class="grid">'+''.join('<article>'+feature_icon(i)+'<h3>'+E(tr(a,b))+'</h3><p>'+E(descriptions[i])+'</p></article>' for i,(a,b) in enumerate(features))+'</div></section>')
    parts.append('<section id="quickstart"><h2>'+E(d["quickstart"]["title"])+'</h2><p>'+E(d["quickstart"]["body"])+'</p><div role="group" aria-label="Operating system">'+''.join(f'<button data-os="{os}" aria-pressed="{str(i==0).lower()}">{os}</button>' for i,os in enumerate(("macOS","Linux","Windows")))+'</div>')
    for i,os in enumerate(("macOS","Linux","Windows")):
        py = "py" if os=="Windows" else "python3"
        parts.append(f'<div data-platform="{os}"'+(' hidden' if i else '')+'>'+code(py+' -m pip install "git+'+REPO+'.git#subdirectory=sdk"')+'</div>')
    parts.append(code("vbrobot-community new-plugin my-plugin\nvbrobot-community validate my-plugin\nvbrobot-community run my-plugin --trust-local --ticks 10 --seed 42")+ '<h3>'+tr("Plugin tối thiểu","Minimal plugin")+'</h3>'+code("from vbrobot_community.plugin import Plugin\n\nclass Example(Plugin):\n    def on_tick(self, context):\n        pass")+'<h3>'+tr("JSON minh họa","Illustrative JSON")+'</h3>'+code(json.dumps({"ticks":10,"violations":[],"stopped":True,"physical_release_allowed":False},indent=2))+'</section>')
    parts.append('<section id="plugins"><h2>'+E(d["catalog"])+'</h2><p>'+E(d["catalog_note"])+'</p><label>'+tr("Tìm kiếm","Search")+' <input id="search" type="search"></label> <label>Capability <select id="capability"><option value="">All</option>'+''.join(f'<option>{E(c)}</option>' for c in sorted({c for item in items for c in item["capabilities"]}))+'</select></label><div class="grid">')
    from urllib.parse import quote
    for item in items:
        parts.append(f'<article data-plugin="{E(",".join(item["capabilities"]),quote=True)}"><h3>{E(item["name"])}</h3><p>{E(item["description"])}</p><p>{E(item["version"])} · {E(item["author"])}</p><p>'+''.join(f'<span class="badge">{E(c)}</span> ' for c in item["capabilities"])+f'</p><a href="{REPO}/tree/main/plugins/{quote(item["name"],safe="")}">Source</a></article>')
    parts.append('</div></section><section><h2>'+tr("Demo minh họa","Illustrative demo")+'</h2><p>'+tr("Mô hình JavaScript độc lập, không phải SDK thật. STOP không thể đảo ngược trong phiên.","Independent JavaScript illustration, not the SDK. STOP cannot be reversed during this session.")+'</p><canvas id="robot" width="640" height="300" aria-label="Six-link robot illustration">Robot illustration</canvas><p><button id="start-demo">Start</button> <button id="stop-demo">STOP</button> <span id="demo-status" role="status">READY</span></p></section>')
    parts.append(f'<section id="api"><h2>{E(d["api"])}</h2><a href="{BASE}{lang}/api/">API documentation</a></section>')
    parts.append('<section id="contribute"><h2>'+E(d["contribute"]["title"])+'</h2><p>'+E(d["contribute"]["body"])+'</p><ol class="process">'+''.join('<li>'+x+'</li>' for x in ["Fork","Plugin","PR","CI","Review","Merge","Website"])+'</ol><p>'+tr("Checklist: manifest, kiểm thử, quyền tối thiểu, không chứa mã private.","Checklist: manifest, tests, least privilege, no private code.")+f'</p><a href="{BASE}{lang}/contribute/">{tr("Hướng dẫn chi tiết","Detailed guide")}</a></section>')
    parts.append(f'<section id="community"><h2>{E(d["community"]["title"])}</h2><p>{E(d["community"]["body"])}</p><a href="{REPO}/issues">Issues</a> · <a href="{REPO}/discussions">Discussions</a></section>')
    return "".join(parts)


def build():
    if OUT.is_symlink():
        raise ValueError("Output symlink forbidden")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    items = catalog()
    (OUT / "catalog.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    for asset in ("style.css","logo.svg","app.js"):
        shutil.copyfile(SITE / asset, OUT / asset)
    for lang in ("vi","en"):
        target = OUT / lang
        (target / "api").mkdir(parents=True)
        (target / "index.html").write_text(page(lang,home(lang,items)),encoding="utf-8")
        (target / "contribute").mkdir()
        (target / "contribute" / "index.html").write_text(page(lang,contribution(lang)),encoding="utf-8")
        docs = api_docs()
        import re
        names = re.findall(r"<h3>(.*?)</h3>",docs)
        toc = '<ul>'+''.join(f'<li><a href="#module-{i}">{name}</a></li>' for i,name in enumerate(names))+'</ul>'
        for i,name in enumerate(names):
            docs=docs.replace(f"<h3>{name}</h3>",f'<h3 id="module-{i}">{name}</h3>',1)
        (target / "api" / "index.html").write_text(page(lang,"<h1>API documentation</h1>"+toc+docs,"API — VBrobot Community"),encoding="utf-8")
    (OUT / "index.html").write_text(page("vi",home("vi",items),root=True),encoding="utf-8")
    (OUT / "404.html").write_text(page("en",f'<h1>404</h1><a href="{BASE}">Home / Trang chủ</a>'),encoding="utf-8")
    (OUT / ".nojekyll").touch()


if __name__ == "__main__":
    build()
