from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

from eu_ai_act_classifier import AnnexIII, SystemProfile, classify
from eu_ai_act_classifier.guidance_eval import (
    _guidance_rows,
    build_comparison_report,
    evaluate_annex_iii_benchmark,
    evaluate_guidance_examples,
    load_annex_iii_benchmark,
    load_guidance_examples,
    score_fields,
    summarize_agreement,
)

# The owner confirmed and verified the benchmark expectations on 25 December 2026.
BENCHMARK_REVIEW_STATUS = "confirmed by the owner on 25 December 2026"

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compare_sources = _load("compare_sources", ROOT / "scripts" / "compare_sources.py")

PINPOINT = re.compile(r"Annex III, point (\d+)(?:\(([a-z])\))?")
# The value of an Annex III point, as opposed to the unsettled-point sentinel.
POINT_VALUE = re.compile(r"III\.\d+(?:\.[a-z])?")


def _pinpoint(pinpoint: str) -> tuple[int, str | None]:
    """The area number and point letter (None for point 2) of an entry's pinpoint."""

    match = PINPOINT.fullmatch(pinpoint)
    assert match, pinpoint
    return int(match[1]), match[2]


def test_guidance_examples_match_expected_results() -> None:
    results = evaluate_guidance_examples()

    assert results
    assert all(result["matches"] for result in results)


def test_compliance_checker_comparison_is_nonbinding_review_evidence() -> None:
    report = build_comparison_report()

    assert report["compliance_checker_comparison"]
    assert "nonbinding" in report["notice"]
    # The notice covers the synthetic benchmark and quotes its review status.
    assert "synthetic Annex III benchmark" in report["notice"]
    assert f"'{BENCHMARK_REVIEW_STATUS}'" in report["notice"]
    assert all(
        item["checker_status"] == "nonbinding_beta" and item["manual_review_note"]
        for item in report["compliance_checker_comparison"]
    )


def test_machinery_example_is_a_section_b_product() -> None:
    # Regulation (EU) 2026/1744 moved machinery (Regulation (EU) 2023/1230) to Annex I,
    # Section B, so only the Art. 2(2) provisions apply to the safe-stop system; the
    # Chapter I duty in Art. 4 AIA is kept, flagged for review.
    (example,) = [
        example
        for example in load_guidance_examples()
        if example["id"] == "draft-guidance-machinery-safety-stop"
    ]
    report = classify(SystemProfile.model_validate(example["profile"]))

    assert report.risk_tier.value == example["expected"]["risk_tier"]
    assert [ob.article for ob in report.obligations] == ["Art. 4 AIA", "Art. 2(2) AIA"]
    assert "Literal reading, confirm with counsel" in report.obligations[0].requirement


def test_annex_iii_benchmark_loads_with_basis_and_review_status() -> None:
    benchmark = load_annex_iii_benchmark()

    assert benchmark["source_status"] == "synthetic"
    assert "not from the classifier" in benchmark["expected_basis"]
    assert benchmark["review_status"] == BENCHMARK_REVIEW_STATUS
    assert benchmark["entries"]
    for entry in benchmark["entries"]:
        assert entry["source_status"] == "synthetic"
        assert entry["legal_text"]
        assert entry["source"]
        assert set(entry["expected"]) == {"risk_tier", "disposition", "finding_citation"}
        SystemProfile.model_validate(entry["profile"])


def test_each_annex_iii_benchmark_quote_is_a_whole_point_of_its_snapshot() -> None:
    # Each quote between its own marker and the next one, inside its own area, so a
    # quote cut short at either end fails: one that drops the exception of point
    # 1(a), 7(d) or 8(b), say.
    texts: dict[str, str] = {}
    for entry in load_annex_iii_benchmark()["entries"]:
        source = entry["source"]
        if source not in texts:
            texts[source] = compare_sources.body_text((ROOT / source).read_bytes())
        area, letter = _pinpoint(entry["pinpoint"])
        next_area = f"{area + 1}. " if area < 8 else "ANNEX IV "
        start = texts[source].index(f" {area}. {entry['area_text']} ")
        stop = texts[source].index(f" {next_area}", start)
        block = texts[source][start : stop + 1 + len(next_area)]
        if letter is None:
            assert entry["legal_text"] == entry["area_text"], entry["id"]
            assert block == f" {area}. {entry['area_text']} {next_area}", entry["id"]
        else:
            assert block.startswith(f" {area}. {entry['area_text']} (a) "), entry["id"]
            ends = (f"({chr(ord(letter) + 1)}) ", next_area)
            assert any(f" ({letter}) {entry['legal_text']} {end}" in block for end in ends), entry[
                "id"
            ]


