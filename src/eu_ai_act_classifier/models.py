"""Typed domain models for the EU AI Act classifier.

The input (:class:`SystemProfile`) is a structured description of an AI system:
the facts a lawyer establishes. The output (:class:`ClassificationReport`) is
the determined risk tier, the obligations that attach, the documentation a
provider or deployer owes, and an explicit review gate for the calls that turn
on facts the engine cannot settle on its own.

The screening fields are deliberately granular booleans. The legal judgment
sits in *how the facts are characterised* (does this tool "materially
influence" a hiring decision?); the engine only applies rules to characterised
facts. That division, lawyer characterises and engine subsumes, is what keeps
the output deterministic and auditable.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    PrivateAttr,
    WithJsonSchema,
    model_validator,
)


class Role(StrEnum):
    """Operator roles under the AIA. A single company often holds several."""

    PROVIDER = "provider"
    DEPLOYER = "deployer"
    IMPORTER = "importer"
    DISTRIBUTOR = "distributor"
    AUTHORIZED_REPRESENTATIVE = "authorized_representative"
    GPAI_PROVIDER = "gpai_provider"


class RiskTier(StrEnum):
    """The AIA's risk tiers, ordered by severity (see :data:`TIER_ORDER`)."""

    OUT_OF_SCOPE = "outside_scope"
    PROHIBITED = "prohibited"
    HIGH = "high_risk"
    LIMITED = "limited_risk"  # transparency obligations (Art. 50 AIA)
    MINIMAL = "minimal_risk"


TIER_ORDER: dict[RiskTier, int] = {
    RiskTier.PROHIBITED: 3,
    RiskTier.HIGH: 2,
    RiskTier.LIMITED: 1,
    RiskTier.MINIMAL: 0,
    RiskTier.OUT_OF_SCOPE: -1,
}


class Severity(StrEnum):
    BLOCKER = "blocker"
    HIGH = "high"
    MEDIUM = "medium"
    INFO = "info"


class Disposition(StrEnum):
    """Whether the engine reached a conclusion or handed off to a lawyer."""

    DETERMINED = "determined"
    REQUIRES_REVIEW = "requires_review"


class SourceStatus(StrEnum):
    """Legal status of the source supporting a report element."""

    BINDING_LEVEL_1 = "binding_level_1"
    PROVISIONAL_POLITICAL_AGREEMENT = "provisional_political_agreement"
    NONBINDING_GUIDANCE = "nonbinding_guidance"


class ScopeStatus(StrEnum):
    """Whether the submitted profile is within the AI Act triage perimeter."""

    IN_SCOPE = "in_scope"
    OUTSIDE_SCOPE = "outside_ai_act_scope"
    REQUIRES_REVIEW = "scope_requires_review"


class ReviewStatus(StrEnum):
    """Review posture for obligations and generated work products."""

    DRAFT = "draft"
    REVIEW_REQUIRED = "review_required"
    DETERMINED = "determined"


class ExcludedUse(StrEnum):
    """Common AI Act scope exclusions or carve-outs that need visible review."""

    MILITARY_DEFENCE_NATIONAL_SECURITY = "military_defence_national_security"
    RESEARCH_DEVELOPMENT_TESTING = "research_development_testing"
    PERSONAL_NON_PROFESSIONAL = "personal_non_professional"
    FREE_OPEN_SOURCE = "free_open_source"


