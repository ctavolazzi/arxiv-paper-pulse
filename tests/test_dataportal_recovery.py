"""Offline, file-backed recovery and visibility checks."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import httpx
import pytest

from arxiv_paper_pulse import config, dataportal as portal
from arxiv_paper_pulse.api import app
from arxiv_paper_pulse.paper_identity import analyze_papers


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config, "DATAPORTAL_DATA_DIR", str(tmp_path / "storage"))
    monkeypatch.setattr(config, "DATAPORTAL_DB_PATH", str(tmp_path / "live.db"))
    for dataset, setting in zip(
        ("arxiv_raw", "arxiv_summaries", "beehiiv_articles", "generated_articles"),
        ("RAW_DATA_DIR", "SUMMARY_DIR", "BEEHIIV_DATA_DIR", "ARTICLE_OUTPUT_DIR"),
    ):
        path = tmp_path / dataset
        path.mkdir()
        monkeypatch.setattr(config, setting, str(path))
        monkeypatch.setitem(portal.DATASETS[dataset], "path", str(path))
    assert all(Path(d["path"]).resolve().is_relative_to(tmp_path) for d in portal.DATASETS.values())
    assert Path(config.DATAPORTAL_DB_PATH).resolve().parent == tmp_path
    yield tmp_path / "arxiv_raw" / "first.json"
    assert all(p.resolve().is_relative_to(tmp_path) for p in tmp_path.rglob("*"))


A = {"id": "2501.12345v1", "title": "A", "query": "one", "categories": ["cs.AI"]}
THREE = [A, {"id": "b"}, {"title": "unresolved"}]


def write(path, items):
    path.write_text(json.dumps(items), encoding="utf-8")


def state(path=None):
    with closing(sqlite3.connect(Path(path or config.DATAPORTAL_DB_PATH).as_uri() + "?mode=ro",
                                 uri=True)) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
        return (conn.execute("SELECT * FROM records ORDER BY id").fetchall(),
                conn.execute("SELECT * FROM record_labels ORDER BY 1,2,3").fetchall())


def visible(**filters):
    first = portal.fetch_data(page_size=1, **filters)
    pages = [first] + [portal.fetch_data(page_number=i, page_size=1, **filters)
                       for i in range(2, first["pages"] + 1)]
    ids = {r["id"] for page in pages for r in page["data"]}
    assert len(ids) == first["total"]
    return ids


def check(count):
    records, labels = state()
    ids = visible()
    assert (len(records), len(labels), len(ids)) == (count, count, count)
    assert {r[0] for r in records} == ids
    assert {(r[0], r[1], r[2]) for r in labels} == {
        (key, "ai_research", "ai_raw_entries") for key in ids
    }


@pytest.mark.parametrize("refresh", [False, True])
def test_truncated(catalog, refresh):
    write(catalog, THREE)
    portal.ingest_all()
    check(3)
    before = state()
    catalog.write_text("[")
    try:
        with pytest.raises(RuntimeError, match="arxiv_raw.*JSON"):
            portal.ingest_all(refresh=refresh)
    finally:
        check(3)
        assert state() == before


def interrupt(*args, **kwargs):
    raise RuntimeError("interrupted")


def test_later_failure(catalog, monkeypatch):
    write(catalog, [A])
    monkeypatch.setitem(portal.HANDLERS, "beehiiv_articles", interrupt)
    with pytest.raises(RuntimeError):
        portal.ingest_all()
    check(1)


def test_interrupted_batch(catalog, monkeypatch):
    write(catalog, [A])
    with monkeypatch.context() as patch:
        patch.setattr(portal, "_upsert_label", interrupt)
        with pytest.raises(RuntimeError):
            portal.ingest_all()
    check(0)
    portal.ingest_all()
    check(1)


@pytest.mark.anyio
@pytest.mark.parametrize("standalone", [True, False])
async def test_visibility(catalog, standalone):
    write(catalog, THREE)
    if standalone:
        with closing(portal.get_connection()) as conn:
            assert portal.ingest_arxiv_raw(conn) == 3
    else:
        assert portal.ingest_all()["arxiv_raw"] == 3
    check(3)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://test") as client:
        response = await client.get("/api/v1/dataportal/data")
        assert response.status_code == 200
        assert {row["id"] for row in response.json()["data"]} == visible()


def test_seed_after_standalone(catalog):
    write(catalog, [A])
    with closing(portal.get_connection()) as conn:
        portal.ingest_arxiv_raw(conn)
        portal.seed_default_taxonomy(conn)
    check(1)


@pytest.mark.parametrize("bad", [None, {}, {"entries": {}}, [A, 4], [{}], [{"unknown": "x"}],
                                 [{"id": "a", "title": ["bad"]}]])
def test_bad_replacement_blocks_whole_batch(catalog, bad):
    write(catalog, THREE)
    portal.ingest_all()
    before = state()
    write(catalog.with_name("another.json"), [A])
    write(catalog, bad)
    with pytest.raises(portal.IngestionError, match="arxiv_raw.*source 1"):
        portal.ingest_all(refresh=True)
    assert state() == before


def test_optional_empty_unreadable(catalog, monkeypatch):
    write(catalog, {"entries": THREE})
    portal.ingest_all()
    before = state()
    write(catalog, [])
    assert portal.ingest_all(refresh=True)["arxiv_raw"] == 0
    assert state() == before
    with monkeypatch.context() as patch:
        def denied(*args, **kwargs):
            raise PermissionError("private")

        patch.setattr(Path, "read_text", denied)
        with pytest.raises(portal.IngestionError, match="unreadable file"):
            portal.ingest_all()
    assert state() == before
    catalog.unlink()
    catalog.parent.rmdir()
    assert portal.ingest_all(refresh=True)["arxiv_raw"] == 0
    assert state() == before


def test_replay_and_recovery(catalog, monkeypatch):
    write(catalog, [A])
    portal.ingest_all()
    first = state()
    second = catalog.with_name("second.json")
    write(second, [dict(A, query="two"), dict(A, id="2501.12345v2")])
    assert portal.ingest_all(refresh=True)["arxiv_raw"] == 3
    backups = Path(config.DATAPORTAL_DATA_DIR) / "backups"
    backup, = backups.iterdir()
    assert state(backup) == first
    expected = state()
    assert first[0][0] in expected[0]
    assert portal.ingest_all()["arxiv_raw"] == 3
    assert state() == expected
    copy = catalog.parents[1] / "backup.db"
    restored = copy.with_name("restored.db")
    portal.copy_catalog(config.DATAPORTAL_DB_PATH, copy)
    portal.copy_catalog(copy, restored)
    assert state(copy) == state(restored) == expected
    with monkeypatch.context() as patch:
        patch.setattr(config, "DATAPORTAL_DB_PATH", str(restored))
        check(3)
        rows = portal.fetch_data()["data"]
        original, = [r for r in rows if r["source_path"] == str(catalog)]
        assert original["metadata"]["raw"] == A
        later = [r["metadata"]["raw"] for r in rows if r["source_path"] == str(second)]
        view = analyze_papers(later, source=second, history=[(catalog, [original["metadata"]["raw"]])])
        assert [len(view[k]) for k in ("observations", "papers", "revisions")] == [3, 1, 2]
    write(catalog, [dict(A, title="changed")])
    for refresh in (False, True):
        with pytest.raises(portal.IngestionError, match="conflict"):
            portal.ingest_all(refresh=refresh)
        assert state() == expected


@pytest.mark.parametrize("failure", ["backup", "verify"])
def test_backup_failure_before_any_mutation(catalog, monkeypatch, failure):
    write(catalog, [A])
    portal.ingest_all()
    live = Path(config.DATAPORTAL_DB_PATH)
    before = live.read_bytes()
    write(catalog, THREE)
    monkeypatch.setattr(portal, "copy_catalog" if failure == "backup" else "_verify_copy", interrupt)
    with pytest.raises(portal.IngestionError, match="backup"):
        portal.ingest_all(refresh=True)
    assert live.read_bytes() == before
    assert not list(Path(config.DATAPORTAL_DATA_DIR).rglob("*.db"))
    check(1)


def test_refuse_unsafe_and_incomplete_copies(catalog):
    live = Path(config.DATAPORTAL_DB_PATH)
    target = live.with_name("target.db")
    with pytest.raises(FileNotFoundError):
        portal.copy_catalog(live, target)
    assert not live.exists() and not target.exists()
    write(catalog, THREE)
    portal.ingest_all()
    before = state()
    with pytest.raises(FileExistsError):
        portal.copy_catalog(live, live)
    with pytest.raises(ValueError):
        portal.copy_catalog(live, catalog.with_name("bad.db"))
    damaged = live.with_name("bad.db")
    damaged.write_bytes(b"not sqlite")
    with pytest.raises(sqlite3.DatabaseError):
        portal.copy_catalog(damaged, target)
    assert not target.exists()
    damaged.unlink()
    portal.copy_catalog(live, damaged)
    with closing(sqlite3.connect(damaged)) as conn, conn:
        conn.execute("DELETE FROM record_labels")
    with pytest.raises(portal.IngestionError, match="labels"):
        portal.copy_catalog(damaged, target)
    assert not target.exists()
    with closing(sqlite3.connect(damaged)) as conn, conn:
        conn.execute("DROP TABLE locations")
    with pytest.raises(portal.IngestionError, match="schema"):
        portal.copy_catalog(damaged, target)
    assert not target.exists()
    with pytest.raises(FileExistsError):
        portal.copy_catalog(damaged, live)
    assert state() == before


def test_nested_and_bootstrap_rollback(catalog, monkeypatch):
    write(catalog, [A])
    with closing(portal.get_connection()) as conn:
        with monkeypatch.context() as patch:
            patch.setattr(portal, "_upsert_indicator", interrupt)
            with pytest.raises(RuntimeError):
                portal.seed_default_taxonomy(conn)
        for table in ("datasets", "topics", "locations", "indicators"):
            assert not conn.execute(f"SELECT * FROM {table}").fetchall()
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("BEGIN")
        with pytest.raises(portal.IngestionError, match="Foreign keys"):
            portal.ingest_arxiv_raw(conn)
        assert conn.in_transaction
        conn.rollback()
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("BEGIN")
        portal.ingest_arxiv_raw(conn)
        portal.auto_label_records(conn)
        with pytest.raises(portal.IngestionError, match="idle"):
            portal.ingest_arxiv_raw(conn, refresh=True)
        assert conn.in_transaction
        assert conn.execute("SELECT count(*) FROM records").fetchone()[0] == 1
        conn.rollback()
    check(0)


def test_missing_label_rolls_back_then_retries(catalog, monkeypatch):
    write(catalog, [A])
    portal.ingest_all()
    before = state()
    write(catalog.with_name("next.json"), [dict(A, categories=["physics.optics", "cs.AI"])])
    upsert = portal._upsert_label

    def skip_physics(conn, key, topic, *args):
        if topic != "physics_research":
            upsert(conn, key, topic, *args)

    with monkeypatch.context() as patch:
        patch.setattr(portal, "_upsert_label", skip_physics)
        with pytest.raises(portal.IngestionError, match="missing required"):
            portal.ingest_all()
    assert state() == before
    with closing(portal.get_connection()) as conn:
        assert portal.ingest_arxiv_raw(conn, refresh=True) == 2
    assert len(state()[1]) == 3
    assert len(visible(topic_ids=["physics_research"])) == 1
    assert len(visible(indicator_ids=["ai_raw_entries"], location_ids=["ARXIV"])) == 2


def test_annotations_and_mutable_summary(catalog):
    write(catalog, [A])
    summary = Path(config.SUMMARY_DIR) / "summary.json"
    write(summary, {"papers": [dict(A, summary="first")]})
    portal.ingest_all()
    with closing(portal.get_connection()) as conn, conn:
        conn.execute("UPDATE record_labels SET source='user', confidence=0.3 WHERE indicator_id='ai_raw_entries'")
        conn.execute("""INSERT INTO record_labels SELECT record_id, 'physics_research',
            indicator_id, 0.4, 'user', 'then', 'then' FROM record_labels WHERE source='user'""")
    prior = state()[1]
    write(summary, {"papers": [dict(A, summary="updated", categories=["physics.optics"])]})
    portal.ingest_all(refresh=True)
    records, labels = state()
    assert len(records) == 2 and len(labels) == 3
    assert [r for r in labels if r[4] == "user"] == [r for r in prior if r[4] == "user"]
    row, = portal.fetch_data(indicator_ids=["ai_papers_total"])["data"]
    assert row["summary"] == "updated" and row["topics"] == ["physics_research"]


@pytest.mark.anyio
async def test_http_refresh_and_safe_failure(catalog):
    write(catalog, [A])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://test") as client:
        url = "/api/v1/dataportal/ingest?refresh=true"
        result = await client.post(url)
        assert result.status_code == 200 and result.json()["datasets"]["arxiv_raw"] == 1
        catalog.write_text("[private")
        failure = await client.post(url)
        assert failure.status_code == 500
        assert failure.json()["detail"] == "Ingestion failed: arxiv_raw: source 0: invalid JSON"
        assert (await client.get("/api/v1/dataportal/data")).json()["total"] == 1


def test_generated_article_keeps_id_when_order_changes(catalog):
    folder = Path(config.ARTICLE_OUTPUT_DIR)
    article = folder / "later.md"
    article.write_text("first")
    portal.ingest_all()
    key, = visible()
    (folder / "earlier.md").write_text("second")
    article.write_text("edited")
    portal.ingest_all(refresh=True)
    assert len(visible()) == 2
    row, = [r for r in portal.fetch_data()["data"] if r["id"] == key]
    assert row["metadata"]["size"] == len("edited")


def test_wal_and_foreign_key_failure(catalog):
    write(catalog, [A])
    live = Path(config.DATAPORTAL_DB_PATH)
    destination = live.with_name("wal.db")
    with closing(portal.get_connection()) as conn:
        assert conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        portal.ingest_arxiv_raw(conn)
        portal.copy_catalog(live, destination)
        assert state() == state(destination)
    with closing(sqlite3.connect(destination)) as conn, conn:
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("UPDATE record_labels SET topic_id='orphan'")
    restored = live.with_name("restored.db")
    with pytest.raises(portal.IngestionError, match="foreign key"):
        portal.copy_catalog(destination, restored)
    assert not restored.exists()
    check(1)


def test_interrupted_extension_preserves_history(catalog, monkeypatch):
    write(catalog, [A])
    portal.ingest_all()
    before = state()
    write(catalog.with_name("second.json"), THREE)
    with monkeypatch.context() as patch:
        patch.setattr(portal, "_upsert_label", interrupt)
        with pytest.raises(portal.IngestionError, match="arxiv_raw"):
            portal.ingest_all(refresh=True)
    assert state() == before
    check(1)
    portal.ingest_all()
    check(4)
    assert before[0][0] in state()[0]


def test_reconcile_invisible_legacy_record(catalog):
    write(catalog, [A])
    portal.ingest_all()
    records, _ = state()
    with closing(portal.get_connection()) as conn, conn:
        conn.execute("DELETE FROM record_labels")
    catalog.unlink()
    assert not visible()
    with pytest.raises(portal.IngestionError, match="backup"):
        portal.ingest_all(refresh=True)
    assert portal.ingest_all()["arxiv_raw"] == 0
    check(1)
    assert state()[0] == records


@pytest.mark.parametrize("refresh", [False, True])
@pytest.mark.parametrize("bad", [
    {"title": [], "summary": {}, "published": []},
    {"title": False, "paper_title": "fallback"},
    {"summary": 0, "content": "fallback"},
    {"id": [], "entry_id": "A"},
])
def test_r1_invalid_replacement(catalog, refresh, bad):
    summary = Path(config.SUMMARY_DIR) / "s.json"
    original = dict(id="A", title="Saved title", summary="Original research",
                    published="2025-01-22", categories=["physics.optics"])
    write(summary, [original])
    portal.ingest_all()
    before = state()
    write(summary, [dict(original, **bad)])
    try:
        with pytest.raises(portal.IngestionError, match="arxiv_summaries.*position 0"):
            portal.ingest_all(refresh=refresh)
    finally:
        assert state() == before


def test_r2_busy_commit_retry_on_same_connection(catalog):
    write(catalog, [A])
    portal.ingest_all()
    before = state()
    write(catalog, [A, {"id": "B"}])
    with closing(portal.get_connection()) as writer, closing(portal.get_connection()) as reader:
        assert writer.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete"
        writer.execute("PRAGMA busy_timeout=0")
        reader.execute("BEGIN")
        assert reader.execute("SELECT count(*) FROM records").fetchone()[0] == 1
        with pytest.raises(portal.IngestionError):
            portal.ingest_arxiv_raw(writer)
        idle_after_failure = not writer.in_transaction
        reader.rollback()
        assert writer.execute("SELECT count(*) FROM records").fetchone()[0] == 1
        assert portal.ingest_arxiv_raw(writer) == 2
        idle_after_retry = not writer.in_transaction
    check(2)
    assert idle_after_failure and idle_after_retry
    assert before[0][0] in state()[0] and before[1][0] in state()[1]


@pytest.mark.anyio
@pytest.mark.parametrize("number", ["1e999", "-1e999"])
async def test_r3_nested_overflow_http(catalog, monkeypatch, number):
    write(catalog, [A])
    portal.ingest_all()
    before = state()
    second = catalog.with_name("other.json")
    second.write_text('[{"id":"B","nested":[{"score":' + number + '}]}]')
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://test") as client:
        result = await client.post("/api/v1/dataportal/ingest")
        assert result.status_code == 500
        assert "arxiv_raw" in result.json()["detail"]
        assert state() == before
        second.write_text('[{"id":"B","nested":[{"score":1e30}]}]')
        assert (await client.post("/api/v1/dataportal/ingest")).status_code == 200
        backup = catalog.parents[1] / "saved.db"
        restored = backup.with_name("restored.db")
        portal.copy_catalog(config.DATAPORTAL_DB_PATH, backup)
        portal.copy_catalog(backup, restored)
        monkeypatch.setattr(config, "DATAPORTAL_DB_PATH", str(restored))
        response = await client.get("/api/v1/dataportal/data")
        assert response.status_code == 200
        assert response.json()["total"] == 2
        row, = [r for r in response.json()["data"] if r["external_id"] == "B"]
        assert row["metadata"]["raw"]["nested"] == [{"score": 1e30}]


@pytest.mark.parametrize("damage", ["Infinity", "1e999", "confidence"])
def test_r3_nonfinite_backup(catalog, damage):
    write(catalog, [A])
    portal.ingest_all()
    with closing(portal.get_connection()) as conn, conn:
        if damage == "confidence":
            conn.execute("UPDATE record_labels SET confidence=?", (float("inf"),))
        else:
            conn.execute("UPDATE records SET metadata=replace(metadata, ?, ?)",
                         ('"query": "one"', '"query": "one", "extra": [' + damage + ']'))
    target = catalog.parents[1] / "copy.db"
    with pytest.raises(portal.IngestionError):
        portal.copy_catalog(config.DATAPORTAL_DB_PATH, target)
    assert not target.exists()


@pytest.mark.parametrize("change", [
    {"raw": {}}, {"raw": {"id": "other", "title": "A"}},
    {"raw": {"id": "2501.12345v1"}}, {"source": "beehiiv"},
])
def test_r4_incomplete_evidence(catalog, change):
    write(catalog, [A])
    portal.ingest_all()
    before = state()
    backup = catalog.parents[1] / "saved.db"
    target = backup.with_name("restored.db")
    portal.copy_catalog(config.DATAPORTAL_DB_PATH, backup)
    with closing(sqlite3.connect(backup)) as conn, conn:
        info = json.loads(conn.execute("SELECT metadata FROM records").fetchone()[0])
        info.update(change)
        conn.execute("UPDATE records SET metadata=?", (json.dumps(info),))
    damaged = state(backup)  # Still passes SQLite integrity and foreign key checks.
    with pytest.raises(portal.IngestionError):
        portal.copy_catalog(backup, target)
    assert not target.exists()
    assert state(backup) == damaged and state() == before


@pytest.mark.parametrize("item", [
    {"pdf_url": "https://arxiv.org/pdf/2501.12345v2"},
    {"canonical_url": "https://arxiv.org/abs/2501.12345v2"},
    {"version_id": "arxiv:2501.12345v2"},
])
def test_r5_identity_only_replay(catalog, item):
    write(catalog, [item])
    assert portal.ingest_all()["arxiv_raw"] == 1
    before = state()
    assert portal.ingest_all(refresh=True)["arxiv_raw"] == 1
    assert state() == before
    row, = portal.fetch_data()["data"]
    assert row["metadata"]["raw"] == item
    assert row["id"] == portal._make_record_id("arxiv_raw", None, str(catalog), 0)
    assert list(analyze_papers([item])["revisions"]) == ["arxiv:2501.12345v2"]


@pytest.fixture
def legacy_summary(catalog, monkeypatch):
    # Use the historical DDL and stored key, independent of the current writer.
    dump = Path(__file__).with_name("fixtures") / "portal_legacy_summary.sql"
    db = Path(config.DATAPORTAL_DB_PATH)
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript(dump.read_text(encoding="utf-8"))
    for name, info in portal.DATASETS.items():
        assert Path(name).resolve() == Path(info["path"])
        monkeypatch.setitem(info, "path", name)
    item = dict(id="p1", title="A", summary="plain summary", analysis={"key_findings": ["example"]})
    write(Path(config.SUMMARY_DIR) / "s.json", [item])
    assert portal.fetch_data()["data"][0]["metadata"]["raw"] == item
    return db, item


@pytest.mark.parametrize("refresh", [False, True])
def test_r6_legacy_replay(legacy_summary, refresh):
    db, item = legacy_summary
    before = state(db)
    assert portal.ingest_all(refresh=refresh)["arxiv_summaries"] == 1
    row, = portal.fetch_data()["data"]
    assert row["id"] == before[0][0][0]
    assert row["summary"] == item["summary"]
    assert row["metadata"]["raw"] == item


@pytest.mark.anyio
async def test_r6_legacy_restore(legacy_summary, monkeypatch):
    db, item = legacy_summary
    restored = db.with_name("restored.db")
    portal.copy_catalog(db, restored)
    assert state(restored) == state(db)
    monkeypatch.setattr(config, "DATAPORTAL_DB_PATH", str(restored))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://test") as client:
        response = await client.get("/api/v1/dataportal/data")
        assert response.status_code == 200
        row, = response.json()["data"]
        assert row["metadata"]["raw"] == item


@pytest.mark.parametrize("refresh", [False, True])
@pytest.mark.parametrize("change", [
    None, {"title": None}, {"summary": ""}, {"published": "  "}, {"categories": []},
])
def test_r7_sparse_replacement(catalog, refresh, change):
    original = dict(id="p", title="Paper", summary="Evidence", published="2025-01-01",
                    categories=["physics.optics"])
    file = Path(config.SUMMARY_DIR) / "s.json"
    write(file, [original])
    portal.ingest_all()
    before = state()
    write(file.with_name("earlier.json"), [dict(original, id="other")])
    write(file, [{"id": "p"} if change is None else dict(original, **change)])
    try:
        with pytest.raises(portal.IngestionError, match="arxiv_summaries"):
            portal.ingest_all(refresh=refresh)
    finally:
        assert state() == before


@pytest.mark.parametrize("payload", [
    '[{"id":"p","summary":"Evidence","summary":null}]',
    r'[{"id":"p","summary":"Evidence","extra":{"name":1,"n\u0061me":2}}]',
])
def test_r7_duplicate_keys(catalog, payload):
    file = Path(config.SUMMARY_DIR) / "s.json"
    write(file, [{"id": "p", "summary": "Evidence"}])
    portal.ingest_all()
    before = state()
    file.write_text(payload)
    with pytest.raises(portal.IngestionError, match="duplicate"):
        portal.ingest_all()
    assert state() == before


@pytest.mark.anyio
@pytest.mark.parametrize("extra", [{"query": chr(0xd800)}, {"nested": [{chr(0xdc00): "x"}]}])
async def test_r8_unicode_restore(catalog, extra, monkeypatch):
    write(catalog, [dict(A, query="Δ 🌍")])
    portal.ingest_all()
    db = Path(config.DATAPORTAL_DB_PATH)
    backup = db.with_name("good.db")
    portal.copy_catalog(db, backup)
    damaged = db.with_name("bad.db")
    portal.copy_catalog(backup, damaged)
    with closing(sqlite3.connect(damaged)) as conn, conn:
        info = json.loads(conn.execute("SELECT metadata FROM records").fetchone()[0])
        info["raw"].update(extra)
        conn.execute("UPDATE records SET metadata=?", (json.dumps(info),))
    prior = state(damaged)
    restored = db.with_name("restored.db")
    with pytest.raises(portal.IngestionError):
        portal.copy_catalog(damaged, restored)
    assert not restored.exists() and state(damaged) == prior
    portal.copy_catalog(backup, restored)
    monkeypatch.setattr(config, "DATAPORTAL_DB_PATH", str(restored))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://test") as client:
        response = await client.get("/api/v1/dataportal/data")
        assert response.status_code == 200
        assert response.json()["data"][0]["metadata"]["raw"]["query"] == "Δ 🌍"


@pytest.mark.parametrize("key", ["broken", "A" * 64, "z" * 64, "0" * 63, "a" * 65])
def test_r9_invalid_observation_key(catalog, key):
    write(catalog, [A])
    portal.ingest_all()
    db = Path(config.DATAPORTAL_DB_PATH)
    backup = db.with_name("copy.db")
    portal.copy_catalog(db, backup)
    with closing(sqlite3.connect(backup)) as conn, conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("BEGIN")
        conn.execute("PRAGMA defer_foreign_keys=ON")
        conn.execute("UPDATE records SET id=?", (key,))
        conn.execute("UPDATE record_labels SET record_id=?", (key,))
    prior = state(backup)
    target = db.with_name("restored.db")
    with pytest.raises(portal.IngestionError):
        portal.copy_catalog(backup, target)
    assert not target.exists() and state(backup) == prior
    check(1)


def test_r7_feed_alias_edits_and_empty_wrapper(catalog):
    file = Path(config.BEEHIIV_DATA_DIR) / "feed.json"
    file.write_text(json.dumps({"articles": [{"id": "f", "title": "News", "summary": "Original"}]}))
    portal.ingest_all()
    before = state()
    write(file, [{"id": "f", "title": "Lost summary"}])
    with pytest.raises(portal.IngestionError):
        portal.ingest_all()
    assert state() == before
    write(file, [{"id": "f", "title": "Updated", "content": "New"}])
    portal.ingest_all(refresh=True)
    row, = portal.fetch_data()["data"]
    assert row["id"] == before[0][0][0]
    assert row["summary"] == "New"
