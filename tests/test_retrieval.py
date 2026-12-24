"""Offline checks for the public reader and search endpoint."""
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import arxiv
import pytest
from fastapi.testclient import TestClient

from arxiv_paper_pulse import ArxivSummarizer, api, config


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config, "GEMINI_API_KEY", None)
    monkeypatch.setattr(api, "summarizer_cache", {})
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(key, raising=False)

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected prompt, Gemini client or network request")

    monkeypatch.setattr("builtins.input", forbidden)
    monkeypatch.setattr("google.genai.Client", forbidden)
    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture
def results(monkeypatch):
    stub = Mock()
    monkeypatch.setattr(arxiv.Client, "results", stub)
    return stub


def result(version, title):
    return SimpleNamespace(
        entry_id=f"http://arxiv.org/abs/{version}", title=title,
        published=datetime(2025, 1, 1, tzinfo=timezone.utc), summary="Abstract",
    )


def reports():
    return {p: p.read_bytes() for d in (config.BRIEFING_DIR, config.SUMMARY_DIR)
            for p in Path(d).rglob("*") if p.is_file()}


@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("via_api", [False, True])
def test_fresh_searches(results, existing, via_api, monkeypatch):
    if existing:
        for directory, name, text in [
            (config.BRIEFING_DIR, "2000-01-01_000000_briefing.md", "Previous report"),
            (config.SUMMARY_DIR, "2000-01-01_000000_summary.json", '[{"summary":"prior"}]'),
        ]:
            Path(directory).mkdir(parents=True)
            (Path(directory) / name).write_text(text)
    before = reports()
    client = TestClient(api.app)
    previous = client.get("/api/briefing")
    assert previous.status_code == (200 if existing else 404)
    if existing:
        assert previous.json()["content"] == "Previous report"

    guard = Mock(side_effect=AssertionError("Gemini setup during retrieval"))
    monkeypatch.setattr(ArxivSummarizer, "_initialize_gemini", guard)
    for index, (query, paper) in enumerate([
        ("cat:cs.RO", result("2501.00001v2", "Robots")),
        ("cat:cs.AI", result("2501.00002v1", "Planning")),
        ("cat:cs.CV", None),
    ]):
        results.return_value = iter([paper] if paper else [])
        expected = [{
            "entry_id": paper.entry_id, "title": paper.title,
            "published": "2025-01-01 00:00:00+00:00", "url": paper.entry_id,
            "abstract": "Abstract", "query": query.lower(), "id": paper.entry_id,
        }] if paper else []
        limit = index + 1
        if via_api:
            response = client.post("/api/search", params={"query": query, "max_results": limit})
            assert response.status_code == 200
            assert response.json() == {"status": "success", "count": len(expected), "papers": expected}
        else:
            reader = ArxivSummarizer(query=query, max_results=limit)
            assert reader.fetch_raw_data(force_pull=index == 0) == expected
            assert reader.client is reader.briefing_file is None
        search, = results.call_args.args
        assert search.query == query and search.max_results == limit
        assert search.sort_by == arxiv.SortCriterion.SubmittedDate
        assert search.sort_order == arxiv.SortOrder.Descending
        latest = max(Path(config.RAW_DATA_DIR).glob("*_raw.json"))
        assert json.loads(latest.read_text()) == expected
        assert reports() == before
        assert client.get("/api/briefing").json() == previous.json()

    raw = {p: p.read_bytes() for p in Path(config.RAW_DATA_DIR).iterdir()}
    results.side_effect = RuntimeError("arXiv unavailable")
    if via_api:
        response = client.post("/api/search")
        assert response.status_code == 500
        assert response.json() == {"detail": "arXiv unavailable"}
    else:
        with pytest.raises(RuntimeError, match="arXiv unavailable"):
            ArxivSummarizer().fetch_raw_data()
    assert results.call_count == 4
    assert {p: p.read_bytes() for p in Path(config.RAW_DATA_DIR).iterdir()} == raw
    assert reports() == before
    assert client.get("/api/briefing").json() == previous.json()
    assert not api.summarizer_cache
    guard.assert_not_called()


