import json
from pathlib import Path

import pytest
import httpx

from arxiv_paper_pulse import config, dataportal
from arxiv_paper_pulse.api import app


@pytest.fixture
def dataportal_env(tmp_path, monkeypatch):
    summaries_dir = tmp_path / "summaries"
    raw_dir = tmp_path / "raw"
    beehiiv_dir = tmp_path / "beehiiv"
    articles_dir = tmp_path / "articles"
    dataportal_dir = tmp_path / "dataportal"

    for directory in (summaries_dir, raw_dir, beehiiv_dir, articles_dir, dataportal_dir):
        directory.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(config, "SUMMARY_DIR", str(summaries_dir))
    monkeypatch.setattr(config, "RAW_DATA_DIR", str(raw_dir))
    monkeypatch.setattr(config, "BEEHIIV_DATA_DIR", str(beehiiv_dir))
    monkeypatch.setattr(config, "ARTICLE_OUTPUT_DIR", str(articles_dir))
    monkeypatch.setattr(config, "DATAPORTAL_DATA_DIR", str(dataportal_dir))
    monkeypatch.setattr(
        config,
        "DATAPORTAL_DB_PATH",
        str(dataportal_dir / "dataportal.db"),
    )

    dataportal.DATASETS["arxiv_summaries"]["path"] = str(summaries_dir)
    dataportal.DATASETS["arxiv_raw"]["path"] = str(raw_dir)
    dataportal.DATASETS["beehiiv_articles"]["path"] = str(beehiiv_dir)
    dataportal.DATASETS["generated_articles"]["path"] = str(articles_dir)

    summary_payload = [
        {
            "id": "test-001",
            "title": "AI Paper",
            "summary": "Summary of AI research.",
            "published": "2025-01-05T00:00:00Z",
            "categories": ["cs.AI"],
        }
    ]
    (summaries_dir / "sample_summary.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False),
        encoding="utf-8",
    )

    raw_payload = [
        {
            "id": "raw-001",
            "title": "Raw AI Paper",
            "summary": "Raw data entry.",
            "published": "2025-01-04T00:00:00Z",
            "categories": ["cs.LG"],
        }
    ]
    (raw_dir / "sample_raw.json").write_text(
        json.dumps(raw_payload, ensure_ascii=False),
        encoding="utf-8",
    )

    beehiiv_payload = {
        "title": "Newsletter Feed",
        "articles": [
            {
                "id": "newsletter-001",
                "title": "Weekly Update",
                "summary": "Newsletter summary.",
                "published": "2025-01-03T00:00:00Z",
            }
        ],
    }
    (beehiiv_dir / "feed.json").write_text(
        json.dumps(beehiiv_payload, ensure_ascii=False),
        encoding="utf-8",
    )

    (articles_dir / "generated.md").write_text(
        "# Generated Article\n\nContent created by dataportal tests.",
        encoding="utf-8",
    )

    return {
        "summaries": summaries_dir,
        "raw": raw_dir,
        "beehiiv": beehiiv_dir,
        "articles": articles_dir,
        "dataportal": dataportal_dir,
    }


def test_ingest_and_summary(dataportal_env):
    counts = dataportal.ingest_all(refresh=True)
    assert counts["arxiv_summaries"] == 1
    assert counts["arxiv_raw"] == 1
    assert counts["beehiiv_articles"] == 1
    assert counts["generated_articles"] == 1

    summary = dataportal.summarize_dataportal()
    assert summary["indicator_summary"], "Indicator summary should not be empty."
    total_records = sum(item["records"] for item in summary["indicator_summary"])
    assert total_records >= 4


@pytest.mark.anyio
async def test_dataportal_api_endpoints(dataportal_env):
    dataportal.ingest_all(refresh=True)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        topics_response = await client.get("/api/v1/dataportal/topics")
        assert topics_response.status_code == 200
        assert topics_response.json()["data"]

        data_response = await client.get(
            "/api/v1/dataportal/data", params={"pageSize": 10}
        )
        assert data_response.status_code == 200
        body = data_response.json()
        assert body["data"], "Data endpoint should return records."
        assert body["pageNumber"] == 1

        summary_response = await client.get("/api/v1/dataportal/analytics/summary")
        assert summary_response.status_code == 200
        assert summary_response.json()["indicator_summary"]



def test_mixed_schema_observations(dataportal_env):
    from arxiv_paper_pulse.paper_identity import analyze_papers

    raw = dataportal_env["raw"]
    url = "http://arxiv.org/abs/2501.12345v2"
    old = dict(id=url, url=url, entry_id=url, query="one", title="A",
               published="2025-01-01", abstract="Research")
    new = dict(old, schema_version=2, source="arxiv", query="two", arxiv_id="2501.12345",
               paper_id="arxiv:2501.12345", version=2, version_id="arxiv:2501.12345v2")
    (raw / "sample_raw.json").write_text(json.dumps([old]))
    (raw / "second_raw.json").write_text(json.dumps([new, new]))
    assert dataportal.ingest_all(refresh=True)["arxiv_raw"] == 3
    with dataportal.get_connection() as conn:
        assert conn.execute("SELECT count(*) FROM records WHERE dataset_id='arxiv_raw'").fetchone()[0] == 3
    view = analyze_papers([new, new], source="second_raw.json", history=[("sample_raw.json", [old])])
    assert len(view["papers"]) == len(view["revisions"]) == 1
    assert len(view["observations"]) == 3
