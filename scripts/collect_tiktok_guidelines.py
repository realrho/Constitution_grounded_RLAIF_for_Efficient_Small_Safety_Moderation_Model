"""Capture TikTok's public English guidelines and their directly linked resources.

Install beautifulsoup4==4.14.3 and markdownify==1.2.2 before running. The public
HTML contains the same content tree used by the site's expandable panels. This
collector preserves that tree, including closed panels, without executing JavaScript.
It does not convert platform rules into experimental moderation labels.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterator
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urldefrag, urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from bs4 import BeautifulSoup
from markdownify import markdownify


ENTRY_URL = "https://www.tiktok.com/community-guidelines/en/"
BASE_URL = "https://www.tiktok.com/safety/en/policies-and-engagement/"


def digest(value: bytes) -> str:
    """Return the SHA-256 digest of the supplied exact bytes."""
    return hashlib.sha256(value).hexdigest()


def write_json(path: Path, value: Any) -> None:
    """Write a JSON artifact as readable UTF-8; propagate filesystem errors."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class RedirectRecorder(HTTPRedirectHandler):
    """Record ordinary HTTP redirects while retaining urllib's safety behavior."""

    def __init__(self) -> None:
        """Initialize an independent chain for one request."""
        self.chain: list[dict[str, Any]] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Record the source, status, and destination, then follow the redirect."""
        self.chain.append({"from_url": req.full_url, "status": code, "to_url": newurl})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, cache_dir: Path) -> dict[str, Any]:
    """Read one public URL, preserving redirect and failure evidence.

    Args:
        url: Observed public source URL, never an invented detail endpoint.
        cache_dir: Local directory for raw response bytes and request records.
    Returns:
        A metadata record; network failures have an error instead of a body path.
    Raises:
        OSError: A local snapshot cannot be saved.
    """
    url = urldefrag(url)[0]
    key = digest(url.encode())[:20]
    metadata_path = cache_dir / f"{key}.json"
    if metadata_path.exists():
        return json.loads(metadata_path.read_text(encoding="utf-8"))
    redirect = RedirectRecorder()
    record: dict[str, Any] = {
        "requested_url": url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "redirects": redirect.chain,
    }
    try:
        request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9"})
        with build_opener(redirect).open(request, timeout=35) as response:
            body = response.read(16 * 1024 * 1024 + 1)
            if len(body) > 16 * 1024 * 1024:
                raise ValueError("Response exceeds the 16 MiB capture limit")
            path = cache_dir / f"{key}.html"
            path.write_bytes(body)
            record.update({"http_status": response.status, "final_url": response.url,
                           "content_type": response.headers.get("Content-Type", ""),
                           "bytes": len(body), "sha256": digest(body), "raw_path": path.as_posix()})
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as error:
        record.update({"error": str(error), "http_status": getattr(error, "code", None)})
    write_json(metadata_path, record)
    return record


def public_payload(raw_html: str) -> dict[str, Any] | None:
    """Decode the JSON content included in a public TikTok HTML response.

    Returns None for other page formats. No private endpoint or browser session
    state is accessed, and JavaScript is never evaluated.
    """
    soup = BeautifulSoup(raw_html, "html.parser")
    node = soup.find("script", attrs={"data-ttark": "__remixContext"})
    if not node:
        return None
    return json.loads(unquote(node.get_text()))


def normalize_links(fragment: str, page_url: str) -> tuple[str, list[dict[str, str]]]:
    """Resolve language placeholders and relative links, retaining source hrefs."""
    soup = BeautifulSoup(fragment, "html.parser")
    # The CMS emits nested lists as siblings of <li>. Attach them to the
    # preceding item so Markdown preserves the visual parent/child relationship.
    for nested in list(soup.select("ul > ul, ul > ol, ol > ul, ol > ol")):
        previous = nested.find_previous_sibling("li")
        if previous is not None:
            previous.append(nested.extract())
    links = []
    for anchor in soup.find_all("a", href=True):
        original = anchor["href"]
        resolved = urljoin(page_url, original.replace("{lang}", "en"))
        links.append({"text": anchor.get_text(" ", strip=True), "source_href": original, "url": resolved})
        anchor["href"] = resolved
    return str(soup), links


def as_markdown(fragment: str, page_url: str) -> tuple[str, list[dict[str, str]]]:
    """Convert a content fragment without summarizing, translating, or relabeling it."""
    markup, links = normalize_links(fragment, page_url)
    text = markdownify(markup, heading_style="ATX", bullets="-", strip=["img"])
    return re.sub(r"\n{3,}", "\n\n", text).strip(), links


def walk_contents(nodes: list[dict[str, Any]], path: tuple[str, ...] = ()) -> Iterator[tuple[dict[str, Any], tuple[str, ...]]]:
    """Yield every content/toggle/subsection node in display order, including nested panels."""
    for node in nodes:
        title = BeautifulSoup(node.get("title") or "", "html.parser").get_text(" ", strip=True)
        current = path + ((title,) if title else ())
        yield node, current
        yield from walk_contents(node.get("contents") or [], current)


def extract_core(posts: list[dict[str, Any]], output: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str]]:
    """Write complete Markdown pages and lossless structured content records.

    Returns block records, link occurrences, and each page's normalized text for
    later coverage checks. Raises ValueError for missing source node identifiers.
    """
    blocks, links, texts = [], [], {}
    combined = ["# TikTok Community Guidelines — English source snapshot", "",
                "Source text, not an approved experimental Constitution. All expandable panels are included.", "",
                "- Collection date: 2026-10-15 (Asia/Seoul)", "- Source version: 2026H2update", "",
                "## Contents", ""]
    for post in posts:
        combined.append(f"- [{post['title']}](#{post['realSlug']})")
    for post in posts:
        slug = post["realSlug"]
        page_url = BASE_URL + slug
        date_text, date_links = as_markdown(post["lastUpdate"], page_url)
        parts = [f"# {post['title']}", "", f"Source: {page_url}", "",
                 f"Version: {post['version']} ({post['versionName']})", "", date_text, ""]
        subsection_anchors = {node["title"]: node["subPostId"] for node in post["contents"]
                              if node.get("subPostId") is not None}
        for link in date_links:
            links.append({"page_slug": slug, "source_node_id": "lastUpdate", **link})
        for node, hierarchy in walk_contents(post["contents"]):
            source_id = node.get("sys", {}).get("id")
            if not source_id:
                raise ValueError(f"Missing content ID on {slug}")
            title = BeautifulSoup(node.get("title") or "", "html.parser").get_text(" ", strip=True)
            if title:
                if node.get("subPostId") is not None:
                    parts.append(f'<a id="subpost-{node["subPostId"]}"></a>')
                parts.extend(["#" * min(6, 1 + len(hierarchy)) + " " + title, ""])
            content = node.get("content") or ""
            body, node_links = as_markdown(content, page_url)
            node_url = page_url
            # Subsection anchors are verified against the rendered table of contents.
            if hierarchy and hierarchy[0] in subsection_anchors:
                node_url += f"#subpost-{subsection_anchors[hierarchy[0]]}"
            if body:
                parts.extend([body, ""])
            record = {"record_id": slug + "/" + source_id,
                      "node_type": source_id.split("/", 1)[0],
                      "page_slug": slug, "page_title": post["title"], "source_url": node_url,
                      "version": post["version"], "source_node_id": source_id,
                      "hierarchy": list(hierarchy), "title": title,
                      "is_expandable_panel": source_id.startswith("cg_toggle/"),
                      "source_html_sha256": digest(content.encode("utf-8")),
                      "source_html": content, "markdown": body,
                      "plain_text": BeautifulSoup(content, "html.parser").get_text(" ", strip=True),
                      "links": node_links}
            blocks.append(record)
            links.extend({"page_slug": slug, "source_node_id": source_id, **link} for link in node_links)
        page = "\n".join(parts).strip() + "\n"
        path = output / "pages" / f"{post['order']:02d}_{slug}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page, encoding="utf-8")
        texts[slug] = page
        combined.extend(["", "---", "", f'<a id="{slug}"></a>', "", page])
    (output / "guidelines_en.md").write_text("\n".join(combined), encoding="utf-8")
    with (output / "sections.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
        for block in blocks:
            stream.write(json.dumps(block, ensure_ascii=False) + "\n")
    return blocks, links, texts


def rich_fields(value: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], str]]:
    """Yield authored HTML and headings from a selected public article subtree.

    Asset, locale, and system metadata are excluded. The original subtree is
    retained separately, so optional UI fields remain auditable.
    """
    if isinstance(value, list):
        for index, item in enumerate(value):
            yield from rich_fields(item, path + (str(index),))
    elif isinstance(value, dict):
        for key, item in value.items():
            if key in {"sys", "poster", "postBanner", "iconDark", "iconLight", "image", "urls", "newContents", "articleHeader"}:
                continue
            if isinstance(item, str) and (re.search(r"<(?:p|h[1-6]|ul|ol|li|table)\b", item) or key == "title"):
                yield path + (key,), item
            elif isinstance(item, (dict, list)):
                yield from rich_fields(item, path + (key,))


def generic_text(raw_html: str, final_url: str) -> tuple[str, str, str, Any]:
    """Extract rendered HTML article text; return an explicit status for empty shells.

    Dynamic pages are left marked as requiring browser inspection instead of
    pretending navigation text or embedded application code is a policy article.
    """
    soup = BeautifulSoup(raw_html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Linked resource"
    payload = public_payload(raw_html)
    selected = None
    if payload:
        root = payload.get("state", {}).get("loaderData", {}).get("root", {})
        selected = root.get("scPostValue") or root.get("tcPostValue") or root.get("l2Data")
        if isinstance(selected, dict) and selected.get("useOldOrNew") == "new":
            selected = {**selected, "contents": selected.get("newContents") or []}
    if selected:
        title = selected.get("title") or title
        fragments = []
        for field_path, fragment in rich_fields(selected):
            body, _ = as_markdown(fragment, final_url)
            if body:
                fragments.append(("## " if field_path[-1] == "title" and "<" not in fragment else "") + body)
        body = "\n\n".join(fragments)
        if len(body) >= 250:
            return title, body, "public_article_payload", selected
    # Creator Academy streams its article as public JSON after the HTML shell.
    for script in soup.find_all("script", attrs={"remix-suspense-replace": True}):
        try:
            streamed = json.loads(script.get_text())
        except json.JSONDecodeError:
            continue
        if streamed.get("args", [None, None])[1] == "articlePageQuery":
            data = streamed["args"][2]
            candidates = []
            stack = [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if any(isinstance(node.get(k), str) and "<p" in node[k] for k in ("content", "body", "articleContent")):
                        candidates.append(node)
                    else:
                        stack.extend(node.values())
                elif isinstance(node, list):
                    stack.extend(node)
            if len(candidates) == 1:
                selected = candidates[0]
                title = selected.get("title") or title
                fragments = [as_markdown(text, final_url)[0] for _, text in rich_fields(selected)]
                body = "\n\n".join(fragments)
                if len(body) >= 250:
                    return title, body, "public_streamed_article", selected
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "svg", "form"]):
        tag.decompose()
    candidate = soup.find("article") or soup.find("main") or soup.body or soup
    text, _ = as_markdown(str(candidate), final_url)
    if len(candidate.get_text(" ", strip=True)) < 250:
        return title, "", "browser_required", None
    return title, text, "html_text_needs_review", None


def write_report(output: Path, pages: list[dict[str, Any]], blocks: list[dict[str, Any]], links: list[dict[str, Any]]) -> None:
    """Write an auditable coverage report without overstating linked-page completeness."""
    statuses = Counter(link["extraction_status"] for link in links)
    report = ["# Collection and verification report", "",
              "Core-page checks and linked-source extraction have separate completion criteria below.", "",
              "## Core guidelines", "",
              "| Official page | Subtopics | Expandable panels | Content blocks | Independent-page comparison |", "|---|---:|---:|---:|---|"]
    for index, page in enumerate(pages, 1):
        subset = [block for block in blocks if block["page_slug"] == page["slug"]]
        report.append(f"| [{page['title']}](pages/{index:02d}_{page['slug']}.md) | "
                      f"{sum(b['node_type'] == 'cg_subpost' for b in subset)} | "
                      f"{sum(b['is_expandable_panel'] for b in subset)} | "
                      f"{sum(bool(b['source_html']) for b in subset)} | "
                      f"{'match' if page['independent_page_content_matches'] else 'review required'} |")
    report.extend(["", f"The {len(blocks)} structural records include headings and containers; "
                   f"they are not a count of normative clauses. {sum(bool(b['source_html']) for b in blocks)} "
                   "blocks contain source HTML. Source wording is not summarized.", "",
                   "## Linked sources", "", "| Status | URLs | Meaning |", "|---|---:|---|"])
    definitions = {
        "included_in_core": "Resolves to an already captured core guideline",
        "public_article_payload": "Text extracted from an article content tree in public HTML",
        "public_streamed_article": "Text extracted from article JSON delivered with public HTML",
        "html_text_needs_review": "HTML text obtained; verify that it is the intended article/main body",
        "browser_required": "Dynamic page or short hub/form; full text unavailable",
        "fetch_failed": "HTTP request failed", "non_html": "Non-HTML resource",
    }
    for status, count in sorted(statuses.items()):
        report.append(f"| `{status}` | {count} | {definitions[status]} |")
    report.extend(["", "URLs differing only by fragment are consolidated. Sources without full text "
                   "remain listed as incomplete; HTTP 200 alone does not establish successful collection.", "",
                   "### Historical redirect observations (2026-10-15)", "",
                   "- `inhope.org/EN/articles/what-is-self-generated-csam` redirected to a general homepage; the original article was not captured.",
                   "- Advertising-policy `aid=9550` and `aid=9552` redirected to the same hub, without establishing full capture of each policy.",
                   "- The children's privacy-policy URL contained the original typo `lang=en].`; both original and redirected URLs were preserved.",
                   "- Some Help Center links redirected to `faq_detail?id=...`; blank/error responses sometimes preceded localized pages.",
                   "- Older numeric anchors differ from `#subpost-N`; the ledger uses the anchors observed for the captured source.", "",
                   "### Complete linked-source inventory", "", "| # | Link text / original URL | Final URL | Extraction status | File |", "|---:|---|---|---|---|"])
    for index, link in enumerate(links, 1):
        label = next((item["text"] for item in link["occurrences"] if item["text"]), "Link")
        label = label.replace("|", "\\|").replace("\n", " ")
        destination = link.get("final_url", link["requested_url"])
        artifact = f"[Source text]({link['text_path']})" if link.get("text_path") else "—"
        report.append(f"| {index} | [{label}]({link['requested_url']}) | [Destination]({destination}) | "
                      f"`{link['extraction_status']}` | {artifact} |")
    (output / "collection_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")


def validate_core(posts: list[dict[str, Any]], blocks: list[dict[str, Any]], output: Path) -> dict[str, Any]:
    """Check every source content node against the exported records and Markdown.

    Raises AssertionError on any missing node, changed source HTML, empty text
    conversion, duplicate record, or omitted Markdown block.
    """
    lookup = {block["record_id"]: block for block in blocks}
    assert len(lookup) == len(blocks), "Duplicate composite record ID"
    combined = (output / "guidelines_en.md").read_text(encoding="utf-8")
    expected_count = 0
    for post in posts:
        for node, _ in walk_contents(post["contents"]):
            expected_count += 1
            record = lookup[post["realSlug"] + "/" + node["sys"]["id"]]
            assert record["source_html"] == (node.get("content") or "")
            assert digest(record["source_html"].encode()) == record["source_html_sha256"]
            if record["plain_text"]:
                assert record["markdown"], record["record_id"]
                assert record["markdown"] in combined, record["record_id"]
    assert expected_count == len(blocks)
    return {"passed": True, "source_nodes_checked": expected_count,
            "source_html_unchanged": True, "all_nonempty_blocks_in_combined_markdown": True,
            "unique_composite_record_ids": True, "node_types": dict(Counter(b["node_type"] for b in blocks))}


def collect(output: Path, cache: Path) -> None:
    """Fetch the current guideline tree, verify page endpoints, and audit every direct link."""
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    entry = fetch(ENTRY_URL, cache)
    if "raw_path" not in entry:
        raise RuntimeError(f"Cannot capture entry page: {entry}")
    payload = public_payload(Path(entry["raw_path"]).read_text(encoding="utf-8"))
    posts = payload["state"]["loaderData"]["root"]["CGPosts"]
    if len(posts) != 12 or len({post["version"] for post in posts}) != 1:
        raise ValueError("Unexpected page count/version; inspect the source before updating the collector")
    write_json(output / "source_content.json", posts)
    blocks, occurrences, texts = extract_core(posts, output)
    unique_links = sorted({urldefrag(link["url"])[0] for link in occurrences})
    urls = sorted(set(unique_links + [BASE_URL + post["realSlug"] for post in posts]))
    fetched = {}
    # Four read-only requests at a time keep collection bounded and polite.
    with ThreadPoolExecutor(max_workers=4) as executor:
        jobs = {executor.submit(fetch, url, cache): url for url in urls}
        for future in as_completed(jobs):
            url = jobs[future]
            fetched[url] = future.result()
            print(json.dumps({"done": len(fetched), "total": len(urls), "url": url,
                              "status": fetched[url].get("http_status")}), flush=True)
    pages = []
    for post in posts:
        url = BASE_URL + post["realSlug"]
        result = fetched[url]
        row = {"slug": post["realSlug"], "title": post["title"], **result}
        if "raw_path" in result:
            current = public_payload(Path(result["raw_path"]).read_text(encoding="utf-8"))
            selected = next((v.get("cgData", {}).get("postValue") for v in current["state"]["loaderData"].values()
                             if isinstance(v, dict) and v.get("cgData")), None)
            row["independent_page_content_matches"] = selected == post
        else:
            row["independent_page_content_matches"] = False
        row["text_chars"] = len(texts[post["realSlug"]])
        pages.append(row)
    related = []
    for url in unique_links:
        result = fetched[url]
        final = result.get("final_url", url)
        slug = urlparse(final).path.rstrip("/").rsplit("/", 1)[-1]
        row = {**result, "occurrences": [x for x in occurrences if urldefrag(x["url"])[0] == url]}
        if slug in texts and "policies-and-engagement" in final:
            row.update({"extraction_status": "included_in_core", "core_slug": slug})
        elif "raw_path" in result and "html" in result.get("content_type", ""):
            title, body, method, selected = generic_text(Path(result["raw_path"]).read_text(encoding="utf-8", errors="replace"), final)
            row["title"] = title
            row["extraction_status"] = method
            if body:
                filename = digest(url.encode())[:12] + ".md"
                target = output / "linked_resources" / filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(f"# {title}\n\nRequested: {url}\n\nFinal URL: {final}\n\n{body}\n", encoding="utf-8")
                row["text_path"] = target.relative_to(output).as_posix()
                row["text_chars"] = len(body)
                if selected:
                    write_json(target.with_suffix(".source.json"), selected)
        else:
            row["extraction_status"] = "fetch_failed" if "error" in result else "non_html"
        related.append(row)
    write_json(output / "links.json", related)
    write_report(output, pages, blocks, related)
    validation = validate_core(posts, blocks, output)
    manifest = {"schema_version": "1.0", "collection_date_local": "2026-10-15",
                "timezone": "Asia/Seoul", "source_language": "en", "source_version": posts[0]["version"],
                "source_released": "2026-08-25", "source_effective": "2026-09-24",
                "entry": entry, "pages": pages, "page_count": len(posts), "node_count": len(blocks),
                "content_block_count": sum(bool(b["source_html"]) for b in blocks),
                "expandable_panel_count": sum(b["is_expandable_panel"] for b in blocks),
                "subsection_count": sum(b["source_node_id"].startswith("cg_subpost/") for b in blocks),
                "direct_link_count": len(unique_links), "link_occurrence_count": len(occurrences),
                "scope": "All current English guideline pages and panels; direct body-link targets only. No recursive crawl of unrelated sites or historical editions.",
                "research_policy_approved": False, "validation": validation,
                "linked_resource_status_counts": dict(Counter(item["extraction_status"] for item in related)), "files": {}}
    for path in sorted(output.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            manifest["files"][path.relative_to(output).as_posix()] = {"sha256": digest(path.read_bytes()), "bytes": path.stat().st_size}
    write_json(output / "manifest.json", manifest)
    print(json.dumps({"complete": True, "pages": len(posts), "blocks": len(blocks), "links": len(unique_links)}))


def main() -> None:
    """Parse output locations and run collection; surface unexpected schema/network failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/raw/community_guidelines/tiktok/2026-10-15"))
    parser.add_argument("--cache", type=Path, default=Path("tmp/tiktok-crawl/raw"))
    args = parser.parse_args()
    collect(args.output, args.cache)


if __name__ == "__main__":
    main()