def test_each_benchmark_expectation_cites_its_annex_iii_point() -> None:
    # The expected citation follows from the entry's own pinpoint, not from the
    # engine's citation catalog (rule 8): a wrong catalog citation shows up as
    # disagreement in the benchmark run, not as a wrong expectation here.
    for entry in load_annex_iii_benchmark()["entries"]:
        area, letter = _pinpoint(entry["pinpoint"])
        point = f"III.{area}" + (f".{letter}" if letter else "")
        citation = f"Annex III({area})" + (f"({letter})" if letter else "") + " AIA"

        assert entry["annex_iii_point"] == point
        assert entry["profile"]["annex_iii_area"] == point
        assert entry["expected"]["finding_citation"] == citation


def test_the_point_2_entry_applies_the_safety_component_definition_as_amended() -> None:
    # Regulation (EU) 2026/1744 leaves the wording of Annex III alone but redefines
    # "safety component" (Art. 3(14)) and adds Art. 6(1a) and (1b).
    benchmark = load_annex_iii_benchmark()
    amending = compare_sources.body_text(
        (ROOT / "sources" / "oj" / "32026R1744.en.xhtml").read_bytes()
    )
    for article in ("Art. 3(14)", "Art. 6(1a)", "Art. 6(1b)"):
        assert article in benchmark["amendment_check"]
    (entry,) = [entry for entry in benchmark["entries"] if entry["id"] == "annex-iii-2"]
    for words in (
        "its intended purpose is to prevent or mitigate risks to health and safety of "
        "persons or property",
        "AI systems the failure or malfunctioning of which would endanger health and "
        "safety shall qualify as safety components",
    ):
        assert f"'{words}'" in entry["note"]
        assert words in amending


