"""Pre-tender question bank, version 1, exactly as proposed in the Module 1 workflow document (section 7).

The questions are fixed. Wording and answer types change only through a new published version.
"""

from app.models.pretender import PreQuestion

SECTIONS: dict[str, str] = {
    "A": "Tender identification",
    "B": "Cost and commercial terms",
    "C": "Project details",
    "D": "Timeline",
    "E": "Eligibility (as stated in the documents)",
    "F": "Risks and opportunities",
    "G": "Contact and submission",
}

_SEED: list[tuple[str, str, str]] = [
    ("PT-A01", "A", "What is the tender title / name of work?|Text"),
    ("PT-A02", "A", "What is the tender reference or NIT number?|Text"),
    ("PT-A03", "A", "Who is the issuing authority (organisation and department)?|Text"),
    ("PT-A04", "A", "What type of tender is it (open / limited / global; single or two envelope)?|Category"),
    ("PT-A05", "A", "What is the contract type (EPC, item rate, percentage rate, lump sum)?|Category"),
    ("PT-A06", "A", "Through which portal or mode must bids be submitted?|Text"),
    ("PT-A07", "A", "Has a corrigendum or addendum been issued, and what does it change?|List"),
    ("PT-B01", "B", "What is the estimated project cost / value put to tender?|Money"),
    ("PT-B02", "B", "Is the estimated cost inclusive or exclusive of GST?|Category"),
    ("PT-B03", "B", "What is the tender document fee, and how is it paid?|Money + text"),
    ("PT-B04", "B", "What is the EMD / bid security amount, and in what form is it accepted?|Money + text"),
    ("PT-B05", "B", "Is any EMD exemption available (for example for MSEs)?|Yes/No + text"),
    ("PT-B06", "B", "What performance security is required (% of contract value)?|Percentage"),
    ("PT-B07", "B", "Is a mobilisation advance available, and on what terms?|Yes/No + text"),
    ("PT-B08", "B", "Is there a price variation / escalation clause?|Yes/No"),
    ("PT-B09", "B", "What are the payment terms (running bills, milestones, retention)?|Text"),
    ("PT-B10", "B", "What is the liquidated damages rate and its maximum cap?|Percentage + text"),
    (
        "PT-C01",
        "C",
        "What is the project type (residential, commercial, institutional, industrial, "
        "infrastructure)?|Category",
    ),
    ("PT-C02", "C", "Where is the project located (site, city, district, state)?|Text"),
    ("PT-C03", "C", "What is the plot / site area?|Area"),
    ("PT-C04", "C", "What is the total built-up area?|Area"),
    ("PT-C05", "C", "How many buildings / blocks and floors (including basements)?|Number + text"),
    ("PT-C06", "C", "What is the scope of work, in summary?|Text (≤ 3 lines)"),
    ("PT-C07", "C", "What are the major work components (civil, MEP, finishes, external works)?|List"),
    ("PT-C08", "C", "Are special technologies, materials or green-building ratings required?|List"),
    ("PT-C09", "C", "Is a site visit mandatory or recommended?|Yes/No + text"),
    ("PT-D01", "D", "When was the tender published?|Date"),
    ("PT-D02", "D", "What is the document sale / download period?|Date range"),
    ("PT-D03", "D", "When and where is the pre-bid meeting?|Date-time + text"),
    ("PT-D04", "D", "What is the last date for pre-bid queries?|Date"),
    ("PT-D05", "D", "What is the bid submission deadline (date and time)?|Date-time"),
    ("PT-D06", "D", "When is the technical bid opening?|Date-time"),
    ("PT-D07", "D", "When is the financial bid opening (if stated)?|Date-time"),
    ("PT-D08", "D", "What is the project completion period?|Duration"),
    ("PT-D09", "D", "What is the defect liability / maintenance period?|Duration"),
    ("PT-D10", "D", "What is the bid validity period?|Duration"),
    (
        "PT-E01",
        "E",
        "What minimum average annual turnover is required, over how many years?|Money + duration",
    ),
    ("PT-E02", "E", "What similar-work experience is required (number, value, period)?|Text"),
    ("PT-E03", "E", "What minimum net worth or solvency is required?|Money"),
    ("PT-E04", "E", "What contractor registration or class is required?|Text"),
    ("PT-E05", "E", "Is a joint venture / consortium permitted, and on what conditions?|Yes/No + text"),
    ("PT-E06", "E", "What key personnel are required?|List"),
    ("PT-E07", "E", "What key plant and machinery are required?|List"),
    ("PT-E08", "E", "What other mandatory registrations or certificates are required?|List"),
    (
        "PT-F01",
        "F",
        "Are there unusual or onerous conditions (high LD, short duration, unlimited liability)?|List",
    ),
    ("PT-F02", "F", "Are there restrictions (local preference, sub-contracting limits, declarations)?|List"),
    (
        "PT-F03",
        "F",
        "Are site constraints mentioned (access, occupied premises, working hours, approvals)?|List",
    ),
    ("PT-F04", "F", "Is the funding source or scheme mentioned?|Text"),
    ("PT-F05", "F", "What dispute resolution / arbitration route is stated?|Text"),
    ("PT-G01", "G", "Who is the tender inviting officer, and what are the contact details?|Text"),
    ("PT-G02", "G", "What envelopes / documents must be submitted with the bid?|List"),
]


def seed_questions() -> list[PreQuestion]:
    """Version 1 of the bank: 51 questions in seven sections."""
    questions: list[PreQuestion] = []
    for question_id, section_key, text in _SEED:
        wording, answer_type = text.split("|", 1)
        questions.append(
            PreQuestion(
                id=question_id,
                section=f"{section_key}. {SECTIONS[section_key]}",
                question=wording,
                answer_type=answer_type,
            )
        )
    return questions


def validate_bank(questions: list[PreQuestion]) -> None:
    """Raises ValueError when a published version is unusable: empty, duplicated or unnamed questions."""
    if not questions:
        raise ValueError("a question bank needs at least one question")
    ids = [q.id for q in questions]
    if len(ids) != len(set(ids)):
        raise ValueError("question IDs must be unique")
    for question in questions:
        if not question.question.strip() or not question.section.strip():
            raise ValueError(f"{question.id} needs a question and a section")
