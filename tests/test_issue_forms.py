"""The correction form offers exactly the tiers and dispositions the engine returns."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

import block_yaml
from eu_ai_act_classifier.models import ClassificationReport, Disposition, RiskTier

FORMS = Path(".github/ISSUE_TEMPLATE")
CORRECTION = FORMS / "citation_correction.yml"
NOT_APPLICABLE = "Not applicable (the report is about a citation or wording)"
ELEMENTS = {"markdown", "input", "textarea", "dropdown", "checkboxes"}


def _body(form: Path) -> list[dict[str, Any]]:
    return block_yaml.load(form.read_text(encoding="utf-8"))["body"]


def _element(element_id: str) -> dict[str, Any]:
    (element,) = [item for item in _body(CORRECTION) if item.get("id") == element_id]
    return element


@pytest.mark.parametrize(
    ("element_id", "enum", "field"),
    [
        ("observed_tier", RiskTier, "risk_tier"),
        ("observed_disposition", Disposition, "disposition"),
        ("expected_tier", RiskTier, "risk_tier"),
        ("expected_disposition", Disposition, "disposition"),
    ],
)
def test_dropdown_offers_every_engine_value_and_not_applicable(
    element_id: str, enum: type[RiskTier] | type[Disposition], field: str
) -> None:
    element = _element(element_id)

    assert element["type"] == "dropdown"
    assert element["attributes"]["options"] == [*[member.value for member in enum], NOT_APPLICABLE]
    assert element["validations"] == {"required": "true"}
    # The description names the report field that holds the value.
    assert f" {field} " in element["attributes"]["description"]
    assert ClassificationReport.model_fields[field].annotation is enum


def test_reporter_must_confirm_that_the_profile_is_synthetic() -> None:
    element = _element("synthetic")

    assert element["type"] == "checkboxes"
    (option,) = element["attributes"]["options"]
    assert option["required"] == "true"
    assert "synthetic" in option["label"]


def test_form_says_that_accepted_reports_become_examples_and_tests() -> None:
    notes = " ".join(
        item["attributes"]["value"] for item in _body(CORRECTION) if item["type"] == "markdown"
    )

    text = " ".join(notes.split())
    assert "Maintainers may turn accepted reports into examples and tests" in text


def test_observed_and_expected_fields_stand_next_to_their_text_fields() -> None:
    order = [item["id"] for item in _body(CORRECTION) if "id" in item]

    assert order == [
        "provision",
        "profile",
        "observed_tier",
        "observed_disposition",
        "actual",
        "expected_tier",
        "expected_disposition",
        "expected",
        "synthetic",
    ]


@pytest.mark.parametrize("form", ["bug_report.yml", "citation_correction.yml"])
def test_form_elements_are_well_formed(form: str) -> None:
    body = _body(FORMS / form)
    ids = [item["id"] for item in body if "id" in item]
    labels = [item["attributes"]["label"] for item in body if item["type"] != "markdown"]

    assert len(ids) == len(set(ids)) and len(labels) == len(set(labels))
    for item in body:
        assert item["type"] in ELEMENTS
        assert re.fullmatch(r"[\w-]+", item.get("id", "x"))
        options = item["attributes"].get("options", [])
        texts = [option if isinstance(option, str) else option["label"] for option in options]
        assert len(texts) == len(set(texts)), item["id"]
