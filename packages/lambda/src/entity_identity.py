"""Conservative lexical identity and review flags; not a clinical terminology service."""
import re
import unicodedata

IDENTITY_VERSION = "lexical-v1"
NAME_TYPES = frozenset({
    "Disease", "Treatment", "Medication", "Drug", "Symptom",
    "ExaminationMethod", "AnatomicalLocation", "Procedure", "AdverseEffect",
})
CATEGORY_TYPES = {
    "Diseases": "Disease", "Medication Name": "Medication",
    "Non-Medication Treatment": "Treatment", "Clinical Manifestations": "Symptom",
    "Examination Methods": "ExaminationMethod",
    "Examination Indicators": "ExaminationIndicator",
    "Medication Dosage": "MedicationAttribute", "Medication Frequency": "MedicationAttribute",
    "Medication Methods": "MedicationAttribute",
    "Disease Staging and Classification": "DiseaseAttribute", "Pathogenesis": "DiseaseAttribute",
    "Cause": "DiseaseAttribute", "Severity": "SymptomAttribute", "Duration": "TimeAttribute",
    "Location": "AnatomicalLocation", "Surgery": "Procedure",
    "Adverse Reactions": "AdverseEffect", "Examination Indicator Values": "LabValue",
}
# Explicit, type-scoped retrieval expansions only. No node merges.
DISEASE_ALIASES = (
    ("type 1 diabetes", "type 1 diabetes mellitus", "t1d", "t1dm"),
    ("type 2 diabetes", "type 2 diabetes mellitus", "t2d", "t2dm"),
    ("chronic kidney disease", "ckd"),
)
ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def lexical_key(value, entity_type):
    if not isinstance(value, str):
        raise ValueError("Entity surface form must be a string")
    text = " ".join(unicodedata.normalize("NFC", value).split())
    if not text:
        raise ValueError("Entity surface form is empty")
    # Preserve punctuation, digits, full length, and case of quantity/attribute
    # values. Medication/product expressions containing numbers or unit
    # separators remain case-sensitive to avoid collapsing different strengths.
    if entity_type in NAME_TYPES:
        if entity_type not in {"Medication", "Drug"} or not re.search(r"[\d/%+]", text):
            text = text.translate(ASCII_LOWER)
    return text


def query_keys(value, entity_type):
    key = lexical_key(value, entity_type)
    if entity_type == "Disease":
        for group in DISEASE_ALIASES:
            if key in group:
                return frozenset(group)
    return frozenset({key})


def surface_present(value, text, category):
    """Match complete lexical spans, not substrings inside longer words."""
    entity_type = CATEGORY_TYPES.get(category, "")
    phrase = lexical_key(value, entity_type)
    # Normalize text with the same case policy selected for the phrase, not
    # the whole document (which can contain unrelated numeric expressions).
    haystack = " ".join(unicodedata.normalize("NFC", text).split())
    if entity_type in NAME_TYPES:
        if entity_type not in {"Medication", "Drug"} or not re.search(r"[\d/%+]", phrase):
            haystack = haystack.translate(ASCII_LOWER)
    left = r"(?<!\w)" if phrase[0].isalnum() or phrase[0] == "_" else ""
    right = r"(?!\w)" if phrase[-1].isalnum() or phrase[-1] == "_" else ""
    return bool(re.search(left + re.escape(phrase) + right, haystack))


def review_flags(category, value, entities=None):
    """Narrow high-confidence heuristics; flags are not clinical adjudication."""
    key = " ".join(value.casefold().split())
    flags = []
    if category == "Duration" and re.fullmatch(r"(?:19|20)\d{2}", key):
        flags.append("bare_calendar_year_as_duration")
    if category == "Examination Methods" and key in {
        "systematic review", "meta-analysis", "meta analysis",
        "randomized controlled trial", "randomised controlled trial",
    }:
        flags.append("research_design_as_clinical_examination")
    if category == "Diseases" and key == "glucose metabolism":
        flags.append("physiologic_process_as_disease")
    if category == "Clinical Manifestations" and entities:
        disease_keys = {" ".join(x.casefold().split()) for x in entities.get("Diseases", [])
                        if isinstance(x, str)}
        if key in disease_keys:
            flags.append("disease_manifestation_category_overlap")
    return flags
