"""Check local documentation links, configuration schemas and intentional Korean-text exceptions."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from policy_rlaif.models.service import ServiceConfig
from policy_rlaif.models.student.qwen import ModelConfig
from policy_rlaif.rrd.construction import ConstructionConfig
from policy_rlaif.schemas import ExperimentConfig

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from source_archive import installed_inventory
KOREAN = re.compile(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]")


def anchors(text: str) -> set[str]:
    """Return explicit HTML IDs and GitHub-style heading anchors, including duplicate suffixes."""
    found = set(re.findall(r'\bid=[\"\']([^\"\']+)', text))
    counts = {}
    for heading in re.findall(r"^#{1,6}\s+(.+)$", text, flags=re.MULTILINE):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        found.add(slug + (f"-{count}" if count else ""))
    return found


def inspect(root: Path = ROOT) -> dict:
    """Return errors and documented exceptions without contacting external links.

    Args: root: Git working tree or an extracted ZIP with a verified setup inventory.
    Raises: subprocess/IO errors if the tree cannot be inspected. Research datasets,
        names, original PDFs and Unicode test strings are never translated by this tool.
    """
    if (root / ".git").exists():
        paths = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root)
        names = paths.decode("utf-8").split("\0")
    else:
        lock = json.loads((root / "outputs/experiment-setup/setup_lock.json").read_text(encoding="utf-8"))
        names = installed_inventory(root, lock)["files"]
    files = [root / name for name in names if name and (root / name).is_file()]
    errors, retained = [], []
    link_count = 0
    for path in files:
        if path.suffix not in {".md", ".html", ".py", ".tex", ".json", ".jsonl", ".txt", ".toml", ".yml", ".yaml", ".bib", ".csv", ".ipynb"} and path.name != ".gitignore":
            continue
        relative = path.relative_to(root).as_posix()
        # Answer releases are research data; only the dedicated Gold validator may inspect them.
        if relative.startswith("data/golden/") and path.name == "labels.jsonl":
            continue
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            if KOREAN.search(line):
                reason = None
                if relative == "paper/en/main.tex" and line.startswith("\\author{"):
                    reason = "Original author names; verified romanizations were not supplied"
                elif relative.startswith("paper/ko/"):
                    reason = "Korean manuscript mirror"
                elif relative == "docs/h100_experiment_guide_ko.html":
                    reason = "Requested Korean H100 operator guide"
                elif relative in {"tests/test_contracts.py", "tests/test_evidence.py"} and ('"\uac00\U0001f600' in line):
                    reason = "Unicode code-point test data"
                elif relative == ".gitignore" and line.startswith("\uc5f0\uad6c \uacc4\ud68d\uc11c/"):
                    reason = "Existing local source-directory name, retained for ignore compatibility"
                elif relative.startswith("data/queries/") and path.suffix in {".jsonl", ".txt"}:
                    reason = "Research query input preserved verbatim"
                if reason:
                    retained.append({"path": relative, "line": number, "reason": reason})
                else:
                    errors.append(f"{relative}:{number}: untranslated Korean explanatory text")
        if path.suffix not in {".md", ".html"}:
            continue
        # Code examples are not navigation links; bracket syntax inside JSON is also ignored.
        prose = re.sub(r"^```.*?^```\s*$", "", text, flags=re.MULTILINE | re.DOTALL)
        targets = (re.findall(r'\b(?:href|src)=[\"\']([^\"\']+)', text)
                   if path.suffix == ".html" else re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", prose))
        for target in targets:
            target = target.strip().strip("<>")
            if urlsplit(target).scheme or target.startswith("//"):
                continue
            destination, _, fragment = unquote(target).partition("#")
            resolved = (path.parent / destination).resolve() if destination else path
            link_count += 1
            if not resolved.exists():
                errors.append(f"{relative}: broken local link: {target}")
            elif fragment and resolved.suffix in {".md", ".html"} and fragment not in anchors(resolved.read_text(encoding="utf-8")):
                errors.append(f"{relative}: missing anchor: {target}")
    profiles = [(p, ExperimentConfig) for p in (root / "configs/experiments").glob("*.json") if p.name != "registry.json"]
    profiles += [(p, ServiceConfig if p.stem.endswith("_service") else ModelConfig) for p in (root / "configs/models").glob("*.json")]
    profiles += [(p, ConstructionConfig) for p in (root / "configs/rrd").glob("*.json")]
    profiles += [(root / "configs/mock.json", ExperimentConfig)]
    for path in (root / "configs/experiments/campaign").glob("*.json"):
        try:
            template = json.loads(path.read_text())
            if template["status"] != "frozen_executable" or template.get("protocol") != "configs/protocol.json":
                raise ValueError("campaign template must be frozen_executable and bound to configs/protocol.json")
            if template["training_seeds"] != [17, 29, 43]:
                raise ValueError("campaign seeds must match protocol.training_seeds")
            config = template["experiment"].copy()
            if not isinstance(config["max_steps"], int):
                raise ValueError("campaign templates must fix max_steps")
            steps = json.loads((root / "configs/protocol.json").read_text())["main_experiment_steps"]
            if steps.get(template["arm"]) != config["max_steps"]:
                raise ValueError("template max_steps differs from protocol.main_experiment_steps")
            ExperimentConfig.model_validate(config)
        except (ValueError, KeyError) as error:
            errors.append(f"{path.relative_to(root)}: {error}")
    for path, schema in profiles:
        try:
            schema.model_validate_json(path.read_text(encoding="utf-8"))
        except ValueError as error:
            errors.append(f"{path.relative_to(root)}: {error}")
    return {"errors": errors, "local_links_checked": link_count, "configurations_checked": len(profiles),
            "retained_korean": retained,
            "binary_source_exceptions": ["references/research_proposal.pdf: original Korean proposal",
                                         "paper/en/manuscript.pdf: preserved author names",
                                         "paper/ko/manuscript.pdf: Korean manuscript mirror"],
            "external_urls_checked": False}


if __name__ == "__main__":
    report = inspect()
    print(json.dumps(report, indent=2, ensure_ascii=True))
    raise SystemExit(bool(report["errors"]))
