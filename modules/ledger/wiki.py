"""Read-only local Wiki index. Only known page ids can be opened."""

from __future__ import annotations

import csv
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parents[2] / "knowledge"
SECTIONS = {
    "entities": "entity",
    "concepts": "concept",
    "analyses": "analysis",
    "portfolios": "portfolio",
    "sources": "source",
}
PAGE_ID = re.compile(r"[a-z0-9-]{1,160}")
SCALAR = {"id", "title", "type", "version", "status", "summary", "effective_date", "domain"}
LISTS = {"topic", "tags", "see_also", "supersedes", "superseded_by"}
SOURCE = {
    "title",
    "author",
    "date",
    "publisher",
    "provider",
    "metric",
    "url",
    "context",
    "type",
    "ref",
    "original_publisher",
}
WIKILINK = re.compile(r"\[\[([a-z0-9-]+)(?:[|#][^\]\n]+)?\]\]")


def plain(text: str) -> str:
    text = text.strip()
    if len(text) >= 2 and text[0] in "'\"" and text[0] == text[-1]:
        text = text[1:-1]
    return text.strip()


def parse_page(content: str, stem: str, section: str) -> dict:
    """Recognize the scalars, lists and source mappings used in knowledge/schema."""
    if not content.startswith("---\n"):
        raise ValueError("missing frontmatter")
    meta, sep, body = content[4:].partition("\n---\n")
    if not sep:
        raise ValueError("missing page")
    page = {key: "" for key in SCALAR}
    page.update({key: [] for key in LISTS})
    page.update({"body": body.strip(), "sources": []})
    key = None
    for line in meta.splitlines():
        if not line or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            key, _, raw = line.partition(":")
            if key in SCALAR:
                page[key] = plain(raw)
            elif key in LISTS and raw.strip().startswith("["):
                values = next(csv.reader([raw.strip()[1:-1]], skipinitialspace=True))
                page[key] = [plain(value) for value in values if plain(value)]
        elif key in LISTS and line.lstrip().startswith("- "):
            page[key].append(plain(line.lstrip()[2:]))
        elif key == "sources":
            entry = line.strip()
            if entry == "-" or entry.startswith("- "):
                page["sources"].append({})
                entry = entry[1:].strip()
            field, _, value = entry.partition(":")
            if page["sources"] and field in SOURCE:
                page["sources"][-1][field] = plain(value)
    if page["id"] != stem or not page["title"] or page["type"] != section:
        raise ValueError("inconsistent id or type")
    return page


def glossary(content: str) -> dict[str, set[str]]:
    aliases = {}
    current = None
    for line in content.splitlines():
        heading = re.fullmatch(r"### ([a-z0-9-]+) — (.+)", line)
        if heading:
            current = heading[1]
            names = heading[2].split(" / ")
        elif current and line.startswith("**同义词**"):
            names = re.split("[、，,（）]", line.split("：", 1)[-1])
        else:
            continue
        for name in names:
            if name.strip():
                aliases.setdefault(name.strip().casefold(), set()).add(current)
    return aliases


def manifest(base: Path) -> tuple:
    """Build the cache key from the allowlist, never from a request path."""
    base = base.resolve()
    wiki = base / "wiki"
    if wiki.resolve() != wiki:
        raise OSError("unexpected content directory")
    files = [(wiki / "overview.md", "overview"), (base / "schema/glossary.md", "glossary")]
    for folder, kind in SECTIONS.items():
        directory = wiki / folder
        if directory.resolve() == directory and directory.is_dir():
            files.extend((path, kind) for path in sorted(directory.glob("*.md")))
    version = []
    for path, kind in files:
        try:
            if not PAGE_ID.fullmatch(path.stem) or path.resolve() != path or not path.is_file():
                continue
            attr = path.stat()
            version.append((path, kind, attr.st_mtime_ns, attr.st_size))
        except (OSError, RuntimeError):
            continue
    return tuple(version)


def link(page: dict) -> dict:
    return {key: page[key] for key in ("id", "title", "type")}


@lru_cache(maxsize=2)
def build_index(files: tuple):
    pages = {}
    aliases = {}
    skipped = 0
    for path, kind, _, size in files:
        try:
            if size > 2_000_000 or path.resolve() != path:
                raise ValueError("unexpected page")
            text = path.read_text(encoding="utf-8-sig")
            if kind == "glossary":
                aliases = glossary(text)
                continue
            page = parse_page(text, path.stem, kind)
            if path.stem in pages:
                raise ValueError("duplicate page")
            pages[path.stem] = page
        except (ValueError, csv.Error, OSError, RuntimeError):
            skipped += 1
    for page in pages.values():
        page.update(links=[], backlinks=[])
    for page in pages.values():
        references = [
            *page["superseded_by"],
            *page["see_also"],
            *WIKILINK.findall(page["body"]),
            *page["supersedes"],
        ]
        for key in dict.fromkeys(references):
            if key in pages and key != page["id"]:
                page["links"].append(link(pages[key]))
                pages[key]["backlinks"].append(link(page))
    return pages, aliases, skipped


