"""The personal reader indexes Wiki pages. It must never serve the raw collection."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from modules.ledger import wiki


class WikiReaderTests(unittest.TestCase):
    def test_index_covers_catalog_without_exposing_body_or_logs(self):
        result = wiki.query(include_drafts=True)
        self.assertTrue(result["ok"])
        self.assertEqual(result["items"][0]["id"], "overview")
        index = (ROOT / "knowledge/wiki/index.md").read_text(encoding="utf-8")
        expected = set(re.findall(r"^\| ([a-z0-9-]+) \|", index, re.MULTILINE))
        actual = {item["id"] for item in result["items"]}
        self.assertEqual(actual, {s for s in expected if s != "id" and not s.startswith("log-")})
        self.assertEqual(len(actual), sum(result["counts"].values()))
        self.assertNotIn("body", result["items"][0])
        self.assertNotIn("sources", result["items"][0])
        self.assertEqual(result["skipped"], 0)

    def test_code_topic_full_text_and_glossary_match(self):
        for q, kind, first in [
            ("600036", "entity", "china-merchants-bank"),
            ("竞争优势", "concept", "moat"),
            ("ROE", "concept", "roe"),
            ("招商银行 净息差", "entity", "china-merchants-bank"),
        ]:
            result = wiki.query(q=q, kind=kind)
            self.assertEqual(result["items"][0]["id"], first)
            self.assertTrue(all(item["type"] == kind for item in result["items"]))
        self.assertEqual(wiki.query(q="NoSuchPage987654")["items"], [])

    def test_article_sources_links_and_backlinks(self):
        page = wiki.query(page_id="china-merchants-bank")["page"]
        self.assertIn("600036.SH", page["tags"])
        self.assertIn("招商银行", page["body"])
        self.assertIn("2026-05-15", [item.get("date") for item in page["sources"]])
        self.assertIn("moat", {item["id"] for item in page["links"]})
        self.assertNotIn(page["id"], {item["id"] for item in page["links"]})
        moat = wiki.query(page_id="moat")["page"]
        self.assertIn(page["id"], {item["id"] for item in moat["backlinks"]})
        momentum = wiki.query(page_id="momentum")["page"]
        self.assertIn("趋势跟踪", momentum["tags"])
        self.assertIn("factor-investing", {item["id"] for item in momentum["links"]})

    def test_ids_are_keys_not_paths_and_input_is_bounded(self):
        for page_id in ("../../.env", "../raw/secret.md", "sources\\hidden", "log", "index", "overview.md"):
            self.assertIn(wiki.query(page_id=page_id)["status"], [400, 404])
        self.assertEqual(wiki.query(q="x" * 512)["status"], 400)
        self.assertEqual(wiki.query(kind="raw")["status"], 400)

    def test_edits_refresh_cache_and_invalid_files_are_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "wiki/entities"
            folder.mkdir(parents=True)
            item = folder / "demo.md"
            item.write_text("---\nid: demo\ntitle: 测试\ntype: entity\n---\n仅供测试", encoding="utf-8")
            (folder / "malformed.md").write_bytes(b"\x80\xff")
            (folder / "other-name.md").write_text("---\nid: demo\ntitle: 重名\n---\n", encoding="utf-8")
            (base / "raw").mkdir()
            secret = base / "raw/hidden.md"
            secret.write_text("---\nid: hidden\ntitle: 秘密\ntype: entity\n---\n非公开", encoding="utf-8")
            try:
                (folder / "hidden.md").symlink_to(secret)
            except OSError:  # Windows may require Developer Mode.
                pass
            result = wiki.query(base=base)
            self.assertEqual([item["id"] for item in result["items"]], ["demo"])
            self.assertGreaterEqual(result["skipped"], 2)
            self.assertEqual(wiki.query(base=base, page_id="hidden")["status"], 404)
            item.write_text(item.read_text(encoding="utf-8") + "\n新增内容", encoding="utf-8")
            self.assertEqual(wiki.query(base=base, q="新增内容")["items"][0]["id"], "demo")
            item.unlink()
            self.assertEqual(wiki.query(base=base, page_id="demo")["status"], 404)

    def test_drafts_are_opt_in_for_search_results_articles_and_backlinks(self):
        draft = "qld-qqq-120ma-tactical-strategy"
        self.assertFalse(any(p["status"] == "draft" for p in wiki.query()["items"]))
        self.assertNotIn(draft, {p["id"] for p in wiki.query(q="120 日均线")["items"]})
        self.assertEqual(wiki.query(page_id=draft)["status"], 404)
        self.assertIn(draft, {p["id"] for p in wiki.query(q="120 日均线", include_drafts=True)["items"]})
        for enabled in [True, False]:
            page = wiki.query(page_id="momentum", include_drafts=enabled)["page"]
            self.assertEqual(draft in {p["id"] for p in page["backlinks"]}, enabled)
            match = wiki.query(q="momentum", include_drafts=enabled)["items"][0]
            self.assertEqual(match["references"], len(page["backlinks"]))

    def test_source_preserves_provider_metric_and_date(self):
        page = wiki.query(page_id="qld-qqq-120ma-tactical-strategy", include_drafts=True)["page"]
        self.assertIn(
            {
                "type": "data",
                "provider": "Yahoo Finance",
                "metric": "QQQ/QLD adjusted close daily backtest",
                "date": "2026-07-02",
            },
            page["sources"],
        )

    def test_cursor_stable_complete_and_bounded_for_a_filtered_query(self):
        expected = wiki.query(kind="entity")["items"]
        self.assertGreater(len(expected), 3)
        rows, cursor = [], ""
        for _ in range(len(expected)):
            batch = wiki.query(kind="entity", cursor=cursor, limit=3)
            self.assertLessEqual(len(batch["items"]), 3)
            self.assertEqual(batch["total"], len(expected))
            rows.extend(batch["items"])
            cursor = batch["nextCursor"]
            if cursor is None:
                break
        self.assertEqual(rows, expected)
        for bad in [dict(limit=0), dict(limit=101), dict(cursor="../raw"), dict(cursor="not-here")]:
            self.assertEqual(wiki.query(**bad)["status"], 400)

    def test_quick_access_links_are_valid_wiki_page_ids(self):
        index = (ROOT / "knowledge/wiki/index.md").read_text(encoding="utf-8")
        quick = index.split("## 常用入口")[1].split("运行 ")[0]
        links = re.findall(r"\[\[([a-z0-9-]+)\|", quick)
        self.assertGreaterEqual(len(links), 6)
        for page_id in links:
            self.assertTrue(wiki.query(page_id=page_id)["ok"])