class AnnexIII(StrEnum):
    """Annex III high-risk areas (Art. 6(2) AIA).

    Values double as short locators (``III.4.a`` = Annex III point 4(a)).
    ``UNSURE`` is the residual case: an Annex III area is implicated but the
    specific point is unsettled. The engine treats it conservatively as
    high-risk and routes it to review.
    """

    BIOMETRICS_REMOTE_ID = "III.1.a"
    BIOMETRICS_CATEGORISATION = "III.1.b"
    BIOMETRICS_EMOTION = "III.1.c"
    CRITICAL_INFRASTRUCTURE = "III.2"
    EDUCATION_ACCESS = "III.3.a"
    EDUCATION_EVALUATION = "III.3.b"
    EDUCATION_ASSESSMENT_LEVEL = "III.3.c"
    EDUCATION_PROCTORING = "III.3.d"
    EMPLOYMENT_SELECTION = "III.4.a"
    EMPLOYMENT_MANAGEMENT = "III.4.b"
    ESSENTIAL_PUBLIC_BENEFITS = "III.5.a"
    CREDITWORTHINESS = "III.5.b"
    INSURANCE_LIFE_HEALTH = "III.5.c"
    EMERGENCY_DISPATCH = "III.5.d"
    LAW_ENFORCEMENT_VICTIM_RISK = "III.6.a"
    LAW_ENFORCEMENT_POLYGRAPH = "III.6.b"
    LAW_ENFORCEMENT_EVIDENCE_RELIABILITY = "III.6.c"
    LAW_ENFORCEMENT_REOFFENDING_RISK = "III.6.d"
    LAW_ENFORCEMENT_PROFILING = "III.6.e"
    MIGRATION_POLYGRAPH = "III.7.a"
    MIGRATION_RISK_ASSESSMENT = "III.7.b"
    MIGRATION_APPLICATION_EXAMINATION = "III.7.c"
    MIGRATION_IDENTIFICATION = "III.7.d"
    JUSTICE = "III.8.a"
    DEMOCRATIC_PROCESSES = "III.8.b"
    UNSURE = "III.unsure"  # an Annex III area is implicated but the point is unclear


class ProhibitedPractice(StrEnum):
    """Prohibited practices (Art. 5(1) AIA), keyed to their letters."""

    SUBLIMINAL_MANIPULATION = "5.1.a"
    EXPLOITS_VULNERABILITIES = "5.1.b"
    # Points (ba) and (bb), inserted by Regulation (EU) 2026/1744, apply from 2 December 2026.
    NON_CONSENSUAL_INTIMATE_IMAGERY = "5.1.ba"
    CHILD_SEXUAL_ABUSE_MATERIAL = "5.1.bb"
    SOCIAL_SCORING = "5.1.c"
    PREDICTIVE_POLICING_INDIVIDUAL = "5.1.d"
    FACIAL_SCRAPING = "5.1.e"
    EMOTION_RECOGNITION_WORK_EDUCATION = "5.1.f"
    BIOMETRIC_CATEGORISATION_SENSITIVE = "5.1.g"
    REALTIME_REMOTE_BIOMETRIC_ID = "5.1.h"


class AnnexISection(StrEnum):
    """Annex I sections for the Art. 6(1) AIA product route.

    For a Section B product Art. 2(2) AIA lists only Art. 6(1), Art. 60a and
    Arts. 102 to 112, and Arts. 57 to 59 only in so far as the high-risk
    requirements have been integrated in the sectoral legislation; the report
    keeps Art. 5, Art. 50 and any Annex III duties for review. Regulation (EU)
    2026/1744 moved machinery to Section B:
    Section A, point 1 is deleted and Regulation (EU) 2023/1230 is Section B,
    point 21.
    """

    SECTION_A = "A"
    SECTION_B = "B"


class AnnexILegislation(StrEnum):
    """Union harmonisation legislation listed in Annex I AIA, as amended.

    Values are locators: ``I.A.2`` is Annex I, Section A, point 2. Regulation
    (EU) 2026/1744, Art. 1, point (41), deleted Section A, point 1 (Directive
    2006/42/EC, machinery) and added Section B, point 21 (Regulation (EU)
    2023/1230, machinery), so machinery is a Section B act and ``I.A.1`` does
    not exist. The engine derives the section from the point; the reviewer only
    names the legislation that covers the product.
    """

    TOYS = "I.A.2"
    RECREATIONAL_CRAFT = "I.A.3"
    LIFTS = "I.A.4"
    EXPLOSIVE_ATMOSPHERES_EQUIPMENT = "I.A.5"
    RADIO_EQUIPMENT = "I.A.6"
    PRESSURE_EQUIPMENT = "I.A.7"
    CABLEWAY_INSTALLATIONS = "I.A.8"
    PERSONAL_PROTECTIVE_EQUIPMENT = "I.A.9"
    GAS_APPLIANCES = "I.A.10"
    MEDICAL_DEVICES = "I.A.11"
    IN_VITRO_DIAGNOSTIC_DEVICES = "I.A.12"
    CIVIL_AVIATION_SECURITY = "I.B.13"
    TWO_OR_THREE_WHEEL_VEHICLES = "I.B.14"
    AGRICULTURAL_AND_FORESTRY_VEHICLES = "I.B.15"
    MARINE_EQUIPMENT = "I.B.16"
    RAIL_SYSTEM_INTEROPERABILITY = "I.B.17"
    MOTOR_VEHICLES_TYPE_APPROVAL = "I.B.18"
    MOTOR_VEHICLES_GENERAL_SAFETY = "I.B.19"
    UNMANNED_AIRCRAFT = "I.B.20"
    MACHINERY = "I.B.21"

    @property
    def section(self) -> AnnexISection:
        return AnnexISection(self.value.split(".")[1])


