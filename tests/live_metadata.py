"""Opt-in live check for schema 2. Run once from an editable installation."""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    assert not {"GEMINI_API_KEY", "GOOGLE_API_KEY"} & os.environ.keys()
    assert os.environ.get("PYTHON_DOTENV_DISABLED") == "1"
    with TemporaryDirectory() as directory:
        os.chdir(directory)
        from arxiv_paper_pulse import ArxivSummarizer, config
        from arxiv_paper_pulse.paper_identity import analyze_papers, parse_arxiv_id

        reader = ArxivSummarizer(query="cat:cs.RO", max_results=3)
        start = datetime.now(timezone.utc)
        papers = reader.fetch_raw_data(schema_version=2)
        end = datetime.now(timezone.utc)
        assert 1 <= len(papers) <= 3
        assert not config.GEMINI_API_KEY and "google.genai" not in sys.modules
        assert reader.client is reader.briefing_file is None
        raw, = Path(config.RAW_DATA_DIR).glob("*_raw.json")
        assert json.loads(raw.read_text()) == papers
        assert [p for p in Path(".").rglob("*") if p.is_file()] == [raw]
        assert len(analyze_papers(papers)["observations"]) == len(papers)
        for paper in papers:
            assert paper["schema_version"] == 2 and paper["source"] == "arxiv"
            assert paper["title"].strip() and paper["abstract"].strip()
            assert paper["query"] == "cat:cs.ro" and paper["published"]
            assert paper["authors"] and all(name.strip() for name in paper["authors"])
            assert paper["primary_category"] in paper["categories"]
            assert "cs.RO" in paper["categories"]
            assert paper["entry_id"] == paper["id"] == paper["url"]
            match = re.fullmatch(r"https?://arxiv\.org/abs/([0-9]{4}\.[0-9]{5})v([1-9][0-9]*)",
                                 paper["entry_id"])
            assert match, paper["entry_id"]
            base, version = match.groups()
            assert paper["arxiv_id"] == base and paper["version"] == int(version)
            assert paper["paper_id"] == f"arxiv:{base}"
            assert paper["version_id"] == f"arxiv:{base}v{version}"
            assert paper["canonical_url"] == f"https://arxiv.org/abs/{base}v{version}"
            if paper["pdf_url"]:
                assert parse_arxiv_id(paper["pdf_url"]) in [(base, None), (base, int(version))]
            for field in ("updated", "retrieved_at"):
                assert datetime.fromisoformat(paper[field]).tzinfo == timezone.utc
            assert start <= datetime.fromisoformat(paper["retrieved_at"]) <= end
            print(paper["retrieved_at"], paper["canonical_url"], paper["title"])
        print(len(papers), "records matched raw JSON. No other files or Gemini imports.")


if __name__ == "__main__":
    main()
