"""Read one equipment entry at a time. Never use a track number as a lift ID."""
import re

# An estimated return date alone does not establish an outage. Require a local
# heading on the preceding line. Do not carry it to another section or station.
HEADING = re.compile(
    r"(?:[🚉🚈⚠]\ufe0f?\s*)?(?:(?:elevatorer|lifte)(?: på [^:!?]{1,70})? (?:er )?ude af drift|"
    r"(?:lifts|elevators) out of service)\s*:?", re.I)
DOWN = re.compile(
    r"(?:(?:taget )?ud(?:e)? af drift(?: permanent)?|"
    r"(?:temporarily )?(?:out of service|unavailable|closed))\.?", re.I)
ESTIMATE = re.compile(
    r"(?:forventes i drift(?: den)?|expected back in service(?: on)?) "
    r"\d{1,2}[./-]\d{1,2}[./-](?:\d{2}|\d{4})\.?", re.I)
LABEL = re.compile(r"\b(?:elevator|lift|elev\.)\s+(?:nr\.\s*|#)?"
                   r"([a-z]{0,3}\d{1,5}[a-z]?)(?=\s|$)", re.I)
OTHER = re.compile(r"\b(?:if|when|unless|use|take|via|near|beside|alternative|instead|"
                   r"hvis|når|ved siden af|benyt|brug|alternativ|eller|og|or|and|"
                   r"escalator|rulletrappe|elevators?|lifts?|elev)\b", re.I)
# Restrict text after the identifier to location annotations.
LOCATION = re.compile(r"(?:spor|perron|track|platform)\s+\d+[a-z]?"
                      r"|(?:ved|mod|towards?|at|by) [\w .'-]{1,70}", re.I)


def outage_ids(text):
    """Emit the exact original ID spans, without inferring any replacement."""
    heading = False
    for hit in re.finditer(r"[^\n]*(?:\n|$)", text):
        line = hit[0].rstrip()
        left, colon, status = line.partition(":")
        status = status.strip()
        eligible = DOWN.fullmatch(status) or (heading and ESTIMATE.fullmatch(status))
        heading = HEADING.fullmatch(line.strip()) is not None
        if not (eligible and colon) or len(left) > 160:
            continue
        label = LABEL.search(left)
        if not label:
            continue
        prefix, suffix = left[:label.start()], left[label.end():].strip()
        if (OTHER.search(prefix + " " + suffix) or
                (suffix and not LOCATION.fullmatch(suffix))):
            continue
        yield label[1].upper(), [hit.start() + pos for pos in label.span(1)]
