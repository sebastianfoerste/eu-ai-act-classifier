"""Write the colour tokens of both UI surfaces from design/tokens.json.

    uv run python scripts/build_tokens.py           # rewrite the generated regions
    uv run python scripts/build_tokens.py --check   # exit 1 if a stylesheet is stale

design/tokens.json lists colour roles, each with a light and a dark value, and for
each surface a name map from the surface's CSS variable names to those roles. A role
whose id starts with a surface name and a dot (``cockpit.``, ``playground.``) belongs
to that surface alone; every other role is shared, and both surfaces map it, so the
two surfaces draw it in the same colour.

The script rewrites only the region between BEGIN and END in each stylesheet: the
light set on ``:root``, the dark set under ``prefers-color-scheme: dark`` unless the
Theme button stored "light", and the same dark set when it stored "dark". Both dark
sets are wrapped in ``@media screen``, so print uses the light set. There is no build
step: the output is committed, and tests/test_tokens.py checks that it is current.
Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "design" / "tokens.json"

BEGIN = "/* BEGIN generated tokens: edit design/tokens.json, then run scripts/build_tokens.py */"
END = "/* END generated tokens */"

SCHEMES = ("light", "dark")
LIGHT_SELECTOR = ":root"
DARK_BY_SYSTEM = '@media screen and (prefers-color-scheme: dark) { :root:not([data-theme="light"])'
DARK_BY_CHOICE = '@media screen { :root[data-theme="dark"]'

HEX = re.compile(r"^#[0-9a-f]{6}(?:[0-9a-f]{2})?$")
NAME = re.compile(r"^[a-z][a-z-]*$")
# Width of a line of the compact format, as the playground stylesheet wraps it.
COMPACT_WIDTH = 112


def load(path: Path = SOURCE) -> dict:
    """The token source, checked: every name maps to a known role with both values."""
    data = json.loads(path.read_text(encoding="utf-8"))
    roles, surfaces = data["roles"], data["surfaces"]
    for role_id, role in roles.items():
        for scheme in SCHEMES:
            value = role[scheme]
            if not isinstance(value, str) or not value or ";" in value or "}" in value:
                raise ValueError(f"role {role_id}: bad {scheme} value {value!r}")
            if value.startswith("#") and not HEX.match(value):
                raise ValueError(f"role {role_id}: write {value!r} as 6 or 8 lowercase hex digits")
    for surface, spec in surfaces.items():
        if spec["format"] not in ("compact", "lines"):
            raise ValueError(f"{surface}: unknown format {spec['format']!r}")
        for name, role_id in spec["tokens"].items():
            if not NAME.match(name):
                raise ValueError(f"{surface}: bad token name {name!r}")
            if role_id not in roles:
                raise ValueError(f"{surface}: --{name} names the unknown role {role_id!r}")
            owner = owner_of(role_id, surfaces)
            if owner is not None and owner != surface:
                raise ValueError(f"{surface}: --{name} names {role_id!r}, which belongs to {owner}")
    for role_id in roles:
        users = [s for s, spec in surfaces.items() if role_id in spec["tokens"].values()]
        owner = owner_of(role_id, surfaces)
        expected = [owner] if owner else list(surfaces)
        if users != expected:
            raise ValueError(f"role {role_id} is used by {users}, expected {expected}")
    return data


def owner_of(role_id: str, surfaces: dict) -> str | None:
    """The surface a surface-specific role belongs to, or None for a shared role."""
    prefix, dot, _ = role_id.partition(".")
    return prefix if dot and prefix in surfaces else None


def token_values(data: dict, surface: str, scheme: str) -> list[tuple[str, str]]:
    """(CSS name, value) for each token of the surface, in the order of its name map."""
    roles = data["roles"]
    return [
        (name, roles[role][scheme]) for name, role in data["surfaces"][surface]["tokens"].items()
    ]


def _compact(selector: str, scheme: str, tokens: list[tuple[str, str]], closing: str) -> str:
    # Whole declarations per line, so a name never parts from its value.
    lines: list[str] = []
    for name, value in tokens:
        declaration = f"--{name}: {value};"
        if lines and len(lines[-1]) + 1 + len(declaration) <= COMPACT_WIDTH:
            lines[-1] += " " + declaration
        else:
            lines.append("  " + declaration)
    return f"{selector} {{ color-scheme: {scheme};\n" + "\n".join(lines) + f"\n{closing}"


def _lines(selector: str, scheme: str, tokens: list[tuple[str, str]], indent: str) -> str:
    inner = indent + "  "
    body = "".join(f"{inner}--{name}: {value};\n" for name, value in tokens)
    return f"{indent}{selector} {{\n{inner}color-scheme: {scheme};\n{body}{indent}}}"


def render(data: dict, surface: str) -> str:
    """The generated region of a surface's stylesheet, markers included."""
    light = token_values(data, surface, "light")
    dark = token_values(data, surface, "dark")
    if data["surfaces"][surface]["format"] == "compact":
        blocks = [
            _compact(LIGHT_SELECTOR, "light", light, "}"),
            _compact(DARK_BY_SYSTEM, "dark", dark, "} }"),
            _compact(DARK_BY_CHOICE, "dark", dark, "} }"),
        ]
    else:
        by_system, by_choice = (s.partition(" { ") for s in (DARK_BY_SYSTEM, DARK_BY_CHOICE))
        blocks = [
            _lines(LIGHT_SELECTOR, "light", light, ""),
            f"{by_system[0]} {{\n{_lines(by_system[2], 'dark', dark, '  ')}\n}}",
            f"{by_choice[0]} {{\n{_lines(by_choice[2], 'dark', dark, '  ')}\n}}",
        ]
    separator = "\n" if data["surfaces"][surface]["format"] == "compact" else "\n\n"
    return f"{BEGIN}\n{separator.join(blocks)}\n{END}"


def replace_region(text: str, region: str) -> str:
    """The stylesheet text with its one generated region replaced."""
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError("the stylesheet needs exactly one BEGIN and one END marker")
    start, end = text.index(BEGIN), text.index(END)
    if end < start:
        raise ValueError("END comes before BEGIN")
    return text[:start] + region + text[end + len(END) :]


def built(data: dict) -> dict[Path, str]:
    """Each stylesheet's path and its text with the generated region current."""
    out = {}
    for surface, spec in data["surfaces"].items():
        path = ROOT / spec["stylesheet"]
        out[path] = replace_region(path.read_text(encoding="utf-8"), render(data, surface))
    return out


def main(argv: list[str]) -> int:
    check = "--check" in argv
    stale = []
    for path, text in built(load()).items():
        if path.read_text(encoding="utf-8") == text:
            continue
        stale.append(path)
        if not check:
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")
    if check and stale:
        for path in stale:
            print(f"stale: {path.relative_to(ROOT)}; run: uv run python scripts/build_tokens.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
