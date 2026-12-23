"""The colour tokens of both UI surfaces come from design/tokens.json.

Rebuild with: uv run python scripts/build_tokens.py

The contrast of the token pairs is checked per surface, by
tests/playground/theme.test.mjs and web/lib/theme.test.ts; this file checks that both
stylesheets carry what the source says, and that the roles they share have one value.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "design" / "tokens.json"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = _load("build_tokens", ROOT / "scripts" / "build_tokens.py")
DATA = json.loads(SOURCE.read_text(encoding="utf-8"))
SURFACES = DATA["surfaces"]
# The three sets, by the selector each stylesheet gives them.
SELECTORS = {
    ":root": "light",
    ':root:not([data-theme="light"])': "dark",
    ':root[data-theme="dark"]': "dark",
}


def _bare(surface: str) -> str:
    text = (ROOT / SURFACES[surface]["stylesheet"]).read_text(encoding="utf-8")
    return re.sub(r"/\*[\s\S]*?\*/", "", text)


def _sets(surface: str) -> list[tuple[str, str, dict[str, str]]]:
    """(selector, scheme, tokens) for each token block, read from the stylesheet itself."""
    found = []
    for selector, scheme, body in re.findall(
        r"(:root[^{]*)\{\s*color-scheme: (light|dark);([^}]*)\}", _bare(surface)
    ):
        tokens = re.findall(r"--([\w-]+):\s*([^;]+);", body)
        assert len(tokens) == len(dict(tokens)), f"{surface}: a token is declared twice"
        found.append((selector.strip(), scheme, dict(tokens)))
    return found


def test_the_source_is_valid() -> None:
    data = build.load()
    assert set(data["surfaces"]) == {"playground", "cockpit"}
    for role_id, role in data["roles"].items():
        assert role["use"].strip(), role_id
    # Both surfaces share the roles the design direction names: surfaces, text, lines,
    # focus, accent and the four tier tones with their tints.
    shared = {r for r in data["roles"] if build.owner_of(r, data["surfaces"]) is None}
    assert {
        "bg", "paper", "ink", "muted", "line", "control-line", "input-line", "focus",
        "accent", "on-accent", "red", "red-tint", "amber", "amber-tint", "blue",
        "blue-tint", "green", "green-tint",
    } <= shared  # fmt: skip


@pytest.mark.parametrize("surface", sorted(SURFACES))
def test_generated_region_is_current(surface: str) -> None:
    path = ROOT / SURFACES[surface]["stylesheet"]
    text = path.read_text(encoding="utf-8")
    region = build.render(build.load(), surface)
    assert region in text, f"{path.relative_to(ROOT)} is stale; run scripts/build_tokens.py"
    assert build.replace_region(text, region) == text
    assert text.count(build.BEGIN) == 1 and text.count(build.END) == 1


def test_build_is_idempotent_and_writes_nothing_when_current() -> None:
    data = build.load()
    for path, text in build.built(data).items():
        assert build.replace_region(text, build.render(data, _surface_of(path))) == text
    assert build.main(["--check"]) == 0


def _surface_of(path: Path) -> str:
    return next(s for s, spec in SURFACES.items() if ROOT / spec["stylesheet"] == path)


@pytest.mark.parametrize("surface", sorted(SURFACES))
def test_every_token_comes_from_the_source(surface: str) -> None:
    sets = _sets(surface)
    assert [(selector, scheme) for selector, scheme, _ in sets] == list(SELECTORS.items())
    names = SURFACES[surface]["tokens"]
    for selector, scheme, tokens in sets:
        assert list(tokens) == list(names), f"{surface} {selector}"
        for name, value in tokens.items():
            assert value.strip() == DATA["roles"][names[name]][scheme], f"{surface} --{name}"
    # No custom property is declared outside the three blocks.
    declared = re.findall(r"(?<![\w(-])--[\w-]+\s*:", _bare(surface))
    assert len(declared) == 3 * len(names)


def test_shared_roles_have_one_value_on_both_surfaces() -> None:
    by_role: dict[str, dict[str, dict[str, str]]] = {}
    for surface, spec in SURFACES.items():
        sets = _sets(surface)
        for _selector, scheme, tokens in sets:
            for name, value in tokens.items():
                role = spec["tokens"][name]
                seen = by_role.setdefault(role, {}).setdefault(scheme, {})
                seen[surface] = value.strip()
    shared = [r for r in DATA["roles"] if build.owner_of(r, SURFACES) is None]
    assert len(shared) >= 18
    for role in shared:
        for scheme in ("light", "dark"):
            values = by_role[role][scheme]
            assert set(values) == set(SURFACES), f"{role} is not on both surfaces"
            assert len(set(values.values())) == 1, f"{role} ({scheme}) differs: {values}"
    # A surface-specific role appears on its own surface only.
    for role, schemes in by_role.items():
        owner = build.owner_of(role, SURFACES)
        if owner is not None:
            assert set(schemes["light"]) == {owner}, role


def test_the_source_rejects_a_role_on_the_wrong_surface(tmp_path: Path) -> None:
    def broken(change) -> Path:
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
        change(data)
        path = tmp_path / "tokens.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    cases = {
        "belongs to playground": lambda d: d["surfaces"]["cockpit"]["tokens"].update(
            {"tick": "playground.brand-tick"}
        ),
        "unknown role": lambda d: d["surfaces"]["cockpit"]["tokens"].update({"x": "nope"}),
        "is used by": lambda d: d["surfaces"]["cockpit"]["tokens"].pop("background"),
        "lowercase hex": lambda d: d["roles"]["bg"].update({"light": "#FFF"}),
    }
    for message, change in cases.items():
        with pytest.raises(ValueError, match=message):
            build.load(broken(change))


def test_replace_region_needs_one_pair_of_markers() -> None:
    region = f"{build.BEGIN}\nx\n{build.END}"
    assert (
        build.replace_region(f"a\n{build.BEGIN}\nold\n{build.END}\nb", region) == f"a\n{region}\nb"
    )
    for text in (
        "no markers",
        f"{build.BEGIN}{build.BEGIN}{build.END}",
        f"{build.END}{build.BEGIN}",
    ):
        with pytest.raises(ValueError):
            build.replace_region(text, region)
