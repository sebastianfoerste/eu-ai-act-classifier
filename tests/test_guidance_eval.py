from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from eu_ai_act_classifier import AnnexIII, SystemProfile, classify
from eu_ai_act_classifier.catalog import ANNEX_III
from eu_ai_act_classifier.guidance_eval import (
    build_comparison_report,
    evaluate_annex_iii_benchmark,
    evaluate_guidance_examples,
    load_annex_iii_benchmark,
    load_guidance_examples,
    score_fields,
    summarize_agreement,
)

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compare_sources = _load("compare_sources", ROOT / "scripts" / "compare_sources.py")


def test_guidance_examples_match_expected_results() -> None:
    results = evaluate_guidance_examples()

    assert results
    assert all(result["matches"] for result in results)


def test_compliance_checker_comparison_is_nonbinding_review_evidence() -> None:
    report = build_comparison_report()

    assert report["compliance_checker_comparison"]
    assert "nonbinding" in report["notice"]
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
    assert benchmark["review_status"] == "PENDING counsel"
    assert benchmark["entries"]
    for entry in benchmark["entries"]:
        assert entry["source_status"] == "synthetic"
        assert entry["legal_text"]
        assert entry["source"]
        assert set(entry["expected"]) == {"risk_tier", "disposition", "finding_citation"}
        SystemProfile.model_validate(entry["profile"])


def test_each_annex_iii_benchmark_quote_occurs_verbatim_in_its_snapshot() -> None:
    texts: dict[str, str] = {}
    for entry in load_annex_iii_benchmark()["entries"]:
        if entry["source"] not in texts:
            texts[entry["source"]] = compare_sources.body_text(
                (ROOT / entry["source"]).read_bytes()
            )
        assert entry["legal_text"] in texts[entry["source"]], entry["id"]
        assert entry["area_text"] in texts[entry["source"]], entry["id"]


def test_each_benchmark_expectation_cites_its_annex_iii_point() -> None:
    for entry in load_annex_iii_benchmark()["entries"]:
        area = AnnexIII(entry["annex_iii_point"])
        cited, _label = ANNEX_III[area]

        assert entry["profile"]["annex_iii_area"] == area.value
        assert entry["expected"]["finding_citation"] == cited.render()


def test_benchmark_covers_exactly_the_annex_iii_points_without_a_bundled_example() -> None:
    used = set()
    for path in sorted((ROOT / "examples").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("annex_iii_area"):
            used.add(data["annex_iii_area"])
    uncovered = {area.value for area in AnnexIII if area is not AnnexIII.UNSURE} - used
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


def test_annex_iii_benchmark_agreement_is_reported_per_source_and_field() -> None:
    # The compare step found no disagreement: every entry is high_risk, determined,
    # with its Annex III citation. No engine defect is recorded.
    rows = evaluate_annex_iii_benchmark()
    report = build_comparison_report()

    assert [row["id"] for row in report["annex_iii_benchmark"]["results"]] == [
        row["id"] for row in rows
    ]
    assert report["annex_iii_benchmark"]["review_status"] == "PENDING counsel"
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
    # The existing results keep their shape.
    assert report["guidance_results"] == evaluate_guidance_examples()