class EnterpriseSize(StrEnum):
    """The provider's size class for the SME and SMC simplifications of the AI Act.

    Art. 3, points (14a) and (14b) AIA, inserted by Regulation (EU) 2026/1744, Art. 1,
    point (4)(b). A fact the profile states; the engine does not apply the definitions.
    """

    SME = "sme"
    SMC = "smc"
    OTHER = "other"


class Derogation(BaseModel):
    """Art. 6(3) AIA derogation facts for an Annex III system.

    An Annex III system is *not* high-risk if it does not pose a significant
    risk of harm, but only where one of the four conditions holds AND the
    system does not perform profiling of natural persons. Profiling always
    keeps the system high-risk (Art. 6(3), third subparagraph, AIA).
    """

    narrow_procedural_task: bool = False
    improves_prior_human_activity: bool = False
    detects_patterns_without_replacing_human: bool = False
    preparatory_task: bool = False
    performs_profiling: bool = False

    @property
    def any_condition(self) -> bool:
        return (
            self.narrow_procedural_task
            or self.improves_prior_human_activity
            or self.detects_patterns_without_replacing_human
            or self.preparatory_task
        )


def _iso_date(value: str) -> str:
    # The Art. 111 AIA transitions compare these dates with fixed cut-off dates, so
    # only a calendar date in YYYY-MM-DD form is accepted ("2026-03-01", not
    # "March 2026" or "01.03.2026").
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        parsed = None
    if parsed is None or parsed.isoformat() != value:
        raise ValueError("must be an ISO date in YYYY-MM-DD form")
    return value


# "format": "date" alone is an annotation many validators skip, so the pattern keeps
# "March 2026" and "2026-W09-7" out at the schema level too.
IsoDate = Annotated[
    str,
    AfterValidator(_iso_date),
    WithJsonSchema({"type": "string", "format": "date", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}),
]


class Article5aFacts(BaseModel):
    """Facts for Art. 5(1a) AIA, shared by Art. 5(1)(ba) and (bb).

    Every fact is three-valued: ``true``, ``false`` or ``null`` (not established). A
    ``null`` that could change the result keeps the result UNKNOWN and routes it to
    review; it is never read as ``false``.
    """

    model_config = {"extra": "forbid"}

    intended_purpose: bool | None = Field(
        default=None,
        description=(
            "The generation or manipulation is the intended purpose of the AI system "
            "(Art. 5(1a)(a)(i) AIA)."
        ),
    )
    foreseeable_and_reproducible: bool | None = Field(
        default=None,
        description=(
            "The system's design, training, architecture, capabilities or user-facing "
            "functionalities make the generation or manipulation a reasonably foreseeable and "
            "reproducible outcome, without requiring significant technical modification "
            "(Art. 5(1a)(a)(ii) AIA)."
        ),
    )
    adequate_safeguards: bool | None = Field(
        default=None,
        description=(
            "The system has reasonable and adequate technical safety measures and other "
            "safeguards to reliably prevent the generation or manipulation, taking into account "
            "reasonably foreseeable misuse, and to correct observed or reported misuse "
            "(Art. 5(1a)(a)(ii) AIA)."
        ),
    )
    deployer_uses_for_that_purpose: bool | None = Field(
        default=None,
        description=(
            "The deployer uses the system for the purpose of generating or manipulating the "
            "material or performance (Art. 5(1a)(b) AIA)."
        ),
    )


