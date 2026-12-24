"""Resolve arXiv identities and compare explicitly supplied raw snapshots."""
import re
from copy import deepcopy
from itertools import chain
from urllib.parse import urlsplit


# Modern identifiers began in April 2007, with five-digit serials from 2015.
_MODERN = re.compile(r"([0-9]{4})\.([0-9]{4,5})(?:v([1-9][0-9]*))?")
_LEGACY = re.compile(r"([a-z-]+)(?:\.[A-Z]{2})?/([0-9]{4})([0-9]{3})(?:v([1-9][0-9]*))?")
_ARCHIVES = set("""
    acc-phys adap-org alg-geom ao-sci astro-ph atom-ph bayes-an chao-dyn chem-ph
    cmp-lg comp-gas cond-mat cs dg-ga funct-an gr-qc hep-ex hep-lat hep-ph hep-th
    math math-ph mtrl-th nlin nucl-ex nucl-th patt-sol physics plasm-ph q-alg
    q-bio quant-ph solv-int supr-con
""".split())
_HOSTS = {"arxiv.org", "www.arxiv.org", "export.arxiv.org"}


def parse_arxiv_id(value):
    """Return (base ID, optional revision) or None for unrecognized input."""
    if not isinstance(value, str):
        return None
    token = value.strip()
    if token[:6].lower() == "arxiv:":
        token = token[6:].strip()
    elif "://" in token:
        if any(ch.isspace() for ch in token):
            return None
        try:
            url = urlsplit(token)
        except ValueError:
            return None
        if url.scheme not in ("http", "https") or url.netloc.lower() not in _HOSTS:
            return None
        kind, _, token = url.path[1:].partition("/")
        if kind not in ("abs", "pdf"):
            return None
        if kind == "pdf" and token.endswith(".pdf"):
            token = token[:-4]

    match = _MODERN.fullmatch(token)
    if match:
        date, serial, revision = match.groups()
        if date < "0704" or len(serial) != (4 if date < "1501" else 5):
            return None
        base = f"{date}.{serial}"
    else:
        match = _LEGACY.fullmatch(token)
        if not match:
            return None
        archive, date, serial, revision = match.groups()
        if archive not in _ARCHIVES or "0703" < date < "9108":
            return None
        base = f"{archive}/{date}{serial}"
    if not 1 <= int(date[2:]) <= 12 or int(serial) == 0:
        return None
    try:
        return base, int(revision) if revision else None
    except ValueError:  # Overlong integer input
        return None


def resolve_identity(record):
    """Cross-check the source fields, keeping the original record intact."""
    if record.get("source") not in (None, "arxiv"):
        return None, "Unsupported source"
    bases, versions = set(), set()
    for key in ("entry_id", "id", "url", "arxiv_id", "paper_id", "version_id",
                "canonical_url", "pdf_url"):
        value = record.get(key)
        if value is None or value == "":
            continue
        parsed = parse_arxiv_id(value)
        if not parsed:
            return None, f"Invalid {key}"
        base, version = parsed
        bases.add(base)
        if version is not None:
            versions.add(version)
    explicit = record.get("version")
    if explicit is not None:
        if type(explicit) is not int or explicit < 1:
            return None, "Invalid version"
        versions.add(explicit)
    if not bases:
        return None, "Missing arXiv identifier"
    if len(bases) != 1 or len(versions) > 1:
        return None, "Contradictory arXiv identifiers"
    base = bases.pop()
    version = versions.pop() if versions else None
    paper_id = f"arxiv:{base}"
    return dict(arxiv_id=base, paper_id=paper_id, version=version,
                version_id=f"{paper_id}v{version}" if version else None), None


# Compare shared, substantive evidence only. Absence in a legacy row is not
# disagreement. URLs have already been checked for identity above.
_METADATA = ("title", "abstract", "published", "authors", "categories", "primary_category",
             "updated", "doi", "journal_ref", "comment")


def _compare_metadata(record, evidence):
    conflicts = []
    for field in _METADATA:
        value = record.get(field)
        if value in (None, "", []):
            continue
        if evidence.setdefault(field, value) != value:
            conflicts.append(field)
    return conflicts


def _observations(snapshots):
    for snapshot, rows in snapshots:
        for position, row in enumerate(rows):
            record = deepcopy(row)
            yield dict(
                snapshot=str(snapshot),
                position=position,
                record=record,
                query=record.get("query"),
                retrieved_at=record.get("retrieved_at"),
            )


def analyze_papers(records, *, source="batch", history=()):
    """Index history (ordered pairs of snapshot name and rows), then this batch.

    Return independent copies of raw evidence, in input order. The three maps
    point to first observations, with latest selected by numeric revision.
    No filesystem access, implicit archive discovery or model operations.
    """
    observations = list(_observations(chain(history, [(source, records)])))
    papers, revisions, latest, evidence = {}, {}, {}, {}
    for observation in observations:
        record = observation["record"]
        identity, reason = resolve_identity(record)
        if reason:
            observation.update(classification="unresolved_identity", reason=reason)
            continue

        observation.update(identity)
        paper = identity["paper_id"]
        revision = identity["version_id"]
        first = paper not in papers
        papers.setdefault(paper, observation)
        if revision is None:
            observation["classification"] = "new_paper" if first else "unknown_version"
            continue

        conflicts = _compare_metadata(record, evidence.setdefault(revision, {}))
        if revision in revisions:
            if conflicts:
                observation.update(classification="metadata_conflict", conflicts=conflicts)
            else:
                observation["classification"] = "duplicate_version"
            continue

        revisions[revision] = observation
        if paper in latest and identity["version"] < latest[paper]["version"]:
            observation["classification"] = "historical_version"
        else:
            observation["classification"] = "new_paper" if first else "new_version"
            latest[paper] = observation

    return dict(observations=observations, papers=papers, revisions=revisions, latest=latest)
