#!/usr/bin/env python3
"""Check the repository's Markdown for broken relative links and stale commands.

Two checks, both offline and standard-library only:

* **Links.** Every relative Markdown link (``[text](path)``, ``[text](path#anchor)``
  or ``[text](#anchor)``) must name a file or directory that exists in the
  checkout, and an anchor into a Markdown file must match one of its headings
  as GitHub renders them. External ``http(s)://`` and ``mailto:`` links are not
  fetched.
* **Commands.** A documented ``tools\\mirror.ps1``, ``tools/mirror.sh``,
  ``tools\\ota.ps1``, ``tools\\journal.ps1`` or ``tools\\validate.ps1`` command
  must name a subcommand that the matching Python CLI actually defines.

Fenced code blocks and inline code are ignored for links, so a URL in an
example is never mistaken for a link. Exit status is 0 when every check
passes and 1 otherwise.

Usage::

    python tools/check_docs.py            # README, docs/, and other top-level Markdown
    python tools/check_docs.py docs/recovery.md
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import urllib.parse
from dataclasses import dataclass
from typing import Dict, Iterable, Iterator, List, Optional, Set, Tuple


REPO = pathlib.Path(__file__).resolve().parents[1]

# Markdown scanned by default: top-level project documents and everything in docs/.
DEFAULT_GLOBS = ("*.md", "docs/**/*.md", "companion/*.md", "tools/**/*.md")
SKIP_PARTS = {"node_modules", "build", ".gradle", ".git"}

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")
# [text](target) or [text](target "title"); images share the syntax.
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"<a\s+[^>]*(?:name|id)=\"([^\"]+)\"", re.IGNORECASE)

# Wrapper script -> the Python CLI whose subcommands it forwards to.
WRAPPERS = {
    "mirror.ps1": "mirrorctl.py",
    "mirror.sh": "mirrorctl.py",
    "ota.ps1": "otactl.py",
    "journal.ps1": "journal.py",
    "validate.ps1": "validate.py",
}
COMMAND = re.compile(
    r"tools[\\/](" + "|".join(re.escape(name) for name in WRAPPERS) + r")((?:[ \t]+[^\s`|;]+)*)"
)
SUBCOMMAND_NAME = re.compile(r"^[a-z][a-z0-9-]*$")
ADD_PARSER = re.compile(r"add_parser\(\s*[\"']([a-z0-9-]+)[\"']")
# Subcommands registered in a loop, e.g. ``for command in ("grant", "revoke"):``.
LOOP_PARSER = re.compile(r"for\s+\w+\s+in\s+\(([^)]*)\)\s*:\s*\n\s*\w+\s*=\s*\w+\.add_parser\(\s*\w+\s*\)")


@dataclass(frozen=True)
class Problem:
    path: pathlib.Path
    line: int
    message: str

    def __str__(self) -> str:
        try:
            shown = self.path.relative_to(REPO)
        except ValueError:
            shown = self.path
        return f"{shown.as_posix()}:{self.line}: {self.message}"


def markdown_files(root: pathlib.Path = REPO) -> List[pathlib.Path]:
    found: Set[pathlib.Path] = set()
    for pattern in DEFAULT_GLOBS:
        for path in root.glob(pattern):
            if path.is_file() and not SKIP_PARTS.intersection(path.relative_to(root).parts):
                found.add(path)
    return sorted(found)


def prose_lines(text: str) -> Iterator[Tuple[int, str]]:
    """Yield (line number, line) outside fenced code blocks, inline code removed."""
    fence: Optional[str] = None
    for number, line in enumerate(text.splitlines(), start=1):
        match = FENCE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
                continue
            if marker == fence:
                fence = None
                continue
        if fence is None:
            yield number, INLINE_CODE.sub("", line)


def slugify(heading: str) -> str:
    """GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", heading)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # keep link text only
    text = text.replace("`", "").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors(path: pathlib.Path, cache: Dict[pathlib.Path, Set[str]]) -> Set[str]:
    if path not in cache:
        seen: Dict[str, int] = {}
        result: Set[str] = set()
        text = path.read_text(encoding="utf-8")
        fence: Optional[str] = None
        for line in text.splitlines():
            match = FENCE.match(line)
            if match:
                if fence is None:
                    fence = match.group(1)
                elif match.group(1) == fence:
                    fence = None
                continue
            if fence is not None:
                continue
            result.update(HTML_ANCHOR.findall(line))
            heading = HEADING.match(line)
            if not heading:
                continue
            slug = slugify(heading.group(2))
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            result.add(slug if count == 0 else f"{slug}-{count}")
        cache[path] = result
    return cache[path]


def check_links(path: pathlib.Path, cache: Dict[pathlib.Path, Set[str]], root: pathlib.Path = REPO) -> List[Problem]:
    problems: List[Problem] = []
    text = path.read_text(encoding="utf-8")
    for number, line in prose_lines(text):
        for target in LINK.findall(line):
            parsed = urllib.parse.urlsplit(target)
            if parsed.scheme or target.startswith("//"):
                continue  # external: http, https, mailto, ...
            file_part = urllib.parse.unquote(parsed.path)
            fragment = urllib.parse.unquote(parsed.fragment)
            if file_part:
                destination = (path.parent / file_part.replace("\\", "/")).resolve()
                if file_part.startswith("/"):
                    destination = (root / file_part.lstrip("/")).resolve()
                if not destination.exists():
                    problems.append(Problem(path, number, f"broken link: {target} (no such file)"))
                    continue
            else:
                destination = path
            if fragment and destination.is_file() and destination.suffix.lower() == ".md":
                if fragment.lower() not in anchors(destination, cache):
                    problems.append(Problem(path, number, f"broken anchor: {target}"))
    return problems


def subcommands(cli: pathlib.Path) -> Set[str]:
    source = cli.read_text(encoding="utf-8")
    names = set(ADD_PARSER.findall(source))
    for group in LOOP_PARSER.findall(source):
        names.update(re.findall(r"[\"']([a-z0-9-]+)[\"']", group))
    return names


def documented_subcommand(arguments: str) -> Optional[str]:
    """The first positional argument, skipping leading ``--option VALUE`` pairs."""
    tokens = arguments.split()
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.startswith("-"):
            index += 1 if "=" in token else 2
            continue
        return token if SUBCOMMAND_NAME.match(token) else None
    return None


def check_commands(path: pathlib.Path, known: Dict[str, Set[str]]) -> List[Problem]:
    problems: List[Problem] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        for wrapper, arguments in COMMAND.findall(line):
            name = documented_subcommand(arguments)
            if name is None:
                continue
            valid = known[WRAPPERS[wrapper]]
            if name not in valid:
                problems.append(
                    Problem(
                        path,
                        number,
                        f"stale command: tools/{wrapper} {name} "
                        f"({WRAPPERS[wrapper]} defines: {', '.join(sorted(valid))})",
                    )
                )
    return problems


def check(paths: Iterable[pathlib.Path], root: pathlib.Path = REPO) -> List[Problem]:
    known = {cli: subcommands(root / "tools" / cli) for cli in set(WRAPPERS.values())}
    cache: Dict[pathlib.Path, Set[str]] = {}
    problems: List[Problem] = []
    for path in paths:
        problems.extend(check_links(path, cache, root))
        problems.extend(check_commands(path, known))
    return problems


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="*", type=pathlib.Path, help="Markdown files (default: the repository's docs)")
    options = parser.parse_args(argv)
    paths = [path.resolve() for path in options.paths] or markdown_files()
    problems = check(paths)
    for problem in problems:
        print(problem)
    print(f"checked {len(paths)} Markdown file(s): {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