class IntimateImageryScreen(Article5aFacts):
    """Facts for Art. 5(1), first subparagraph, point (ba) AIA, with Art. 5(1a) and (1b),
    which apply from 2 December 2026 (Art. 113, third paragraph, point (a) AIA)."""

    generates_material: bool | None = Field(
        default=None,
        description=(
            "The system generates realistic images, videos, audio or similar material of an "
            "identifiable natural person's intimate parts, or of an identifiable natural person "
            "engaged in sexually explicit activities. True also where that is not its purpose "
            "but a reasonably foreseeable and reproducible outcome, or a deployer's purpose in "
            "using it (Recital 12 of Regulation (EU) 2026/1744)."
        ),
    )
    manipulates_material_increasing_exposure: bool | None = Field(
        default=None,
        description=(
            "The system manipulates such material in a way that increases the exposure of any "
            "depicted intimate parts or alters the nature of any depicted sexually explicit "
            "activities. Other manipulation is not manipulation (Art. 5(1b) AIA)."
        ),
    )
    consent_ensured: bool | None = Field(
        default=None,
        description=(
            "The generation or manipulation takes place only with the depicted person's "
            "freely-given, specific, informed, unambiguous and explicit consent for it. "
            "Interpretation: read at system level for placing on the market and putting "
            "into service (docs/methodology.md)."
        ),
    )


class ChildSexualAbuseMaterialScreen(Article5aFacts):
    """Facts for Art. 5(1), first subparagraph, point (bb) AIA, with Art. 5(1a), which
    apply from 2 December 2026 (Art. 113, third paragraph, point (a) AIA)."""

    generates_or_manipulates: bool | None = Field(
        default=None,
        description=(
            "The system generates or manipulates material or performance within the meaning "
            "of Art. 2, points (c) and (e), of Directive 2011/93/EU. True also where that is "
            "not its purpose but a reasonably foreseeable and reproducible outcome, or a "
            "deployer's purpose in using it (Recital 12 of Regulation (EU) 2026/1744)."
        ),
    )
    without_right_defence_applies: bool | None = Field(
        default=None,
        description=(
            'A "without right" defence applies under national law. A fact the reviewer '
            "establishes; the engine does not evaluate national law."
        ),
    )


# Art. 3(14) AIA as replaced by Regulation (EU) 2026/1744, Art. 1, point (4)(a) (VERIFIED
# ledger row). The profile states annex_i_safety_component as a fact; the engine does not
# apply the definition. The field description, the intake hint, the playground field guide
# and the Annex I route finding (rules/high_risk.py) all quote this text.
SAFETY_COMPONENT_DEFINITION = (
    "Art. 3(14) AIA: a safety component is a component of a product or of an AI system which "
    "fulfils a safety function for that product or AI system, or the failure or "
    "malfunctioning of which endangers the health and safety of persons or property; a "
    "component fulfils a safety function where its intended purpose is to prevent or "
    "mitigate risks to health and safety of persons or property."
)


