"""Offline static website smoke tests."""
import json
import re
import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit

import build

PAGES = ("index.html", "404.html") + tuple(
    f"{lang}/{page}index.html" for lang in build.LANGS for page in build.PAGES.values())


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.scripts = []
        self.data = None
        self._in_data = False
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise AssertionError("Duplicate ID: " + attrs["id"])
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])
        if tag == "script":
            self.scripts.append(attrs)
            self._in_data = attrs.get("type") == "application/json"

    def handle_data(self, data):
        if self._in_data:
            self.data = (self.data or "") + data

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_data = False


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build()

    def test_pages_and_links(self):
        root = build.OUT
        for name in PAGES:
            self.assertTrue((root / name).is_file(), name)
        for path in root.rglob("*.html"):
            page = Page(path)
            for link in page.links:
                with self.subTest(page=str(path.relative_to(root)), link=link):
                    url = urlsplit(link)
                    if url.scheme or url.netloc:
                        self.assertEqual(url.scheme, "https")
                        continue
                    if url.path.startswith(build.BASE):
                        target = root / url.path[len(build.BASE):]
                    elif url.path:
                        target = path.parent / url.path
                    else:
                        target = path
                    if target.is_dir():
                        target /= "index.html"
                    self.assertTrue(target.is_file(), str(target))
                    if url.fragment:
                        self.assertIn(url.fragment, Page(target).ids)

    def test_scripts_are_local_and_not_inline(self):
        for path in build.OUT.rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            self.assertIn("Content-Security-Policy", text)
            for script in Page(path).scripts:
                with self.subTest(page=path.name, script=script):
                    if script.get("type") == "application/json":
                        continue
                    self.assertTrue(script.get("src", "").startswith(build.BASE))

    def test_catalog_and_home(self):
        items = json.loads((build.OUT / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(items, build.catalog())
        for name in ("index.html", "vi/index.html", "en/index.html"):
            page = Page(build.OUT / name)
            self.assertTrue({"overview", "features", "quickstart", "plugins", "profiles", "workflow",
                             "community", "hero-sim", "search", "capability"} <= page.ids)

    def test_simulator_covers_every_profile(self):
        profiles = json.loads((build.SITE / "profiles.json").read_text(encoding="utf-8"))
        names = [p["name"] for p in profiles]
        self.assertEqual(names, ["industrial-6", "linear-3", "mobile", "quadruped", "humanoid",
                                 "humanoid-26", "humanoid-42"])
        sim = (build.SITE / "sim.js").read_text(encoding="utf-8")
        for lang in build.LANGS:
            page = Page(build.OUT / lang / "simulator" / "index.html")
            self.assertEqual(json.loads(page.data), profiles)
            self.assertTrue({"sim-canvas", "sim-play", "sim-stop", "sim-reset", "sim-joints", "sim-log"} <= page.ids)
            for name in names:
                self.assertIn("p-" + name, page.ids)
        for name in names:
            self.assertIn(f'"{name}"', sim)

    def test_guides(self):
        expected = {"architecture", "install", "integrate", "develop", "test", "evaluate", "upgrade", "contribute", "troubleshoot"}
        for lang in build.LANGS:
            page = Page(build.OUT / lang / "docs" / "index.html")
            self.assertTrue(expected <= page.ids, lang)
            text = (build.OUT / lang / "docs" / "index.html").read_text(encoding="utf-8")
            self.assertIn("keep_above_start", text)
            self.assertIn("physics-hil", page.ids)
            self.assertIn("HilBridge", text)

    def test_physics_3d_page(self):
        media = {p.name for p in (build.OUT / "media").iterdir()}
        for stem, script in build.C3.VIDEOS:
            self.assertTrue({stem + ".mp4", stem + ".jpg"} <= media, stem)
            self.assertTrue((build.ROOT / "examples" / script).is_file(), script)
        for profile, _, _ in build.C3.ROBOTS:
            self.assertIn(f"robot-{profile}.jpg", media)
        for stem, script in build.C3.REAL_VIDEOS:
            self.assertTrue({stem + ".mp4", stem + ".jpg"} <= media, stem)
            self.assertTrue((build.ROOT / "examples" / script).is_file(), script)
        for name, *_ in build.C3.REAL:
            self.assertIn(f"real-{name}.jpg", media)
            self.assertTrue(list((build.ROOT / "models").glob(f"*/vbrobot.json")))
        for lang in build.LANGS:
            html_text = (build.OUT / lang / "3d" / "index.html").read_text(encoding="utf-8")
            page = Page(build.OUT / lang / "3d" / "index.html")
            self.assertTrue({"physics", "robots", "real", "videos", "hil", "boards", "start", "flash", "api-3d", "trouble"} <= page.ids)
            for ref in re.findall(r'(?:src|poster)="/vbrobot-community/(media/[^"]+)"', html_text):
                self.assertTrue((build.OUT / ref).is_file(), ref)
            self.assertIn("sim3d", Page(build.OUT / lang / "index.html").ids)

    def test_securelink_page(self):
        for lang in build.LANGS:
            page = Page(build.OUT / lang / "security" / "index.html")
            self.assertTrue({"layers", "start", "examples-secure"} <= page.ids)
            self.assertTrue(any("releases/tag/core-v1.5.0" in url for url in page.links))
            for number in range(56, 60):
                self.assertTrue(any(f"/{number}_" in url for url in page.links))

    def test_examples_page(self):
        items = build.examples_catalog()
        self.assertEqual(len(items), 60)
        for lang in build.LANGS:
            path = build.OUT / lang / "examples" / "index.html"
            page = Page(path)
            text = path.read_text(encoding="utf-8")
            self.assertTrue({"ex-run", "ex-how", "ex-sil", "ex-hil", "ex-catalog", "ex-featured", "ex-search", "ex-profile", "ex-count"} <= page.ids)
            for item in items:
                self.assertIn("ex-" + item["file"][:2], page.ids)
                self.assertIn(build.E(item["title"][lang]), text)
                self.assertIn(f"/blob/main/examples/{item['file']}", text)
            self.assertIn("CellStopped", text)                     # bridge.py source is embedded
            self.assertIn("create_sil_guardian", text)             # sil_bridge.py source is embedded
            self.assertIn("VBHIL_VIRTUAL_MCU", text)               # physics_bridge.py source is embedded
            home_path = build.OUT / lang / "index.html"
            self.assertIn("examples-teaser", Page(home_path).ids)
            for entry in (home_path, path, build.OUT / lang / "3d" / "index.html"):
                text = entry.read_text(encoding="utf-8")
                self.assertIn(f"{build.BASE}{lang}/docs/#distributed-hil", text)
                self.assertIn("Core 1.5.0", text)
            guide = Page(build.OUT / lang / "docs" / "index.html")
            self.assertIn("distributed-hil", guide.ids)


if __name__ == "__main__":
    unittest.main()