def test_benchmark_covers_exactly_the_annex_iii_points_without_a_bundled_example() -> None:
    used = set()
    for path in sorted((ROOT / "examples").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("annex_iii_area"):
            used.add(data["annex_iii_area"])
    uncovered = {area.value for area in AnnexIII if POINT_VALUE.fullmatch(area.value)} - used
    points = [entry["annex_iii_point"] for entry in load_annex_iii_benchmark()["entries"]]

    assert len(points) == len(set(points))
    assert set(points) == uncovered
    assert len(points) == 20


def test_scoring_separates_tier_from_disposition() -> None:
    expected = {"risk_tier": "high_risk", "disposition": "determined"}

    assert score_fields(expected, {"risk_tier": "high_risk", "disposition": "requires_review"}) == {
        "risk_tier": True,
        "disposition": False,
    }
    assert score_fields(expected, {"risk_tier": "minimal_risk", "disposition": "determined"}) == {
        "risk_tier": False,
        "disposition": True,
    }


def test_requires_review_never_counts_as_agreement_with_determined() -> None:
    # A deployer that does not state deployer_public_authority gets an open question.
    report = classify(SystemProfile(name="x", roles=["deployer"], annex_iii_area=AnnexIII.JUSTICE))
    assert report.disposition.value == "requires_review"
    actual = {"risk_tier": report.risk_tier.value, "disposition": report.disposition.value}

    fields = score_fields({"risk_tier": "high_risk", "disposition": "determined"}, actual)
    assert fields == {"risk_tier": True, "disposition": False}
    reverse = score_fields(
        {"risk_tier": "high_risk", "disposition": "requires_review"},
        {"risk_tier": "high_risk", "disposition": "determined"},
    )
    assert reverse == {"risk_tier": True, "disposition": False}

    summary = summarize_agreement(
        [{"id": "x", "source_status": "synthetic", "fields": fields, "matches": False}]
    )
    assert summary["synthetic"]["agree"] == 0
    assert summary["synthetic"]["disagree"] == ["x"]
    assert summary["synthetic"]["fields"]["risk_tier"] == {"scored": 1, "agree": 1}
    assert summary["synthetic"]["fields"]["disposition"] == {"scored": 1, "agree": 0}


def _fixture_entry(roles: list[str], disposition: str) -> dict:
    return {
        "id": roles[0],
        "annex_iii_point": "III.8.a",
        "source_status": "fixture",
        "expected": {
            "risk_tier": "high_risk",
            "disposition": disposition,
            "finding_citation": "Annex III(8)(a) AIA",
        },
        "profile": {"name": "x", "roles": roles, "annex_iii_area": "III.8.a"},
    }


def test_a_benchmark_entry_agrees_only_when_every_field_agrees() -> None:
    # A deployer that does not state deployer_public_authority gets an open question;
    # a provider does not. Each is scored against the other's disposition.
    rows = evaluate_annex_iii_benchmark(
        [
            _fixture_entry(["deployer"], "determined"),
            _fixture_entry(["provider"], "requires_review"),
        ]
    )

    assert [row["actual"]["disposition"] for row in rows] == ["requires_review", "determined"]
    assert [row["fields"] for row in rows] == [
        {"risk_tier": True, "disposition": False, "finding_citation": True}
    ] * 2
    assert [row["matches"] for row in rows] == [False, False]
    summary = summarize_agreement(rows)["fixture"]
    assert (summary["agree"], summary["disagree"]) == (0, ["deployer", "provider"])
    assert summary["fields"]["disposition"] == {"scored": 2, "agree": 0}


def test_a_guidance_example_agrees_only_when_tier_and_disposition_agree() -> None:
    result = {
        "id": "review",
        "source_status": "nonbinding_guidance",
        "authority_status": "nonbinding",
        "expected_risk_tier": "high_risk",
        "actual_risk_tier": "high_risk",
        "expected_disposition": "determined",
        "actual_disposition": "requires_review",
        "matches": False,
    }
    agreeing = {**result, "id": "agree", "actual_disposition": "determined", "matches": True}

    assert _guidance_rows([result, agreeing]) == [
        {
            "id": "review",
            "source_status": "nonbinding_guidance",
            "fields": {"risk_tier": True, "disposition": False},
            "matches": False,
        },
        {
            "id": "agree",
            "source_status": "nonbinding_guidance",
            "fields": {"risk_tier": True, "disposition": True},
            "matches": True,
        },
    ]


def test_the_benchmark_limits_are_reported_and_hold() -> None:
    benchmark = load_annex_iii_benchmark()
    report = build_comparison_report()

    assert report["annex_iii_benchmark"]["limits"] == benchmark["limits"]
    assert "point-to-citation mapping" in benchmark["limits"]
    # What the limits say: a bare profile with the point alone gives every entry's
    # scored result. Once another field changes the scored result this fails, and
    # the limits (and the CHANGELOG's caveat) need revising.
    bare = [
        {
            **entry,
            "profile": {
                "name": "x",
                "roles": entry["profile"]["roles"],
                "annex_iii_area": entry["annex_iii_point"],
            },
        }
        for entry in benchmark["entries"]
    ]
    assert [row["actual"] for row in evaluate_annex_iii_benchmark(bare)] == [
        row["actual"] for row in report["annex_iii_benchmark"]["results"]
    ]


def test_annex_iii_benchmark_agreement_is_reported_per_source_and_field() -> None:
    # The compare step found no disagreement: every entry is high_risk, determined,
    # with its Annex III citation. No engine defect is recorded.
    rows = evaluate_annex_iii_benchmark()
    report = build_comparison_report()

    assert [row["id"] for row in report["annex_iii_benchmark"]["results"]] == [
        row["id"] for row in rows
    ]
    assert report["annex_iii_benchmark"]["review_status"] == BENCHMARK_REVIEW_STATUS
    assert report["agreement"]["synthetic"] == {
        "entries": 20,
        "agree": 20,
        "disagree": [],
        "fields": {
            "risk_tier": {"scored": 20, "agree": 20},
            "disposition": {"scored": 20, "agree": 20},
            "finding_citation": {"scored": 20, "agree": 20},
        },
    }
    assert report["agreement"]["nonbinding_guidance"] == {
        "entries": 3,
        "agree": 3,
        "disagree": [],
        "fields": {
            "risk_tier": {"scored": 3, "agree": 3},
            "disposition": {"scored": 3, "agree": 3},
        },
    }
    # The report's sections, and the existing results keep their shape.
    assert list(report) == [
        "guidance_results",
        "compliance_checker_comparison",
        "annex_iii_benchmark",
        "agreement",
        "notice",
    ]
    assert list(report["annex_iii_benchmark"]) == [
        "expected_basis",
        "review_status",
        "limits",
        "results",
    ]
    assert report["guidance_results"]
    for row in report["guidance_results"]:
        assert list(row) == [
            "id",
            "source_status",
            "authority_status",
            "expected_risk_tier",
            "actual_risk_tier",
            "expected_disposition",
            "actual_disposition",
            "matches",
        ]
