"""Build the English and Korean manuscripts with XeLaTeX/BibTeX and check diagnostics."""
import argparse
from pathlib import Path
import shutil
import subprocess


def main() -> None:
    """Compile en, ko or all manuscripts; raise on missing compilers, glyphs or citations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=["en", "ko", "all"], default="all")
    args = parser.parse_args()
    binaries = {name: shutil.which(name) for name in ("xelatex", "bibtex")}
    if not all(binaries.values()):
        parser.exit(2, "Install XeLaTeX, BibTeX, kotex and Korean fonts.\n")
    root = Path(__file__).resolve().parents[1]
    for language in (["en", "ko"] if args.language == "all" else [args.language]):
        paper = root / "paper" / language
        latex = [binaries["xelatex"], "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
        for command in (latex, [binaries["bibtex"], "main"], latex, latex):
            result = subprocess.run(command, cwd=paper, capture_output=True, timeout=180)
            if result.returncode:
                raise RuntimeError(result.stdout.decode("utf-8", errors="replace")[-6000:])
        log = (paper / "main.log").read_text(encoding="utf-8", errors="replace")
        if "There were undefined references" in log or "LaTeX Warning: Citation" in log or "Missing character:" in log:
            raise RuntimeError(f"unresolved citation or missing glyph in {language}/main.log")
        shutil.copyfile(paper / "main.pdf", paper / "manuscript.pdf")
        print(paper / "manuscript.pdf")


if __name__ == "__main__":
    main()