class SystemProfile(BaseModel):
    """Structured description of an AI system with characterised facts."""

    model_config = {"extra": "forbid"}

    @model_validator(mode="before")
    @classmethod
    def _drop_schema_reference(cls, data: Any) -> Any:
        # Profiles may point editors at schemas/system-profile.v1.schema.json
        # via "$schema"; that key is metadata, not a fact about the system.
        if isinstance(data, dict) and "$schema" in data:
            data = {key: value for key, value in data.items() if key != "$schema"}
        return data

    name: str
    description: str = ""
    # Duties attach per role, so a profile holds at least one.
    roles: list[Role] = Field(default_factory=lambda: [Role.PROVIDER], min_length=1)
    purpose: str = ""
    sector: str = ""

    # Scope and intake screens. Defaults preserve the alpha examples: a submitted
    # profile is treated as an in-scope AI system unless the caller says otherwise.
    is_ai_system: bool | None = True
    intended_purpose_source: str = ""
    eu_nexus: bool | None = True
    excluded_use_flags: list[ExcludedUse] = Field(default_factory=list)
    assessment_date: IsoDate | None = Field(
        default=None,
        description=(
            "The date of the placing on the market, putting into service or use under "
            "assessment. It decides whether a rule with a later application date applies "
            "(Art. 5(1)(ba) and (bb) AIA from 2026-12-02) and sets applies_on_assessment_date "
            "in the obligation graph. Null: those results stay open and go to review."
        ),
    )
    # The AI system's dates: Art. 111(2) and, for placing on the market, Art. 111(4) AIA.
    placing_on_market_date: IsoDate | None = Field(
        default=None,
        description=(
            "ISO date (YYYY-MM-DD) on which the AI system was placed on the Union market. "
            "Drives Art. 111(2) and (4) AIA. For Art. 111(2) the date on which the first unit "
            "of that type and model was placed on the market or put into service decides "
            "(recital 39 of Regulation (EU) 2026/1744), not the date of a later unit. Null: "
            "not given."
        ),
    )
    putting_into_service_date: IsoDate | None = Field(
        default=None,
        description=(
            "ISO date (YYYY-MM-DD) on which the AI system was put into service. Drives "
            "Art. 111(2) AIA, for which the first unit of that type and model placed on the "
            "market or put into service decides (recital 39 of Regulation (EU) 2026/1744). "
            "Null: not given."
        ),
    )
    significant_change_after_application_date: bool | None = Field(
        default=None,
        description=(
            "Art. 111(2) AIA: whether the design of a system placed on the market or put into "
            "service before its Chapter III date has changed significantly as from that date. "
            "That date is contested: the report uses the Art. 113, third paragraph, point (c) "
            "date for the route (2027-12-02 for Annex III, 2028-08-02 for Annex I), but the "
            "general date of 2026-08-02 may be meant. Null: not established."
        ),
    )
    # A system intended to be used by public authorities (Art. 111(2) AIA).
    public_authority_use: bool = False
    # The deployer is a public authority, Union institution, body, office or agency, or
    # acts on behalf of one (Art. 49(3) AIA). None: not established. Read only for a
    # profile that holds the deployer role.
    deployer_public_authority: bool | None = Field(
        default=None,
        description=(
            "Art. 49(3) AIA: the deployer is a public authority, Union institution, body, office "
            "or agency, or acts on behalf of one. Read only where the profile holds the deployer "
            "role. Null: not established. The report then asks for the status and goes to review "
            "on every Annex III point where the result is high-risk, and on an Annex I route "
            "where the 2 August 2030 date "
            "of Art. 111(2) AIA may turn on it; the registration of use is inferred, for "
            "review, where the system is intended to be used by public authorities or its "
            "Annex III point (5(a), 6 or 7) describes such use."
        ),
    )
    deployer_public_law_body: bool | None = None
    deployer_private_public_service: bool | None = None
    provider_established_outside_eu: bool = False
    has_authorised_representative: bool | None = None
    substantially_modifies_system: bool = False
    puts_name_or_trademark_on_system: bool = False
    # Art. 3(14a) and (14b) AIA (Regulation (EU) 2026/1744, Art. 1, point (4)(b)). Wording
    # only: it adds the SME and SMC simplifications to the Art. 11 and Art. 17 items and
    # never changes a tier or a disposition (VERIFIED ledger rows of 23 December 2026).
    enterprise_size: EnterpriseSize | None = Field(
        default=None,
        description=(
            "The provider's size, a fact the profile states; the classifier does not apply the "
            'definitions. "sme": a micro, small or medium-sized enterprise as defined in '
            "Article 2 of the Annex to Recommendation 2003/361/EC (Art. 3(14a) AIA), including "
            'a start-up that meets that definition. "smc": a small mid-cap enterprise as '
            "defined in point (2) of the Annex to Recommendation (EU) 2025/1099 "
            '(Art. 3(14b) AIA). "other": neither. Read only for a provider of a high-risk '
            'system with Chapter III items: "sme" or "smc" adds to the Art. 11 item and the '
            "Annex IV checklist the simplified technical documentation form (Art. 11(1), "
            "second subparagraph, AIA) and to the Art. 17 item the proportionality for SMEs "
            'and SMCs (Art. 17(2) AIA); "sme" also adds the Art. 63(1) AIA simplification, on '
            "the condition that the enterprise has no partner or linked enterprises. Wording "
            "only: never a tier or a disposition. Null, the default: not stated; the items "
            "keep their general wording."
        ),
    )

    # General-purpose AI model (Chapter V AIA)
    is_gpai_model: bool = False
    training_flops: float | None = Field(
        default=None,
        description=(
            "Cumulative training compute in FLOP; drives the Art. 51(2) systemic-risk presumption."
        ),
    )
    gpai_systemic_risk_designated: bool = False  # Commission designation under Art. 51(1)(b)
    # The model's own date for Art. 111(3) AIA, apart from the AI system's placing_on_market_date.
    gpai_model_placing_on_market_date: IsoDate | None = Field(
        default=None,
        description=(
            "Art. 111(3) AIA: the date the general-purpose AI model itself was placed on the "
            "market. Null: the model is dated by placing_on_market_date, for review."
        ),
    )

    # Prohibited-practice screens (Art. 5(1) AIA)
    prohibited_practices: list[ProhibitedPractice] = Field(default_factory=list)
    # Element facts for Art. 5(1)(ba) and (bb) AIA, from 2 December 2026. Null: not screened;
    # a declared 5.1.ba or 5.1.bb stands for the elements, and a system that generates
    # synthetic content or deep fakes with neither goes to review.
    intimate_imagery: IntimateImageryScreen | None = Field(
        default=None,
        description=(
            "Element facts for Art. 5(1)(ba) AIA read with Art. 5(1a) and (1b). Null: not "
            "screened; for a system that generates synthetic content or deep fakes and does not "
            "declare 5.1.ba, that goes to review."
        ),
    )
    child_sexual_abuse_material: ChildSexualAbuseMaterialScreen | None = Field(
        default=None,
        description=(
            "Element facts for Art. 5(1)(bb) AIA read with Art. 5(1a). Null: not screened; for "
            "a system that generates synthetic content or deep fakes and does not declare "
            "5.1.bb, that goes to review."
        ),
    )

    # High-risk screens
    annex_i_safety_component: bool = Field(
        default=False,
        description=(
            "Art. 6(1)(a) AIA: the system is intended to be used as a safety component of a "
            "product covered by the Union harmonisation legislation in Annex I, or is itself "
            f"such a product. {SAFETY_COMPONENT_DEFINITION} A fact the profile states; the "
            "classifier does not apply the definition."
        ),
    )
    annex_i_third_party_assessment: bool = False  # Art. 6(1)(b): third-party conformity assessment
    # Art. 6(1a) to (1c) AIA, inserted by Regulation (EU) 2026/1744, Art. 1, point (8). Read
    # only where both Art. 6(1) facts above are true (transitions.annex_i_route); elsewhere
    # a given value is reported as not used. Literal reading; confirm with counsel.
    annex_i_component_non_safety_aspects_only: bool | None = Field(
        default=False,
        description=(
            "Art. 6(1a) AIA: true asserts that the system counts under Art. 6(1)(a) only as a "
            "safety component of an Annex I product and is solely used for non-safety related "
            "aspects of user assistance, performance optimisation, service efficiency, "
            "automation or convenience or quality control. Does not apply where the AI system "
            "is itself the Annex I product. True takes the system off the Art. 6(1) route only "
            "with annex_i_failure_endangers_health_safety false (Art. 6(1b) AIA). Null: not "
            "established, so the report goes to review and keeps the route unless "
            "annex_i_assessment_solely_non_health_safety true takes the system off it. Read "
            "only where annex_i_safety_component and annex_i_third_party_assessment are both "
            "true. Literal reading of Art. 6(1a)-(1c) AIA; confirm with counsel."
        ),
    )
    annex_i_failure_endangers_health_safety: bool | None = Field(
        default=None,
        description=(
            "Art. 6(1b) AIA: the failure or malfunctioning of the system would endanger health "
            "and safety, so it qualifies as a safety component notwithstanding Art. 6(1a). Read "
            "only where annex_i_component_non_safety_aspects_only is true (and both Art. 6(1) "
            "facts are). Null, the default: not established, so the report goes to review and "
            "keeps the route unless annex_i_assessment_solely_non_health_safety true takes the "
            "system off it. Literal reading of Art. 6(1a)-(1c) AIA; confirm with counsel."
        ),
    )
    annex_i_assessment_solely_non_health_safety: bool | None = Field(
        default=False,
        description=(
            "Art. 6(1c) AIA: true asserts that the third-party conformity assessment is "
            "required solely due to risks other than risks to health and safety, such as radio "
            "spectrum or electromagnetic interference that do not affect health and safety; "
            "the condition in Art. 6(1)(b) is then not met and the Art. 6(1) route does not "
            "apply. Null: not established, so the report goes to review and keeps the route "
            "unless Art. 6(1a) AIA, on the facts stated, takes the system off it. Read only "
            "where annex_i_safety_component and annex_i_third_party_assessment are both true. "
            "Literal reading of Art. 6(1a)-(1c) AIA; confirm with counsel."
        ),
    )
    annex_i_legislation: AnnexILegislation | None = Field(
        default=None,
        description=(
            "The Annex I AIA legislation covering the Art. 6(1) product, as a locator "
            "(I.B.21 is Annex I, Section B, point 21, machinery under Regulation (EU) "
            "2023/1230). It decides the Annex I section. Null: annex_i_section is used."
        ),
    )
    annex_i_section: AnnexISection | None = Field(
        default=None,
        # Whether Art. 2(2) also displaces Art. 5, Art. 50 and Annex III duties is open (PENDING
        # rows in docs/REGULATORY_CLAIM_LEDGER.md), so the schema does not state it as settled.
        description=(
            "Annex I section of the Art. 6(1) AIA product, where annex_i_legislation is not "
            "given; it must match annex_i_legislation where both are. For Section B, Art. 2(2) "
            "AIA limits it to the provisions it lists; the report keeps Art. 5, Art. 50 and any "
            "Annex III duties for review. Null with no legislation: the report keeps the "
            "Section A duties and goes to review."
        ),
    )
    annex_iii_area: AnnexIII | None = None  # Art. 6(2) + Annex III
    used_for_financial_fraud_detection: bool | None = Field(
        default=False,
        description=(
            "Annex III point 5(b) AIA excepts AI systems used for the purpose of detecting "
            "financial fraud. On a III.5.b profile, true (asserted) or null (unknown) raises a "
            "review question; the system stays high-risk until it is answered."
        ),
    )
    derogation: Derogation = Field(default_factory=Derogation)

    # Transparency screens (Art. 50 AIA)
    interacts_with_natural_persons: bool = False  # 50(1)
    generates_synthetic_content: bool = False  # 50(2)
    deploys_emotion_or_biometric_categorisation: bool = False  # 50(3)
    generates_deepfakes: bool = False  # 50(4)

    @model_validator(mode="after")
    def _section_matches_legislation(self) -> SystemProfile:
        legislation = self.annex_i_legislation
        if legislation and self.annex_i_section and self.annex_i_section != legislation.section:
            raise ValueError(
                f"annex_i_section {self.annex_i_section.value} contradicts annex_i_legislation "
                f"{legislation.value}, which is in Annex I, Section {legislation.section.value}"
            )
        return self

    @property
    def effective_annex_i_section(self) -> AnnexISection | None:
        """The section ``annex_i_legislation`` decides, else ``annex_i_section``."""

        if self.annex_i_legislation is not None:
            return self.annex_i_legislation.section
        return self.annex_i_section

    @property
    def is_provider(self) -> bool:
        return Role.PROVIDER in self.roles

    @property
    def is_deployer(self) -> bool:
        return Role.DEPLOYER in self.roles

    @property
    def is_importer(self) -> bool:
        return Role.IMPORTER in self.roles

    @property
    def is_distributor(self) -> bool:
        return Role.DISTRIBUTOR in self.roles

    @property
    def is_authorized_representative(self) -> bool:
        return Role.AUTHORIZED_REPRESENTATIVE in self.roles