def test_missing_key_before_model_work(results):
    results.return_value = [result("2501.00001v2", "Robots")]
    reader = ArxivSummarizer(use_caching=True)
    papers = reader.fetch_raw_data()
    for operation, argument in [
        (reader.summarize_selected_papers, papers),
        (reader.gemini_summarize, "Abstract"),
        (reader.gemini_summarize_from_pdf, papers[0]),
        (reader.analyze_multiple_papers, papers),
        (reader.gemini_summarize_with_url_context, papers[0]["url"]),
        (reader.create_cached_context, "Abstract"),
    ]:
        with pytest.raises(ValueError, match="GEMINI_API_KEY"):
            operation(argument)
    assert "summary" not in papers[0]
    assert not reports()


def test_selected_summary_after_retrieval(results, monkeypatch):
    results.return_value = [result("2501.00001v2", "Robots")]
    reader = ArxivSummarizer(model="gemini-2.5-pro")
    papers = reader.fetch_raw_data()
    factory = Mock()
    generate = factory.return_value.models.generate_content
    generate.side_effect = [SimpleNamespace(text="Paper finding"), SimpleNamespace(text="Synthesis")]
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fixture")
    monkeypatch.setattr("google.genai.Client", factory)
    summaries = reader.summarize_selected_papers(papers)
    factory.assert_called_once_with(api_key="fixture")
    assert generate.call_count == 2
    assert all(c.kwargs["model"] == reader.model for c in generate.call_args_list)
    assert summaries[0]["summary"] == "Paper finding"
    saved, = Path(config.SUMMARY_DIR).glob("*_summary.json")
    assert json.loads(saved.read_text()) == summaries
    report, = Path(config.BRIEFING_DIR).glob("*_briefing.md")
    assert report == reader.briefing_file
    text = report.read_text()
    assert text.count("# ArXiv Research Briefing:") == 1
    assert "Robots" in text and "Paper finding" in text and "Synthesis" in text


@pytest.fixture
def rejected_model(monkeypatch):
    factory = Mock()
    generate = factory.return_value.models.generate_content
    generate.side_effect = ValueError("400 INVALID_ARGUMENT: API key not valid")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fixture")
    monkeypatch.setattr("google.genai.Client", factory)
    return generate


@pytest.mark.parametrize("mode", ["selected", "all", "structured", "url", "api"])
def test_rejected_credentials_leave_reports_unchanged(mode, results, rejected_model):
    results.return_value = [result("2501.00001v2", "Robots")]
    Path(config.BRIEFING_DIR).mkdir(parents=True)
    Path(config.BRIEFING_DIR, "2000-01-01_000000_briefing.md").write_text("Prior report")
    Path(config.SUMMARY_DIR).mkdir(parents=True)
    Path(config.SUMMARY_DIR, "2000-01-01_000000_summary.json").write_text("[]")
    before = reports()
    reader = ArxivSummarizer()
    if mode == "api":
        response = TestClient(api.app).post("/api/summarize", params={"force_pull": True})
        assert response.status_code == 500
        assert "Gemini" in response.json()["detail"]
        assert "INVALID_ARGUMENT" not in response.text
    else:
        with pytest.raises(RuntimeError, match="Gemini"):
            if mode == "selected":
                papers = reader.fetch_raw_data()
                reader.summarize_selected_papers(papers)
            elif mode == "url":
                reader.gemini_summarize_with_url_context("2501.00001v2")
            elif mode == "all":
                reader.summarize_papers(force_pull=True)
            else:
                reader.gemini_summarize("Abstract", use_structured_output=True)
        if mode == "selected":
            assert "summary" not in papers[0]
    rejected_model.assert_called_once()
    assert reports() == before