def relevance(page: dict, term: str, aliases: dict) -> int:
    concepts = aliases.get(term, set())
    if term == page["id"] or page["id"] in concepts:
        return 100
    if term in page["title"].casefold():
        return 75
    if any(term in tag.casefold() for tag in page["tags"]):
        return 65
    if concepts.intersection(page["topic"]) or term in page["topic"]:
        return 45
    if term in (page["summary"] + " " + page["domain"] + " " + page["id"]).casefold():
        return 25
    if term in page["body"].casefold():
        return 10
    return 0


def query(
    *,
    q: str = "",
    kind: str = "",
    page_id: str = "",
    base: Path = KNOWLEDGE,
    include_drafts: bool = False,
    cursor: str = "",
    limit: int | None = None,
) -> dict:
    if (
        len(q) > 120
        or (page_id and not PAGE_ID.fullmatch(page_id))
        or (cursor and not PAGE_ID.fullmatch(cursor))
        or (limit is not None and (type(limit) is not int or not 1 <= limit <= 100))
        or kind not in {"", "overview", *SECTIONS.values()}
    ):
        return {"ok": False, "status": 400, "message": "请检查关键词或页面编号"}
    try:
        pages, aliases, skipped = build_index(manifest(base))
    except (OSError, RuntimeError):
        return {"ok": False, "status": 503, "message": "无法读取知识库目录"}
    # The cached index is shared by requests. Filter copies only, including backlinks.
    visible = {key for key, page in pages.items() if include_drafts or page["status"] != "draft"}

    def related(links):
        return [item for item in links if item["id"] in visible]

    if page_id:
        if page_id not in visible:
            return {"ok": False, "status": 404, "message": "未找到该知识页"}
        article = pages[page_id]
        return {
            "ok": True,
            "page": {**article, "links": related(article["links"]), "backlinks": related(article["backlinks"])},
        }
    terms = q.casefold().strip().split()
    ranked = []
    for page in pages.values():
        if page["id"] not in visible:
            continue
        scores = [relevance(page, term, aliases) for term in terms]
        if all(scores):
            ranked.append((sum(scores), page))
    ranked.sort(key=lambda item: item[1]["title"])
    ranked.sort(key=lambda item: item[1]["version"], reverse=True)
    ranked.sort(
        key=lambda item: (item[0], item[1]["id"] == "overview", item[1]["status"] == "active"), reverse=True
    )
    results = [page for _, page in ranked if not kind or page["type"] == kind]
    start = 0
    if cursor:
        try:
            start = next(i + 1 for i, page in enumerate(results) if page["id"] == cursor)
        except StopIteration:
            return {"ok": False, "status": 400, "message": "索引已变化，请重新检索"}
    batch = results[start : start + limit] if limit else results[start:]
    items = [
        {
            **link(page),
            "summary": page["summary"],
            "version": page["version"],
            "status": page["status"],
            "tags": page["tags"],
            "domain": page["domain"],
            "references": len(related(page["backlinks"])),
        }
        for page in batch
    ]
    return {
        "ok": True,
        "items": items,
        "counts": dict(Counter(page["type"] for _, page in ranked)),
        "nextCursor": items[-1]["id"] if start + len(items) < len(results) else None,
        "total": len(results),
        "skipped": skipped,
    }


def request(options: dict) -> dict:
    """The web and mini program readers share one bounded query contract."""
    if (
        not isinstance(options, dict)
        or options.keys() - {"q", "kind", "id", "drafts", "cursor", "limit"}
        or not all(isinstance(value, str) for value in options.values())
        or options.get("drafts", "0") not in {"0", "1"}
        or not re.fullmatch(r"[0-9]{1,3}", options.get("limit", "20"))
    ):
        return {"ok": False, "status": 400, "message": "检索参数无效"}
    return query(
        q=options.get("q", ""),
        kind=options.get("kind", ""),
        page_id=options.get("id", ""),
        include_drafts=options.get("drafts") == "1",
        cursor=options.get("cursor", ""),
        limit=int(options.get("limit", "20")),
    )


if __name__ == "__main__":
    import json
    import sys

    try:
        result = request(json.loads(sys.stdin.buffer.read(16_385)))
    except ValueError:
        result = {"ok": False, "status": 400, "message": "检索条件无效"}
    print(json.dumps(result, ensure_ascii=False))