class Finding(BaseModel):
    """One classification result with its citation and severity."""

    rule_id: str
    citation: str
    citation_verified: bool = True
    title: str
    detail: str = ""
    severity: Severity = Severity.INFO
    tier: RiskTier | None = None


class Obligation(BaseModel):
    """A duty that attaches once a tier/role is determined."""

    article: str
    citation_verified: bool = True
    title: str
    applies_to: Role
    requirement: str


class TimelineItem(BaseModel):
    provision: str
    applies_from: str
    note: str
    source_status: SourceStatus = SourceStatus.BINDING_LEVEL_1
    source_id: str = "ai-act-2024-1689"
    source_url: str = ""


class RegulatorySource(BaseModel):
    source_id: str
    title: str
    legal_status: SourceStatus
    url: str
    retrieved_on: str
    citation_label: str
    implementation_note: str


class ScopeAssessment(BaseModel):
    status: ScopeStatus = ScopeStatus.IN_SCOPE
    is_ai_system: bool | None = True
    intended_purpose_source: str = ""
    eu_nexus: bool | None = True
    excluded_use_flags: list[ExcludedUse] = Field(default_factory=list)
    assessment_date: str | None = None
    transitional_status: str = "No transitional limitation identified from the submitted facts."
    notes: list[str] = Field(default_factory=list)


