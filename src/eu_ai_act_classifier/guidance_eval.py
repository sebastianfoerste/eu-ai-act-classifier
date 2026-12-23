"""Guidance-example evaluation harness.

The corpus is nonbinding evidence. It checks whether Commission-derived examples
still line up with the deterministic classifier and highlights manual-review
differences. The synthetic Annex III benchmark adds one profile per Annex III
point that has no bundled example; its expectations come from the Official
Journal text, not from the classifier, and await review by counsel. Each profile
names its point, and the scored result (tier, disposition, Annex III citation)
depends only on that field and the role, so agreement checks the point-to-citation
mapping, not the exceptions or boundaries the notes discuss.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import classify
from .models import SystemProfile

REPO = Path(__file__).resolve().parents[2]
GUIDANCE_EXAMPLES = REPO / "examples" / "guidance" / "commission_guidance_examples.json"
CHECKER_COMPARISON = REPO / "examples" / "guidance" / "compliance_checker_comparison.json"
ANNEX_III_BENCHMARK = REPO / "examples" / "guidance" / "annex_iii_synthetic_benchmark.json"

# The fields scored, each on its own: the tier can agree while the disposition does not.
FIELDS = ("risk_tier", "disposition", "finding_citation")


def load_guidance_examples(path: Path = GUIDANCE_EXAMPLES) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_checker_comparison(path: Path = CHECKER_COMPARISON) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_annex_iii_benchmark(path: Path = ANNEX_III_BENCHMARK) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def score_fields(expected: dict[str, Any], actual: dict[str, Any]) -> dict[str, bool]:
    """Compare each expected field with the actual value on its own. Only an exact
    match agrees, so a ``requires_review`` disposition never agrees with an expected
    ``determined``, nor ``determined`` with an expected ``requires_review``."""

    return {field: actual.get(field) == expected[field] for field in FIELDS if field in expected}


def _annex_iii_citation(citations: list[str]) -> str | None:
    """The Annex III finding citation of a report, or None if it has none."""

    annex = [citation for citation in citations if citation.startswith("Annex III")]
    return "; ".join(annex) if annex else None


def evaluate_annex_iii_benchmark(
    entries: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Score each benchmark entry, by default the bundled ones. An entry agrees only
    when every field it scores agrees."""

    if entries is None:
        entries = load_annex_iii_benchmark()["entries"]
    rows: list[dict[str, Any]] = []
    for entry in entries:
        report = classify(SystemProfile.model_validate(entry["profile"]))
        actual = {
            "risk_tier": report.risk_tier.value,
            "disposition": report.disposition.value,
            "finding_citation": _annex_iii_citation([f.citation for f in report.findings]),
        }
        fields = score_fields(entry["expected"], actual)
        rows.append(
            {
                "id": entry["id"],
                "annex_iii_point": entry["annex_iii_point"],
                "source_status": entry["source_status"],
                "expected": entry["expected"],
                "actual": actual,
                "fields": fields,
                "matches": all(fields.values()),
            }
        )
    return rows


def _guidance_rows(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The scored Commission-derived examples in the benchmark's row shape."""

    rows = []
    for result in results:
        expected = {
            "risk_tier": result["expected_risk_tier"],
            "disposition": result["expected_disposition"],
        }
        actual = {
            "risk_tier": result["actual_risk_tier"],
            "disposition": result["actual_disposition"],
        }
        fields = score_fields(expected, actual)
        rows.append(
            {
                "id": result["id"],
                "source_status": result["source_status"],
                "fields": fields,
                "matches": all(fields.values()),
            }
        )
    return rows


def summarize_agreement(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Agreement per source and per field, with counts. An entry agrees only when
    every field it scores agrees."""

    summary: dict[str, Any] = {}
    for row in rows:
        source = summary.setdefault(
            row["source_status"], {"entries": 0, "agree": 0, "disagree": [], "fields": {}}
        )
        source["entries"] += 1
        if row["matches"]:
            source["agree"] += 1
        else:
            source["disagree"].append(row["id"])
        for field, agrees in row["fields"].items():
            counts = source["fields"].setdefault(field, {"scored": 0, "agree": 0})
            counts["scored"] += 1
            counts["agree"] += int(agrees)
    return summary


def evaluate_guidance_examples() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for example in load_guidance_examples():
        report = classify(SystemProfile.model_validate(example["profile"]))
        expected = example["expected"]
        results.append(
            {
                "id": example["id"],
                "source_status": example["source_status"],
                "authority_status": example["authority_status"],
                "expected_risk_tier": expected["risk_tier"],
                "actual_risk_tier": report.risk_tier.value,
                "expected_disposition": expected["disposition"],
                "actual_disposition": report.disposition.value,
                "matches": (
                    expected["risk_tier"] == report.risk_tier.value
                    and expected["disposition"] == report.disposition.value
                ),
            }
        )
    return results


def build_comparison_report() -> dict[str, Any]:
    guidance_results = evaluate_guidance_examples()
    benchmark = load_annex_iii_benchmark()
    benchmark_rows = evaluate_annex_iii_benchmark(benchmark["entries"])
    return {
        "guidance_results": guidance_results,
        "compliance_checker_comparison": load_checker_comparison(),
        "annex_iii_benchmark": {
            "expected_basis": benchmark["expected_basis"],
            "review_status": benchmark["review_status"],
            "limits": benchmark["limits"],
            "results": benchmark_rows,
        },
        "agreement": summarize_agreement(_guidance_rows(guidance_results) + benchmark_rows),
        "notice": (
            "Commission-derived examples, beta checker comparisons and the synthetic "
            "Annex III benchmark are nonbinding evidence for review. The benchmark's "
            "expectations have review status "
            f"'{benchmark['review_status']}', and its agreement counts check only the "
            "point-to-citation mapping. None of them override Regulation (EU) 2024/1689."
        ),
    }


def main() -> int:
    print(json.dumps(build_comparison_report(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
