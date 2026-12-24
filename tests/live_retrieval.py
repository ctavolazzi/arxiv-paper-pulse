"""Opt-in smoke check. Run as a script from an editable installation."""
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
        from arxiv_paper_pulse import ArxivSummarizer
        reader = ArxivSummarizer(query="cat:cs.RO", max_results=1)
        papers = reader.fetch_raw_data(force_pull=True)

        from arxiv_paper_pulse import config

        assert not config.GEMINI_API_KEY and "google.genai" not in sys.modules
        assert reader.client is None and reader.briefing_file is None
        assert len(papers) == 1
        paper = papers[0]
        assert paper["query"] == "cat:cs.ro" and paper["abstract"].strip()
        assert paper["entry_id"] == paper["id"] == paper["url"]
        version = paper["entry_id"].rsplit("/", 1)[-1]
        assert re.fullmatch(r"\d{4}\.\d{4,5}v\d+", version)
        raw, = Path(config.RAW_DATA_DIR).glob("*_raw.json")
        assert json.loads(raw.read_text()) == papers
        assert [p for p in Path(".").rglob("*") if p.is_file()] == [raw]
        print(datetime.now(timezone.utc).isoformat(), reader.query, len(papers))
        print(paper["title"], f"https://arxiv.org/abs/{version}")
        print("Raw JSON matched. No other files or Gemini imports.")


if __name__ == "__main__":
    main()