def test_rejected_synthesis_preserves_valid_summary(results, rejected_model):
    results.return_value = [result("2501.00001v2", "Robots")]
    rejected_model.side_effect = [SimpleNamespace(text="Valid finding"), rejected_model.side_effect]
    reader = ArxivSummarizer()
    with pytest.raises(RuntimeError, match="Gemini"):
        reader.summarize_selected_papers(reader.fetch_raw_data())
    saved, = Path(config.SUMMARY_DIR).glob("*_summary.json")
    assert json.loads(saved.read_text())[0]["summary"] == "Valid finding"
    report = reader.briefing_file.read_text()
    assert "Valid finding" in report and "## Executive Summary" not in report
    assert "INVALID_ARGUMENT" not in report

    # Retry just the synthesis on the same report with a successful SDK response.
    rejected_model.side_effect = None
    rejected_model.return_value = SimpleNamespace(parsed={"common_themes": ["Robotics"]})
    reader.generate_final_briefing(use_structured_output=True)
    structured = json.loads(reader.briefing_file.with_suffix(".json").read_text())
    assert structured["common_themes"] == ["Robotics"]
    assert reader.briefing_file.read_text().startswith(report)
    assert "Robotics" in reader.briefing_file.read_text()


@pytest.mark.parametrize("via_api", [False, True])
def test_enriched_observations(results, via_api, monkeypatch):
    from arxiv_paper_pulse.paper_identity import analyze_papers

    first = result("2501.12345v2", "Robots")
    first.authors = [SimpleNamespace(name=n) for n in ("Zoë", "林")]
    first.categories = ["cs.RO", "cs.AI"]
    first.primary_category = "cs.RO"
    first.updated = datetime.fromisoformat("2025-01-02T03:00:00+03:00")
    first.pdf_url = "http://arxiv.org/pdf/2501.12345v2"
    first.doi, first.journal_ref, first.comment = "10.1/test", "J", "5 pp."
    second = result("quant-ph/0201082", "Old")
    results.return_value = [first, first, second]
    reader = ArxivSummarizer(query="cat:cs.RO", max_results=3)
    raw = Path(config.RAW_DATA_DIR)
    raw.mkdir(parents=True, exist_ok=True)
    prior = raw / "2025-01-01_000000_raw.json"
    prior.write_text("[]")
    monkeypatch.setattr(ArxivSummarizer, "_create_file_path", lambda *args: prior)
    Path(config.BRIEFING_DIR).mkdir(parents=True, exist_ok=True)
    (Path(config.BRIEFING_DIR) / "prior.md").write_text("prior")
    before = reports()
    if via_api:
        response = TestClient(api.app).post("/api/search", params={
            "query": reader.query, "max_results": 3, "schema_version": 2})
        assert response.status_code == 200
        papers = response.json()["papers"]
        assert response.json() == {"count": 3, "status": "success", "papers": papers}
    else:
        papers = reader.fetch_raw_data(force_pull=False, schema_version=2)
    assert results.call_count == 1
    assert results.call_args.args[0].max_results == 3
    assert len(papers) == 3 and papers[0] == papers[1]
    stamp = papers[0]["retrieved_at"]
    assert datetime.fromisoformat(stamp).tzinfo == timezone.utc
    assert papers[0] == dict(
        schema_version=2, source="arxiv", arxiv_id="2501.12345", paper_id="arxiv:2501.12345",
        version=2, version_id="arxiv:2501.12345v2", authors=["Zoë", "林"],
        primary_category="cs.RO", categories=first.categories, updated="2025-01-02T00:00:00+00:00",
        pdf_url=first.pdf_url, canonical_url="https://arxiv.org/abs/2501.12345v2",
        doi=first.doi, journal_ref="J", comment="5 pp.", retrieved_at=stamp,
        id=first.entry_id, entry_id=first.entry_id, url=first.entry_id, title="Robots",
        abstract="Abstract", published=str(first.published), query="cat:cs.ro")
    last = papers[-1]
    assert last["authors"] == last["categories"] == []
    assert last["paper_id"] == "arxiv:quant-ph/0201082"
    assert all(last[k] is None for k in ("version", "version_id", "doi", "comment",
                                        "updated", "primary_category", "journal_ref", "pdf_url"))
    assert len(analyze_papers(papers)["papers"]) == 2
    assert reports() == before and prior.read_text() == "[]"
    saved, = set(raw.glob("*_raw.json")) - {prior}
    assert json.loads(saved.read_text()) == papers


