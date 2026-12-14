"""Case analysis (contract v2.2.0, PRD appendix B). Only closed values: no free narrative of the situation (D25)."""

from enum import StrEnum
from typing import Annotated

from pydantic import Field

from app.schemas.common import ApiModel, CheckIssueCode, UnitIdString


class AnswerMode(StrEnum):
    lookup = "lookup"
    case_analysis = "case_analysis"
    doc_check = "doc_check"  # v2.3.0, attachments only (PRD appendix E.5)


class CaseLabel(StrEnum):
    violation = "violation"
    no_violation = "no_violation"
    obligation_required = "obligation_required"
    needs_more_info = "needs_more_info"
    out_of_scope = "out_of_scope"
    no_conclusion = "no_conclusion"


class ApplicationVerdict(StrEnum):
    met = "met"
    not_met = "not_met"
    unclear = "unclear"


class CaseRole(StrEnum):
    controller = "controller"
    processor = "processor"
    third_party = "third_party"
    state_agency = "state_agency"
    data_subject = "data_subject"
    unknown = "unknown"


class CaseDomain(StrEnum):
    general = "general"
    advertising = "advertising"
    employment = "employment"
    recruitment = "recruitment"
    health_insurance = "health_insurance"
    banking_finance = "banking_finance"
    social_media = "social_media"
    cloud_computing = "cloud_computing"
    children = "children"
    other = "other"


class CaseDataType(StrEnum):
    basic = "basic"
    sensitive = "sensitive"
    children = "children"
    biometric = "biometric"
    location = "location"
    unknown = "unknown"


class CaseAction(StrEnum):
    collection = "collection"
    sharing_disclosure = "sharing_disclosure"
    trading = "trading"
    cross_border_transfer = "cross_border_transfer"
    breach = "breach"
    advertising = "advertising"
    deletion = "deletion"
    request_refusal = "request_refusal"
    monitoring = "monitoring"
    storage = "storage"
    consent_withdrawal = "consent_withdrawal"
    credit_scoring = "credit_scoring"
    document_verification = "document_verification"
    public_disclosure = "public_disclosure"


class CaseConsent(StrEnum):
    given = "given"
    not_given = "not_given"
    silence = "silence"
    withdrawn = "withdrawn"
    unknown = "unknown"


class CaseFactField(StrEnum):
    role = "role"
    domain = "domain"
    data_type = "data_type"
    actions = "actions"
    consent = "consent"
    paid = "paid"


class CaseFactSource(StrEnum):
    llm = "llm"
    rule = "rule"
    rule_and_llm = "rule_and_llm"


class CaseFacts(ApiModel):
    role: CaseRole
    domain: CaseDomain
    data_type: CaseDataType
    actions: list[CaseAction]
    consent: CaseConsent
    paid: bool | None
    source: dict[CaseFactField, CaseFactSource]


class ApplicationItem(ApiModel):
    line: str
    fact: str | None
    condition: str | None
    verdict: ApplicationVerdict | None
    citation_ids: list[UnitIdString]


class CaseSection(StrEnum):
    rules = "rules"
    application = "application"
    conclusion = "conclusion"


class FormatIssueCode(StrEnum):
    F1 = "F1"
    F2 = "F2"
    F3 = "F3"
    F4 = "F4"
    LLM = "LLM"


class FormatIssue(ApiModel):
    code: FormatIssueCode
    section: CaseSection | None
    message: str


class CaseCheckIssue(ApiModel):
    code: CheckIssueCode
    section: CaseSection
    sentence_index: Annotated[int, Field(ge=0)]
    target: str | None
    score: float | None
    message: str


class CaseCheck(ApiModel):
    passed: bool
    refused: bool
    format_issues: list[FormatIssue]
    errors: list[CaseCheckIssue]
    warnings: list[CaseCheckIssue]
    cited_ids: list[UnitIdString]
    last_llm_attempt: "CaseCheck | None"


class CaseAnalysis(ApiModel):
    label: CaseLabel
    facts: CaseFacts
    issue: str
    rules: list[str]
    application: list[ApplicationItem]
    conclusion: str
    follow_up_questions: list[str]
    is_fallback_frame: bool
    refused_by_rule: bool
    check: CaseCheck
