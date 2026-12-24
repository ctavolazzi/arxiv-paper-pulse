"""Offline identity and observation accounting, independent of retrieval."""
from copy import deepcopy

import pytest

from arxiv_paper_pulse.paper_identity import analyze_papers, parse_arxiv_id

A = "2501.12345"
B = "2502.12345"


@pytest.mark.parametrize("value,base,version", [
    (A, A, None),
    ("arXiv:2501.12345v2", A, 2),
    ("http://arxiv.org/abs/0704.0001v1?x=y", "0704.0001", 1),
    ("https://export.arxiv.org/pdf/quant-ph/0201082v10.pdf#page=1", "quant-ph/0201082", 10),
    ("quant-ph/0201082", "quant-ph/0201082", None),
    ("https://www.arxiv.org/pdf/hep-th/9901001v3", "hep-th/9901001", 3),
])
def test_identifiers(value, base, version):
    assert parse_arxiv_id(value) == (base, version)


@pytest.mark.parametrize("value", [
    None, [], "https://ar\nxiv.org/abs/" + A, "2513.12345", "2501.00000", "2501.12345v0", "2501.12345v-1",
    "2501.12345v1junk", "2501.12345v01", "0703.1234", "quant-ph/0213082",
    "https://arxiv.org.evil.test/abs/" + A, "https://arxiv.org@evil.test/pdf/" + A,
    "https://evil.test/abs/" + A, "https://arxiv.org/other/" + A, "arXiv:" + A + ".pdf",
])
def test_invalid_identifiers(value):
    assert parse_arxiv_id(value) is None


def row(identifier, **kw):
    return dict(entry_id="http://arxiv.org/abs/" + identifier, title="Same title", **kw)


def test_five_observations_and_mixed_snapshots():
    old = [row(A + "v1", query="first")]
    batch = [row(A + "v1", query="second", retrieved_at="2025-01-02T00:00:00Z"),
             row(B + "v1"), row(A + "v2"), row(B + "v1")]
    batch[0]["entry_id"] = batch[0]["entry_id"].replace("http:", "https:")
    original = deepcopy((old, batch))
    view = analyze_papers(batch, source="now", history=[("old", old)])
    assert view == analyze_papers(batch, source="now", history=[("old", old)])
    assert (old, batch) == original
    assert len(view["observations"]) == 5
    assert list(view["papers"]) == ["arxiv:" + A, "arxiv:" + B]
    assert len(view["revisions"]) == 3
    assert [o["classification"] for o in view["observations"]] == [
        "new_paper", "duplicate_version", "new_paper", "new_version", "duplicate_version"]
    assert [o["version"] for o in view["latest"].values()] == [2, 1]
    old_obs, new_obs = view["observations"][:2]
    assert old_obs["snapshot"] == "old" and old_obs["retrieved_at"] is None
    assert new_obs["snapshot"] == "now" and new_obs["position"] == 0
    assert new_obs["query"] == "second" and new_obs["retrieved_at"] == batch[0]["retrieved_at"]
    batch[0]["title"] = "mutated"
    assert new_obs["record"] == original[1][0]


def test_numeric_order_missing_revisions_and_unknowns():
    rows = [row(A + v) for v in ("v5", "v10", "v9", "", "v9")] + [row(B)]
    view = analyze_papers(rows)
    assert [o["classification"] for o in view["observations"]] == [
        "new_paper", "new_version", "historical_version", "unknown_version",
        "duplicate_version", "new_paper"]
    assert len(view["revisions"]) == 3
    assert list(view["latest"]) == ["arxiv:" + A]
    assert view["latest"]["arxiv:" + A]["version"] == 10
    assert view["observations"][3]["version_id"] is None


def test_conflicting_metadata_and_partial_evidence():
    rows = [row(A + "v1"), row(A + "v1", doi="10.1/a"), row(A + "v1", doi="10.1/b"),
            row(B + "v1", doi="10.1/a")]
    view = analyze_papers(rows)
    assert len(view["papers"]) == 2
    assert view["revisions"]["arxiv:" + A + "v1"]["record"] == rows[0]
    assert view["observations"][1]["classification"] == "duplicate_version"
    conflict = view["observations"][2]
    assert conflict["classification"] == "metadata_conflict"
    assert conflict["conflicts"] == ["doi"] and conflict["record"] == rows[2]


def test_unresolved_never_coalesced():
    rows = [{}, {"id": "bad"}, row(A, source="other"), row(A + "v1", url=B), row(A + "v1", version=2),
            row(A + "v1", version_id="arxiv:" + A + "v2"), row(A, paper_id="arxiv:" + B)]
    view = analyze_papers(rows)
    assert not view["papers"] and not view["revisions"] and not view["latest"]
    assert [o["record"] for o in view["observations"]] == rows
    assert all(o["classification"] == "unresolved_identity" and o["reason"]
               for o in view["observations"])


def test_multiple_explicit_snapshots_and_legacy_url_equivalence():
    old = {"url": "http://arxiv.org/abs/quant-ph/0201082v9", "title": "Original"}
    recent = {"id": "arXiv:quant-ph/0201082v10", "title": "Recent"}
    batch = [{"id": "https://arxiv.org/pdf/quant-ph/0201082v9.pdf", "title": "Original"},
             {"entry_id": "quant-ph/0201082v8"}, dict(recent, title="Conflict")]
    view = analyze_papers(batch, history=[("first", [old]), ("next", [recent])])
    assert view["latest"]["arxiv:quant-ph/0201082"]["record"] == recent
    assert [o["classification"] for o in view["observations"][-3:]] == [
        "duplicate_version", "historical_version", "metadata_conflict"]
    assert view["observations"][-1]["conflicts"] == ["title"]


def test_unknown_then_first_known_revision_and_replay():
    rows = [row(A), row(A), row(A + "v5")]
    view = analyze_papers(rows, history=[("earlier", rows)])
    assert len(view["observations"]) == 6
    assert len(view["papers"]) == len(view["revisions"]) == 1
    assert view["latest"]["arxiv:" + A]["version"] == 5
    assert view["observations"][2]["classification"] == "new_version"
    assert view["observations"][-1]["classification"] == "duplicate_version"