class ObligationGraphItem(BaseModel):
    obligation_id: str
    article: str
    actor: Role
    trigger: str
    requirement: str
    evidence_artifact: str
    source_status: SourceStatus
    source_url: str
    # Null: the date turns on a fact not given, named in the note and the open questions.
    application_date: str | None
    review_status: ReviewStatus
    # Qualifies the application date: a contestable reading of Art. 113 AIA or a
    # transitional rule in Art. 111 AIA.
    application_date_note: str | None = None
    # Whether the obligation applies on the profile's assessment_date ("on or after"). Null
    # where the assessment date is not given, where the unknown or contested application
    # date could fall either side of it, or where Art. 111(2) AIA makes the duty attach only
    # after a significant change in design and the date has come.
    applies_on_assessment_date: bool | None = None
    # Engine-internal, never reported: the deferred alternative of a contested application
    # date (Chapter III, Section 5 and Chapter IX items), and whether the duty attaches only
    # after a significant change under Art. 111(2) AIA. applies_on_assessment_date reads them.
    _deferred_date: str | None = PrivateAttr(default=None)
    _after_significant_change: bool = PrivateAttr(default=False)
    # The requirement of the report.obligations entry where it differs from this item's:
    # the entry repeats a counsel flag that the item carries in application_date_note.
    _listed_requirement: str | None = PrivateAttr(default=None)


