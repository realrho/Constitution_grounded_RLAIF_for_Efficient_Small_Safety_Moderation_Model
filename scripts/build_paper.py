"""Compile the English article with pdfLaTeX/BibTeX and fail on unresolved references."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess


def main() -> None:
    """Build paper/main.tex into output/pdf; missing compilers and LaTeX errors fail explicitly."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tex-bin", type=Path, help="Optional TeX binary directory")
    args = parser.parse_args()
    environment = os.environ.copy()
    if args.tex_bin:
        environment["PATH"] = str(args.tex_bin) + os.pathsep + environment.get("PATH", "")
    binaries = {name: shutil.which(name, path=environment["PATH"]) for name in ("pdflatex", "bibtex")}
    if not all(binaries.values()):
        parser.exit(2, "Missing pdfLaTeX or BibTeX; install TeX Live/MiKTeX, or use --tex-bin.\n")
    root = Path(__file__).resolve().parents[1]
    paper = root / "paper"
    for command in ([binaries["pdflatex"], "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                    [binaries["bibtex"], "main"],
                    [binaries["pdflatex"], "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                    [binaries["pdflatex"], "-interaction=nonstopmode", "-halt-on-error", "main.tex"]):
        subprocess.run(command, cwd=paper, env=environment, check=True, timeout=180)
    log = (paper / "main.log").read_text(encoding="utf-8", errors="replace")
    if "There were undefined references" in log or "LaTeX Warning: Citation" in log:
        raise RuntimeError("unresolved citations/references; inspect paper/main.log")
    output = root / "output/pdf"
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(paper / "main.pdf", output / "policy_grounded_rlaif_draft.pdf")
    print(output / "policy_grounded_rlaif_draft.pdf")


if __name__ == "__main__":
    main()
