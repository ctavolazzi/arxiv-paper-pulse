"""Exercise legacy GUI crawls synchronously without a display or network."""
from unittest.mock import Mock, call

import pytest

from arxiv_paper_pulse import config, gui


@pytest.mark.parametrize("button", [False, True], ids=["direct", "button"])
def test_crawl_retries_unfinished_papers(button, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config, "GEMINI_API_KEY", None)
    monkeypatch.setattr(gui, "pulled_article_ids", set())
    monkeypatch.setattr(gui, "messagebox", Mock())
    monkeypatch.setattr(gui, "threading", Mock(Thread=lambda target: Mock(start=target)))
    papers = [dict(id=name, title=name, abstract=name) for name in ("A", "B", "B", "C")]
    monkeypatch.setattr(gui.ArxivSummarizer, "fetch_raw_data", lambda self, **kw: papers)
    status = Mock()
    if button:
        tk = Mock()
        monkeypatch.setattr(gui, "tk", tk)
        monkeypatch.setattr(gui, "scrolledtext", Mock())
        monkeypatch.setattr(gui, "get_installed_ollama_models", lambda: ["model"])
        _, query, limit, _, status, _, days = gui.create_gui()
        query.get.return_value = "cat:cs.RO"
        limit.get.return_value = "4"
        days.get.return_value = "0"
        crawl = tk.Button.call_args.kwargs["command"]
    else:
        def crawl():
            gui.run_crawl("cat:cs.RO", 4, "model", 0, Mock(), status)

    crawl()
    assert "GEMINI_API_KEY" in gui.messagebox.showerror.call_args.args[1]
    assert not gui.pulled_article_ids

    summarize = Mock(side_effect=["First", RuntimeError("Failed"), "Second", "Third"])
    monkeypatch.setattr(gui.ArxivSummarizer, "ollama_summarize", summarize)
    crawl()
    assert gui.pulled_article_ids == {"A"}
    crawl()
    assert summarize.call_args_list == [call("A"), call("B"), call("B"), call("C")]
    assert gui.pulled_article_ids == {"A", "B", "C"}
    status.config.assert_called_with(text="Crawl complete.")


@pytest.mark.parametrize("timestamp", ["2025-01-01T00:00:00Z", "2025-01-01T00:00:00",
                                        "2025-01-01T03:00:00+03:00"])
def test_gui_update_dates(timestamp):
    from datetime import datetime, timezone
    assert gui._updated_utc(timestamp) == datetime(2025, 1, 1, tzinfo=timezone.utc)
