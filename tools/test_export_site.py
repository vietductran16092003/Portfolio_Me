"""Chạy: python -m unittest discover -s tools"""
import json
import tempfile
import unittest
from pathlib import Path

from export_site import ROOT, export


class ExportSiteTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "site"
        export(self.out)

    def read(self, name):
        return (self.out / name).read_text(encoding="utf-8")

    def test_only_public_files_are_exported(self):
        files = sorted(p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file())
        self.assertEqual(files, ["css/site.css", "data/en.json", "data/vi.json", "img/avatar-platform.webp", "img/eco-arch.webp", "index.html",
                                 "js/i18n.js", "js/render.js", "js/theme.js", "js/ui.json", "photo.jpg"])

    def test_data_is_localized_and_grouped_like_the_api(self):
        seed = json.loads((ROOT / "database" / "seed_content.json").read_text(encoding="utf-8"))
        for lang in ("vi", "en"):
            data = json.loads(self.read(f"data/{lang}.json"))
            self.assertEqual(data["info"]["headline"], seed["info"]["headline"][lang])
            self.assertTrue(data["info"]["hasPhoto"])
            self.assertEqual(len(data["directions"]), len(seed["items"]["direction"]))
            self.assertEqual(len(data["projects"]), len(seed["items"]["project"]))

    def test_repo_photo_is_published(self):
        self.assertEqual((self.out / "photo.jpg").read_bytes(), (ROOT / "frontend" / "photo.jpg").read_bytes())
        self.assertIn('"/photo.jpg"', self.read("js/render.js"))

    def test_page_reads_static_data_not_the_api(self):
        html = self.read("index.html")
        self.assertIn('"/data/" + lang + ".json"', html)
        self.assertNotIn("/api/", html)

    def test_running_twice_replaces_stale_files(self):
        (self.out / "old.txt").write_text("x")
        export(self.out)
        self.assertFalse((self.out / "old.txt").exists())

    def test_export_from_running_app_takes_its_content_and_photo(self):
        def fetch(path):
            if path == "/api/photo":
                return b"PNGDATA", "image/png"
            lang = path.rsplit("=", 1)[1]
            return json.dumps({"info": {"name": "N-" + lang, "hasPhoto": True}}).encode(), "application/json"

        export(self.out, fetch=fetch)
        self.assertEqual(json.loads(self.read("data/en.json"))["info"]["name"], "N-en")
        self.assertEqual((self.out / "photo.png").read_bytes(), b"PNGDATA")
        self.assertIn('"/photo.png"', self.read("js/render.js"))
        self.assertNotIn("/api/", self.read("js/render.js"))


if __name__ == "__main__":
    unittest.main()
