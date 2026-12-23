"""Reads the plain block YAML of action.yml, the issue forms and the workflows.

The repository has no YAML parser among its dependencies. This reader covers what those
files use: block mappings and sequences, plain and quoted scalars, one-line lists, and
literal (`|`) and folded (`>`) text. Every scalar is returned as a string.
"""

from __future__ import annotations

import json
import re
from typing import Any

KEY = re.compile(r"([\w./-]+):(?: +(.*))?$")


def load(text: str) -> Any:
    reader = _Reader(text.splitlines())
    indent, _ = reader.peek()
    document = reader.node(indent)
    assert reader.pos == len(reader.lines), f"unread YAML: {reader.lines[reader.pos]!r}"
    return document


def _scalar(text: str) -> Any:
    quoted = re.match(r"""("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')\s*(?:#.*)?$""", text)
    if quoted:
        token = quoted.group(1)
        return json.loads(token) if token[0] == '"' else token[1:-1].replace("''", "'")
    text = re.split(r"\s+#", text, maxsplit=1)[0].strip()
    if text.startswith("[") and text.endswith("]"):
        return [_scalar(item.strip()) for item in text[1:-1].split(",") if item.strip()]
    return {} if text == "{}" else text


class _Reader:
    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.pos = 0

    def peek(self) -> tuple[int, str]:
        """Indent and content of the next line that is neither blank nor a comment."""
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            content = line.strip()
            if content and not content.startswith("#"):
                return len(line) - len(line.lstrip(" ")), content
            self.pos += 1
        return -1, ""

    def node(self, indent: int) -> Any:
        return self._sequence(indent) if self._at_item(indent) else self._mapping(indent)

    def _at_item(self, indent: int) -> bool:
        at, content = self.peek()
        return at == indent and content.startswith("- ")

    def _mapping(self, indent: int) -> dict[str, Any]:
        mapping: dict[str, Any] = {}
        while self.peek()[0] == indent and not self._at_item(indent):
            key = KEY.match(self.peek()[1])
            assert key, f"not a `key: value` line: {self.lines[self.pos]!r}"
            assert key.group(1) not in mapping, f"duplicate key: {self.lines[self.pos]!r}"
            self.pos += 1
            mapping[key.group(1)] = self._value(key.group(2) or "", indent)
        return mapping

    def _sequence(self, indent: int) -> list[Any]:
        items = []
        while self._at_item(indent):
            content = self.peek()[1][2:].strip()
            if KEY.match(content):
                self.lines[self.pos] = " " * (indent + 2) + content
                items.append(self._mapping(indent + 2))
            else:
                self.pos += 1
                items.append(_scalar(content))
        return items

    def _value(self, text: str, indent: int) -> Any:
        if re.fullmatch(r"[|>][+-]?", text):
            return self._text(text, indent)
        if text and not text.startswith("#"):
            return _scalar(text)
        at, _ = self.peek()
        if at > indent or self._at_item(indent):
            return self.node(at)
        return ""

    def _text(self, style: str, indent: int) -> str:
        block = []
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if line.strip() and len(line) - len(line.lstrip(" ")) <= indent:
                break
            block.append(line)
            self.pos += 1
        while block and not block[-1].strip():
            block.pop()
        margin = min(len(line) - len(line.lstrip(" ")) for line in block if line.strip())
        lines = [line[margin:] for line in block]
        text = "\n".join(lines) if style[0] == "|" else " ".join(lines)
        return text if style.endswith("-") else f"{text}\n"
