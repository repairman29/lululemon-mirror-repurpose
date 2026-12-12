#!/usr/bin/env python3
"""Check that the glass's scripts use only what the Mirror's Chromium 44 can run.

The dashboard page runs in the WebView of Android 6, Chromium 44, which stops
at the first syntax it does not know and leaves the glass blank. CONTRIBUTING.md
lists what it lacks; the emulator suite finds a use at run time, and this finds
it in a second without an emulator. It reads past comments, strings, template
literals and regular expressions, so only code is judged.

    python tools/dashboard_scripts.py            # the bundled dashboard scripts
    python tools/dashboard_scripts.py FILE...    # any others
"""

from __future__ import annotations

import pathlib
import re
import sys
from typing import Iterable, NamedTuple


REPO = pathlib.Path(__file__).resolve().parents[1]
DASHBOARD = REPO / "android" / "mirror-home" / "src" / "main" / "assets" / "control" / "dashboard"
SCRIPTS = ("mirror.js", "custom.js", "offline.js")

# What each looks like in code, and why Chromium 44 cannot run it.
FORBIDDEN = (
    (re.compile(r"=>"), "an arrow function (Chromium 45)"),
    (re.compile(r"(?<![\w$.])let(?![\w$])(?=\s*[\[{\w$])"), "let (Chromium 49)"),
    (re.compile(r"(?<![\w$.])const(?![\w$])"), "const (Chromium 49 outside strict mode)"),
    (re.compile(r"(?<![\w$.])class(?=\s+[\w$]|\s*\{)"), "a class (Chromium 49)"),
    (re.compile(r"\.\.\."), "spread or rest (Chromium 46)"),
    (re.compile(r"(?<![\w$])Object\s*\.\s*assign(?![\w$])"), "Object.assign (Chromium 45)"),
)

# After one of these a slash begins a regular expression, not a division.
_REGEX_AFTER_PUNCTUATION = set("(,=:[!&|?{};+-*%<>~^")
_REGEX_AFTER_WORDS = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do", "else"}


class Finding(NamedTuple):
    path: str
    line: int
    reason: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.reason}"


def code_only(source: str) -> str:
    """The source with comments, strings, templates and regexes blanked; lines are kept."""
    out: list[str] = []
    index = 0
    length = len(source)
    last_significant = ""
    last_word = ""

    def blank(text: str) -> str:
        return "".join("\n" if char == "\n" else " " for char in text)

    while index < length:
        char = source[index]
        following = source[index + 1] if index + 1 < length else ""
        if char == "/" and following == "/":
            end = source.find("\n", index)
            end = length if end < 0 else end
            out.append(blank(source[index:end]))
            index = end
            continue
        if char == "/" and following == "*":
            end = source.find("*/", index + 2)
            end = length if end < 0 else end + 2
            out.append(blank(source[index:end]))
            index = end
            continue
        if char in "'\"`":
            end = _string_end(source, index, char)
            out.append(char + blank(source[index + 1:end - 1]) + char)
            index = end
            last_significant, last_word = char, ""
            continue
        if char == "/" and (
            last_significant == ""
            or last_significant in _REGEX_AFTER_PUNCTUATION
            or last_word in _REGEX_AFTER_WORDS
        ):
            end = _regex_end(source, index)
            out.append("/" + blank(source[index + 1:end - 1]) + "/")
            index = end
            last_significant, last_word = "/", ""
            continue
        if char.isalnum() or char in "_$":
            end = index
            while end < length and (source[end].isalnum() or source[end] in "_$"):
                end += 1
            word = source[index:end]
            out.append(word)
            index = end
            last_significant, last_word = word[-1], word
            continue
        out.append(char)
        if not char.isspace():
            last_significant, last_word = char, ""
        index += 1
    return "".join(out)


def _string_end(source: str, start: int, quote: str) -> int:
    index = start + 1
    while index < len(source):
        char = source[index]
        if char == "\\":
            index += 2
            continue
        if char == quote:
            return index + 1
        if char == "\n" and quote != "`":
            # An unterminated string: stop at the line, as the browser would complain.
            return index
        index += 1
    return len(source)


def _regex_end(source: str, start: int) -> int:
    index = start + 1
    in_class = False
    while index < len(source):
        char = source[index]
        if char == "\\":
            index += 2
            continue
        if char == "\n":
            return index
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        elif char == "/" and not in_class:
            index += 1
            while index < len(source) and (source[index].isalnum() or source[index] == "_"):
                index += 1
            return index
        index += 1
    return len(source)


def check_source(source: str, path: str = "<source>") -> list[Finding]:
    findings = []
    for number, line in enumerate(code_only(source).split("\n"), start=1):
        for pattern, reason in FORBIDDEN:
            if pattern.search(line):
                findings.append(Finding(path, number, reason))
    return findings


def check_files(paths: Iterable[pathlib.Path]) -> list[Finding]:
    findings: list[Finding] = []
    for path in paths:
        try:
            shown = str(path.relative_to(REPO))
        except ValueError:
            shown = str(path)
        findings.extend(check_source(path.read_text(encoding="utf-8"), shown))
    return findings


def main(arguments: list[str]) -> int:
    paths = [pathlib.Path(name) for name in arguments] or [DASHBOARD / name for name in SCRIPTS]
    findings = check_files(paths)
    for finding in findings:
        print(finding)
    if findings:
        print(f"{len(findings)} use(s) of syntax the Mirror's Chromium 44 cannot run", file=sys.stderr)
        return 1
    print(f"{len(paths)} dashboard script(s) use only what Chromium 44 runs")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
