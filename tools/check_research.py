"""Check local Markdown links and the research, strategy and plot indexes."""
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
STRATEGY_BINS = ("baseline", "validated", "forward-test", "mixed", "underperforming")
RUN_DIRECTORY = re.compile(r"^(?:issues?|runs?|days?)(?:$|[-_ ]|\d)", re.I)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
# Inline links/images and reference definitions. Titles follow the destination.
DESTINATION = re.compile(
    r"(?:\]\([ \t]*|^ {0,3}\[[^\]]+\]:[ \t]*)"
    r"(?:<([^>]+)>|((?:\\.|[^()\s\\]|\([^()\s]*\))+))"
)


def local_links(document):
    fence = ""
    for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            continue
        for match in DESTINATION.finditer(INLINE_CODE.sub("", line)):
            destination = match[1] or match[2]
            url = urlsplit(destination)
            if url.scheme or url.netloc or not url.path:
                continue
            path = re.sub(r"\\([()\\])", r"\1", unquote(url.path))
            base = ROOT if path.startswith("/") else document.parent
            yield number, destination, (base / path.lstrip("/")).resolve()


def gallery_errors():
    gallery = ROOT / "research/plots"
    index = gallery / "README.md"
    if not index.is_file():
        return ["missing research/plots/README.md"]
    topics = {target for _, _, target in local_links(index)}
    errors = []
    for topic in sorted(gallery.iterdir()):
        if not topic.is_dir():
            continue
        figures = sorted(path for path in topic.iterdir()
                         if path.suffix.lower() in {".png", ".svg", ".jpg", ".jpeg", ".webp"})
        if not figures:
            continue
        card = topic / "README.md"
        if not card.is_file():
            errors.append(f"{topic.relative_to(ROOT)}: missing plot guide README.md")
            continue
        if card not in topics:
            errors.append(f"research/plots/README.md: missing link to {card.relative_to(ROOT)}")
        linked = {target for _, _, target in local_links(card)}
        for figure in figures:
            if figure not in linked:
                errors.append(f"{card.relative_to(ROOT)}: missing link to {figure.name}")
    return errors


def main():
    # Include new working-tree notes and omit deleted files, ignored inputs and Git metadata.
    output = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"],
        cwd=ROOT,
    )
    index = ROOT / "strategies/README.md"
    indexed = set()
    errors = gallery_errors()
    for name in sorted(set(output.split(b"\0")) - {b""}):
        document = ROOT / os.fsdecode(name)
        if not document.is_file():
            continue
        for number, destination, target in local_links(document):
            if not target.exists():
                errors.append(f"{document.relative_to(ROOT)}:{number}: missing target {destination}")
            if document == index:
                indexed.add(target)

    if not index.is_file():
        errors.append("missing strategies/README.md")
    for folder in STRATEGY_BINS:
        for trader in sorted((index.parent / folder).rglob("*.py")):
            if trader.is_file() and trader.resolve() not in indexed:
                errors.append(f"strategies/README.md: missing link to {trader.relative_to(ROOT)}")
    for entry in sorted((ROOT / "research").iterdir()):
        if entry.is_dir() and RUN_DIRECTORY.match(entry.name):
            errors.append(f"{entry.relative_to(ROOT)}: put this run under its research topic")

    if errors:
        print("\n".join(errors))
        return 1
    print("Research links, plot gallery, strategy index and research folder names passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