def test_invalid_schema_before_fetch(results):
    for value in [True, 0, 3, "2", None, 2.0]:
        with pytest.raises(ValueError, match="schema_version"):
            ArxivSummarizer().fetch_raw_data(schema_version=value)
    for value in ("0", "3", "bad", "2.0"):
        assert TestClient(api.app).post("/api/search", params={"schema_version": value}).status_code == 422
    results.assert_not_called()


def test_v2_revisions_keep_distinct_model_keys(results):
    results.return_value = [result("2501.12345v1", "A"), result("2501.12345v2", "A")]
    reader = ArxivSummarizer()
    a, b = reader.fetch_raw_data(schema_version=2)
    assert a["paper_id"] == b["paper_id"]
    assert reader._get_cache_key(a) != reader._get_cache_key(b)


@pytest.mark.parametrize("via_api", [False, True])
def test_enriched_empty_then_failure(via_api, results):
    results.side_effect = [[], RuntimeError("arXiv unavailable")]
    reader = ArxivSummarizer()
    client = TestClient(api.app)
    Path(config.SUMMARY_DIR).mkdir(parents=True)
    (Path(config.SUMMARY_DIR) / "prior.json").write_text("[]")
    before = reports()
    if via_api:
        response = client.post("/api/search?schema_version=2")
        assert response.status_code == 200
        assert response.json() == {"status": "success", "count": 0, "papers": []}
        error = client.post("/api/search?schema_version=2")
        assert error.status_code == 500 and error.json() == {"detail": "arXiv unavailable"}
    else:
        assert reader.fetch_raw_data(schema_version=2) == []
        with pytest.raises(RuntimeError, match="arXiv unavailable"):
            reader.fetch_raw_data(schema_version=2)
    raw, = Path(config.RAW_DATA_DIR).glob("*_raw.json")
    assert json.loads(raw.read_text()) == []
    assert reports() == before and not api.summarizer_cache


def test_enriched_identifier_disagreement(results):
    from arxiv_paper_pulse.paper_identity import analyze_papers

    paper = result("2501.12345v2", "Robots")
    paper.pdf_url = "https://arxiv.org/pdf/2501.12345v1"
    results.return_value = [paper]
    rows = ArxivSummarizer().fetch_raw_data(schema_version=2)
    assert rows[0]["pdf_url"] == paper.pdf_url and rows[0]["id"] == paper.entry_id
    assert rows[0]["paper_id"] is rows[0]["version_id"] is rows[0]["canonical_url"] is None
    obs, = analyze_papers(rows)["observations"]
    assert obs["classification"] == "unresolved_identity"
    assert "Contradictory" in obs["reason"]


def test_enriched_summaries_preserve_both_versions(results, monkeypatch):
    results.return_value = [result("2501.12345v1", "A"), result("2501.12345v2", "A")]
    reader = ArxivSummarizer()
    rows = reader.fetch_raw_data(schema_version=2)
    factory = Mock()
    factory.return_value.models.generate_content.side_effect = [
        SimpleNamespace(text=s) for s in ("First finding", "Second finding", "Synthesis")]
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fixture")
    monkeypatch.setattr("google.genai.Client", factory)
    reader.summarize_selected_papers(rows)
    raw, = Path(config.RAW_DATA_DIR).glob("*_raw.json")
    assert all("summary" not in row for row in json.loads(raw.read_text()))
    saved, = Path(config.SUMMARY_DIR).glob("*_summary.json")
    assert [(row["version_id"], row["summary"]) for row in json.loads(saved.read_text())] == [
        ("arxiv:2501.12345v1", "First finding"), ("arxiv:2501.12345v2", "Second finding")]
