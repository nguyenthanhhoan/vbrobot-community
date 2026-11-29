"""Offline static website smoke tests."""
import json
import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit
import build


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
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


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build()

    def test_pages_and_links(self):
        root = build.OUT
        for name in ("index.html", "404.html", "vi/index.html", "en/index.html",
                     "vi/api/index.html", "en/api/index.html",
                     "vi/contribute/index.html", "en/contribute/index.html"):
            self.assertTrue((root / name).is_file(), name)
        for path in root.rglob("*.html"):
            page = Page(path)
            for link in page.links:
                with self.subTest(page=path.name, link=link):
                    url = urlsplit(link)
                    if url.scheme or url.netloc:
                        self.assertFalse(url.scheme not in ("https",))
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

    def test_catalog_and_home(self):
        items = json.loads((build.OUT / "catalog.json").read_text())
        self.assertEqual(items, build.catalog())
        for name in ("index.html", "vi/index.html", "en/index.html"):
            page = Page(build.OUT / name)
            self.assertTrue({"overview","features","quickstart","plugins","robot",
                             "start-demo","stop-demo","search","capability"} <= page.ids)


if __name__ == "__main__":
    unittest.main()
