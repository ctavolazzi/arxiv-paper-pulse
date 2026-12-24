"""Add schema 2 fields using only the arXiv result and the batch clock."""
from datetime import datetime, timezone

from .paper_identity import resolve_identity


def _updated(value):
    if not value or value == datetime.min:  # arxiv.Result's absent-date sentinel
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def enrich_record(record, result, retrieved_at):
    """Extend a newly mapped legacy record without replacing its identifiers."""
    record.update(
        schema_version=2,
        source="arxiv",
        authors=[author.name for author in getattr(result, "authors", None) or []],
        categories=list(getattr(result, "categories", None) or []),
        updated=_updated(getattr(result, "updated", None)),
        retrieved_at=retrieved_at,
    )
    for key in ("primary_category", "doi", "journal_ref", "comment", "pdf_url"):
        record[key] = getattr(result, key, None) or None
    identity, reason = resolve_identity(record)
    if reason:
        record.update(arxiv_id=None, paper_id=None, version=None, version_id=None,
                      canonical_url=None)
        return
    record.update(identity)
    identifier = identity["arxiv_id"]
    if identity["version"] is not None:
        identifier += f"v{identity['version']}"
    record["canonical_url"] = f"https://arxiv.org/abs/{identifier}"
