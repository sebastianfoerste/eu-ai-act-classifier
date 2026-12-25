"""The obligation timeline: which obligation graph items apply from which date.

The Python twin of the playground timeline (``docs/playground/timeline.mjs``), for the
text report (``--timeline``), the portfolio report and the readiness file. It only
arranges what the report already carries. No date is computed, parsed or compared with
the current day: the dates are the report's own ISO strings, an item without a date goes
to the open group, and whether an item applies on the assessment date is the engine's
``applies_on_assessment_date``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from pydantic import BaseModel

from .models import ClassificationReport, ObligationGraphItem, ReviewStatus, Role

# ISO strings sort in date order as text, so ordering them needs no date arithmetic.
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class ObligationTimelineItem(BaseModel):
    obligation_id: str
    article: str
    actor: Role
    review_status: ReviewStatus
    # The engine's note on this item's date exists. It can record a contested reading of
    # Art. 113 AIA, an Art. 111 AIA transitional condition or a missing input. The timeline
    # only says that the note exists; the obligation graph shows its text.
    has_date_note: bool
    applies_on_assessment_date: bool | None


class ObligationTimelineGroup(BaseModel):
    # Null: the open group, for items whose date turns on a fact the profile does not give.
    application_date: str | None
    items: list[ObligationTimelineItem]


def _item(item: ObligationGraphItem) -> ObligationTimelineItem:
    return ObligationTimelineItem(
        obligation_id=item.obligation_id,
        article=item.article,
        actor=item.actor,
        review_status=item.review_status,
        has_date_note=bool(item.application_date_note),
        applies_on_assessment_date=item.applies_on_assessment_date,
    )


def obligation_timeline(report: ClassificationReport) -> list[ObligationTimelineGroup]:
    """One group per application date in date order, then the open group if it has items.

    Every obligation graph item appears once, under its own date and in the engine's
    order. A value that is not an ISO date is kept, after the ISO dates, in the order the
    report gives it.
    """

    dated: dict[str, list[ObligationTimelineItem]] = {}
    open_items: list[ObligationTimelineItem] = []
    for item in report.obligation_graph:
        if item.application_date is None:
            open_items.append(_item(item))
        else:
            dated.setdefault(item.application_date, []).append(_item(item))
    iso = sorted(date for date in dated if _ISO_DATE.fullmatch(date))
    other = [date for date in dated if not _ISO_DATE.fullmatch(date)]
    groups = [
        ObligationTimelineGroup(application_date=date, items=dated[date]) for date in [*iso, *other]
    ]
    if open_items:
        groups.append(ObligationTimelineGroup(application_date=None, items=open_items))
    return groups


def group_label(group: ObligationTimelineGroup, text: Mapping[str, str]) -> str:
    """The group's date as the report gives it, or the open group's label."""

    if group.application_date is None:
        return text["obligation_timeline.open"]
    return group.application_date


def item_label(item: ObligationTimelineItem, text: Mapping[str, str]) -> str:
    """``high-risk.provider.40: Art. 40 AIA (provider); see the date note``, with the
    engine's assessment-date answer after it where the report gives one."""

    parts = [
        text["obligation_timeline.item"].format(
            obligation_id=item.obligation_id, article=item.article, actor=item.actor.value
        )
    ]
    if item.has_date_note:
        parts.append(text["obligation_timeline.date_note"])
    if item.applies_on_assessment_date is True:
        parts.append(text["obligation_timeline.applies"])
    elif item.applies_on_assessment_date is False:
        parts.append(text["obligation_timeline.not_yet"])
    return "; ".join(parts)


def assessment_date_label(assessment_date: str | None, text: Mapping[str, str]) -> str:
    """The assessment date the report carries, or that the profile gives none."""

    if assessment_date is None:
        return text["obligation_timeline.no_assessment_date"]
    return text["obligation_timeline.assessment_date"].format(date=assessment_date)