class AdvisoryNote(BaseModel):
    note_id: str
    title: str
    detail: str
    source_id: str
    source_status: SourceStatus = SourceStatus.NONBINDING_GUIDANCE
    source_url: str
    review_status: ReviewStatus = ReviewStatus.REVIEW_REQUIRED


class ClassificationReport(BaseModel):
    """The engine's output: tier, obligations, documentation, and review gate."""

    system: str
    regulation: str
    classifier_version: str = Field(
        description="The eu-ai-act-classifier version that produced this report."
    )
    risk_tier: RiskTier
    disposition: Disposition
    scope: ScopeAssessment = Field(default_factory=ScopeAssessment)
    roles: list[Role]
    is_gpai: bool = False
    gpai_systemic: bool = False
    findings: list[Finding] = Field(default_factory=list)
    obligations: list[Obligation] = Field(default_factory=list)
    documentation_required: list[Obligation] = Field(default_factory=list)
    transparency_obligations: list[Obligation] = Field(default_factory=list)
    obligation_graph: list[ObligationGraphItem] = Field(default_factory=list)
    timeline: list[TimelineItem] = Field(default_factory=list)
    source_manifest: list[RegulatorySource] = Field(default_factory=list)
    advisory_notes: list[AdvisoryNote] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    unverified_citations: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "This is a screening tool, not legal advice. It does not produce a "
        "conformity assessment and it does not replace review by a qualified "
        "lawyer. Determinations marked 'requires_review' turn on facts the "
        "engine cannot settle."
    )
