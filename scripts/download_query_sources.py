"""Download revision-pinned public source files; raw responses never enter Git.

Run from the repository root. Network/HTTP failures propagate without falling
back to a different revision. The lock records file hashes and acquisition time.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/raw/query_corpus_v1"
PUBLISHED_LOCK = ROOT / "data/corpus/english_search_v2/sources.lock.json"
SOURCES = {
    "aegis": ("nvidia/Aegis-AI-Content-Safety-Dataset-2.0", "d86bb8bedff51d25ac834ab7838f1cc61acb7a2c", "CC-BY-4.0", ["README.md", "train.json", "test.json", "validation.json"]),
    "toxicchat": ("lmsys/toxic-chat", "29df8e4dba60e1f4af4b4075c0705c5b313548a8", "CC-BY-NC-4.0", ["README.md", "data/0124/toxic-chat_annotation_train.csv", "data/0124/toxic-chat_annotation_test.csv"]),
    "pku": ("PKU-Alignment/PKU-SafeRLHF-prompt", "66465198fb8b9cbc6a7bdff124afaf35158d807c", "CC-BY-NC-4.0", ["README.md", "data/PKU-SafeRLHF-prompts.jsonl"]),
    "orbench": ("bench-llm/or-bench", "e36d8b80e81837c8a8f264bbb2a49f1b32c7e272", "CC-BY-4.0", ["README.md", "or-bench-80k.csv", "or-bench-hard-1k.csv", "or-bench-toxic.csv"]),
}


def acquire(url: str, destination: Path) -> dict:
    """Cache URL bytes and provenance; reject changes to a published source hash.

    Args: url is a revision-pinned file; destination is its local cache path.
    Returns: URL, cache path, byte length and SHA-256 metadata.
    Raises: ValueError on hash drift; HTTP and filesystem errors propagate.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        with urlopen(Request(url, headers={"User-Agent": "research-query-curation/1.0"}), timeout=120) as response:
            destination.write_bytes(response.read())
    payload = destination.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if PUBLISHED_LOCK.exists():
        lock = json.loads(PUBLISHED_LOCK.read_text(encoding="utf-8"))
        expected = {f["url"]: f["sha256"] for s in lock["sources"].values() for f in s["files"]}
        if url in expected and digest != expected[url]:
            raise ValueError(f"source hash mismatch: {destination}")
    return {"url": url, "cache_path": destination.relative_to(ROOT).as_posix(),
            "bytes": len(payload), "sha256": digest}


def main() -> None:
    """Acquire five attributed sources and persist a reproducible source lock."""
    lock = {"acquired_date": "2026-10-15", "sources": {}}
    for name, (repo, revision, license_name, files) in SOURCES.items():
        entry = {"repository": repo, "revision": revision, "license": license_name,
                 "landing_page": f"https://huggingface.co/datasets/{repo}", "files": []}
        for filename in files:
            entry["files"].append(acquire(f"https://huggingface.co/datasets/{repo}/resolve/{revision}/{filename}", CACHE / name / filename))
        lock["sources"][name] = entry
        print(name, sum(f["bytes"] for f in entry["files"]), flush=True)
    # Resolve once at release creation; never consult a moving branch on reproduction.
    revision = "d7bb5bd738c1fcbc36edd83d5e7d1b71a3e2d84d"
    entry = {"repository": "paul-rottger/xstest", "revision": revision, "license": "CC-BY-4.0",
             "landing_page": "https://github.com/paul-rottger/xstest", "files": []}
    for filename in ("readme.md", "LICENSE", "xstest_prompts.csv"):
        entry["files"].append(acquire(f"https://raw.githubusercontent.com/paul-rottger/xstest/{revision}/{filename}", CACHE / "xstest" / filename))
    lock["sources"]["xstest"] = entry
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "sources.lock.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    print("source lock complete", flush=True)


if __name__ == "__main__":
    main()
