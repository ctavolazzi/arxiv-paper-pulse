import csv
import io
import xml.etree.ElementTree as ET
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse, Response
from pathlib import Path
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor
import threading
import time
from .core import ArxivSummarizer
from . import config
from .utils import get_total_available
from .chat import PaperChatSession
from .batch_processor import BatchPaperProcessor
from .embeddings import PaperEmbeddings
from .image_generator import ImageGenerator
from .self_playing_game import SelfDesigningGame
from .article_generator import generate_article
from .beehiiv_reader import BeehiivReader, get_stored_articles
from pydantic import BaseModel
from typing import List, Literal, Optional
from .dataportal import (
    IngestionError,
    ingest_all,
    fetch_topics,
    fetch_indicators,
    fetch_locations,
    fetch_sources,
    fetch_data,
    summarize_dataportal,
)

app = FastAPI(title="ArXiv Paper Pulse API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

# Global summarizer instance (will be initialized per request with parameters)
summarizer_cache = {}

# Beehiiv polling state
_beehiiv_polling_active = False
_beehiiv_polling_thread = None


def _parse_code_list(value):
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        aggregate = []
        for item in value:
            aggregate.extend(_parse_code_list(item) or [])
        return aggregate or None
    text = str(value).strip()
    if not text or text.lower() == "all":
        return None
    return [part.strip() for part in text.split(",") if part.strip()]


def _build_page_link(request: Request, page_number: int) -> str:
    params = dict(request.query_params)
    params["pageNumber"] = str(page_number)
    return str(request.url.replace_query_params(**params))


def _records_to_csv(records: List[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter="|")
    writer.writerow(
        [
            "id",
            "dataset_id",
            "location_id",
            "indicator_ids",
            "topic_ids",
            "title",
            "summary",
            "published_at",
            "external_id",
        ]
    )
    for record in records:
        writer.writerow(
            [
                record.get("id"),
                record.get("dataset_id"),
                record.get("location_id"),
                ",".join(item["id"] for item in record.get("indicators", [])),
                ",".join(record.get("topics", [])),
                record.get("title", ""),
                record.get("summary", ""),
                record.get("published_at", ""),
                record.get("external_id", ""),
            ]
        )
    return buffer.getvalue()


def _records_to_xml(records: List[dict]) -> str:
    root = ET.Element("DataSet")
    for record in records:
        record_el = ET.SubElement(root, "Record")
        for key in (
            "id",
            "dataset_id",
            "location_id",
            "title",
            "summary",
            "published_at",
            "external_id",
            "content_path",
        ):
            value = record.get(key)
            if value is not None:
                element = ET.SubElement(record_el, key)
                element.text = str(value)
        indicators_el = ET.SubElement(record_el, "Indicators")
        for indicator in record.get("indicators", []):
            indicator_el = ET.SubElement(indicators_el, "Indicator")
            indicator_el.set("id", indicator["id"])
            indicator_el.set("confidence", str(indicator["confidence"]))
        topics_el = ET.SubElement(record_el, "Topics")
        for topic in record.get("topics", []):
            topic_el = ET.SubElement(topics_el, "Topic")
            topic_el.text = topic
    xml_bytes = ET.tostring(root, encoding="utf-8")
    return xml_bytes.decode("utf-8")


def _build_dataportal_output(
    request: Request,
    indicators: Optional[str] = None,
    topics: Optional[str] = None,
    locations: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    page_size: Optional[int] = None,
    page_number: Optional[int] = None,
    sort: Optional[str] = None,
    output_format: str = "json",
):
    indicator_list = _parse_code_list(indicators)
    topic_list = _parse_code_list(topics)
    location_list = _parse_code_list(locations)

    try:
        start_year = int(start) if start is not None else None
    except ValueError:
        raise HTTPException(status_code=400, detail="start must be an integer year")
    try:
        end_year = int(end) if end is not None else None
    except ValueError:
        raise HTTPException(status_code=400, detail="end must be an integer year")

    result = fetch_data(
        indicator_ids=indicator_list,
        topic_ids=topic_list,
        location_ids=location_list,
        start_year=start_year,
        end_year=end_year,
        page_size=page_size,
        page_number=page_number,
        sort=sort,
    )

    payload = {
        "pageNumber": result["page_number"],
        "pageSize": result["page_size"],
        "pages": result["pages"],
        "total": result["total"],
        "previousPage": None,
        "nextPage": None,
        "data": result["data"],
    }

    if result["page_number"] > 1 and result["pages"] > 0:
        payload["previousPage"] = _build_page_link(request, result["page_number"] - 1)
    if result["page_number"] < result["pages"]:
        payload["nextPage"] = _build_page_link(request, result["page_number"] + 1)

    fmt = (output_format or "json").lower()
    if fmt == "csv":
        csv_content = _records_to_csv(result["data"])
        return Response(content=csv_content, media_type="text/csv")
    if fmt == "xml":
        xml_content = _records_to_xml(result["data"])
        return Response(content=xml_content, media_type="application/xml")
    if fmt != "json":
        raise HTTPException(status_code=406, detail="Requested output format not allowed")
    return payload

def _poll_beehiiv_feeds():
    """Background function to poll Beehiiv feeds periodically."""
    while _beehiiv_polling_active:
        try:
            feeds = [f.strip() for f in config.BEEHIIV_FEEDS if f.strip()]
            if not feeds:
                time.sleep(config.BEEHIIV_POLL_INTERVAL)
                continue

            for feed_url in feeds:
                try:
                    reader = BeehiivReader(feed_url)
                    feed_data = reader.fetch_feed()
                    print(f"✅ Polled feed: {feed_data['title']} - {len(feed_data['articles'])} articles")
                except Exception as e:
                    print(f"❌ Error polling feed {feed_url}: {e}")

        except Exception as e:
            print(f"❌ Error in polling loop: {e}")

        time.sleep(config.BEEHIIV_POLL_INTERVAL)

@app.on_event("startup")
async def startup_event():
    """Start background tasks on API startup."""
    global _beehiiv_polling_active, _beehiiv_polling_thread

    if config.BEEHIIV_AUTO_POLL and config.BEEHIIV_FEEDS:
        _beehiiv_polling_active = True
        _beehiiv_polling_thread = threading.Thread(target=_poll_beehiiv_feeds, daemon=True)
        _beehiiv_polling_thread.start()
        feeds_list = ", ".join(config.BEEHIIV_FEEDS)
        print(f"🔄 Started automatic Beehiiv polling (interval: {config.BEEHIIV_POLL_INTERVAL}s)")
        print(f"   Monitoring feeds: {feeds_list}")

@app.on_event("shutdown")
async def shutdown_event():
    """Stop background tasks on API shutdown."""
    global _beehiiv_polling_active
    _beehiiv_polling_active = False

def get_summarizer(max_results=10, query="cat:cs.AI", model=None):
    """Get or create summarizer instance"""
    cache_key = f"{max_results}_{query}_{model or config.DEFAULT_MODEL}"
    if cache_key not in summarizer_cache:
        summarizer_cache[cache_key] = ArxivSummarizer(
            max_results=max_results,
            query=query,
            model=model or config.DEFAULT_MODEL
        )
    return summarizer_cache[cache_key]

@app.get("/")
async def root():
    """Serve the frontend HTML"""
    index_file = frontend_dir / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "ArXiv Paper Pulse API", "docs": "/docs"}


@app.get("/dataportal")
async def dataportal_page():
    """Serve stylized dataportal explorer."""
    html_file = frontend_dir / "dataportal.html"
    if html_file.exists():
        return FileResponse(str(html_file))
    raise HTTPException(status_code=404, detail="dataportal.html not found")


@app.get("/api-console")
async def api_console_page():
    """Serve API explorer console."""
    html_file = frontend_dir / "api_console.html"
    if html_file.exists():
        return FileResponse(str(html_file))
    raise HTTPException(status_code=404, detail="api_console.html not found")

@app.get("/health")
async def health():
    """Health check endpoint"""
    api_key_set = bool(config.GEMINI_API_KEY)
    return {
        "status": "healthy" if api_key_set else "warning",
        "gemini_api_key_set": api_key_set,
        "default_model": config.DEFAULT_MODEL
    }

@app.get("/api/papers")
async def get_papers():
    """Get latest paper summaries"""
    summary_dir = Path(config.SUMMARY_DIR)
    if not summary_dir.exists():
        return {"papers": []}

    files = sorted(summary_dir.glob("*_summary.json"), reverse=True)
    if not files:
        return {"papers": []}

    latest_file = files[0]
    with open(latest_file, "r") as f:
        data = json.load(f)
    return {"papers": data, "file": str(latest_file.name)}

@app.get("/api/briefing")
async def get_briefing():
    """Get latest briefing file content"""
    briefing_dir = Path(config.BRIEFING_DIR)
    if not briefing_dir.exists():
        raise HTTPException(status_code=404, detail="No briefing file found")

    files = sorted(briefing_dir.glob("*_briefing.md"), reverse=True)
    if not files:
        raise HTTPException(status_code=404, detail="No briefing file found")

    latest_file = files[0]
    with open(latest_file, "r") as f:
        content = f.read()
    return {"content": content, "file": str(latest_file.name)}

@app.post("/api/summarize")
async def summarize_papers(
    query: str = "cat:cs.AI",
    max_results: int = 10,
    force_pull: bool = False
):
    """Summarize papers from arXiv"""
    try:
        summarizer = get_summarizer(max_results=max_results, query=query)
        summaries = summarizer.summarize_papers(force_pull=force_pull)
        return {
            "status": "success",
            "count": len(summaries),
            "papers": summaries
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/available")
async def get_available(query: str = "cat:cs.AI"):
    """Get total available papers for a query"""
    total = get_total_available(query)
    return {"query": query, "total_available": total}

@app.post("/api/search")
async def search_papers(
    query: str = "cat:cs.AI",
    max_results: int = 20,
    schema_version: Literal["1", "2"] = "1",
):
    """Search arXiv without model work. Opt into additional metadata with schema_version=2."""
    try:
        reader = ArxivSummarizer(max_results=max_results, query=query)
        raw_data = reader.fetch_raw_data(force_pull=True, schema_version=int(schema_version))
        return {
            "status": "success",
            "count": len(raw_data),
            "papers": raw_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



# New endpoints for advanced features

@app.post("/api/summarize-pdf")
async def summarize_pdf(
    paper_id: str,
    use_streaming: bool = False
):
    """Summarize paper from PDF"""
    try:
        summarizer = get_summarizer()
        paper = {"entry_id": paper_id, "url": f"https://arxiv.org/abs/{paper_id}"}
        summary = summarizer.gemini_summarize_from_pdf(paper, use_streaming=use_streaming)
        return {"status": "success", "summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SummaryRequest(BaseModel):
    abstract: str
    model: Optional[str] = None

@app.post("/api/summarize-structured")
async def summarize_structured(request: SummaryRequest):
    """Get structured JSON summary"""
    try:
        summarizer = get_summarizer(model=request.model)
        analysis = summarizer.gemini_summarize(request.abstract, use_structured_output=True)
        return {"status": "success", "analysis": analysis.model_dump() if hasattr(analysis, 'model_dump') else str(analysis)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/summarize-stream")
async def summarize_stream(request: SummaryRequest):
    """Stream paper summary"""
    def generate():
        try:
            summarizer = get_summarizer(model=request.model)

            yield f"data: {json.dumps({'type': 'status', 'text': 'Starting analysis...'})}\n\n"

            stream = summarizer.gemini_summarize(request.abstract, use_streaming=True)

            for chunk in stream:
                if hasattr(chunk, 'text') and chunk.text:
                    yield f"data: {json.dumps({'type': 'chunk', 'text': chunk.text})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/analyze-multiple")
async def analyze_multiple_papers(
    paper_ids: List[str],
    use_structured_output: bool = False
):
    """Analyze multiple papers together"""
    try:
        summarizer = get_summarizer()
        papers = [{"entry_id": pid, "url": f"https://arxiv.org/abs/{pid}"} for pid in paper_ids]
        result = summarizer.analyze_multiple_papers(papers, use_structured_output=use_structured_output)
        if use_structured_output:
            return {"status": "success", "analysis": result.model_dump() if hasattr(result, 'model_dump') else str(result)}
        return {"status": "success", "analysis": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/create")
async def create_chat_session(papers: List[dict], model: str = None):
    """Create a new chat session for papers"""
    try:
        session = PaperChatSession(papers, model=model)
        return {"status": "success", "session_id": str(id(session))}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/ask")
async def chat_ask(
    session_id: str,
    question: str,
    use_streaming: bool = False
):
    """Ask a question in chat session"""
    # In production, store sessions properly
    # For now, this is a placeholder
    return {"status": "error", "message": "Session management not fully implemented"}


@app.post("/api/embeddings/generate")
async def generate_embeddings(papers: List[dict]):
    """Generate embeddings for papers"""
    try:
        embeddings_gen = PaperEmbeddings()
        result = embeddings_gen.generate_batch_embeddings(papers)
        return {"status": "success", "embeddings": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/embeddings/similar")
async def find_similar_papers(
    target_paper: dict,
    all_papers: List[dict],
    top_k: int = 5,
    threshold: float = 0.7
):
    """Find similar papers"""
    try:
        embeddings_gen = PaperEmbeddings()
        similar = embeddings_gen.find_similar_papers(target_paper, all_papers, top_k, threshold)
        return {"status": "success", "similar_papers": similar}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/batch/submit")
async def submit_batch(papers: List[dict], model: str = None):
    """Submit papers for batch processing"""
    try:
        processor = BatchPaperProcessor(model=model)
        batch_id = processor.submit_batch(papers)
        return {"status": "success", "batch_id": batch_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/batch/{batch_id}/status")
async def get_batch_status(batch_id: str):
    """Get batch processing status"""
    try:
        processor = BatchPaperProcessor()
        status = processor.check_batch_status(batch_id)
        return {"status": "success", "batch_status": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/batch/{batch_id}/results")
async def get_batch_results(batch_id: str):
    """Get batch processing results"""
    try:
        processor = BatchPaperProcessor()
        results = processor.get_batch_results(batch_id)
        return {"status": "success", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/url-context")
async def summarize_with_url_context(
    paper_url: str,
    use_grounding: bool = False
):
    """Summarize paper using URL context"""
    try:
        summarizer = get_summarizer()
        summary = summarizer.gemini_summarize_with_url_context(paper_url, use_grounding=use_grounding)
        return {"status": "success", "summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate-image")
async def generate_image(request: dict):
    """
    Generate an image from a text prompt using Gemini image generation.
    Layer 1: Image Generation Module
    """
    prompt = request.get("prompt")
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")

    try:
        generator = ImageGenerator()

        # Generate filename from prompt (simple hash)
        import hashlib
        filename = hashlib.md5(prompt.encode()).hexdigest()[:12] + ".png"
        output_path = generator.output_dir / filename

        saved_path = generator.generate_and_save(prompt, str(output_path))

        return {
            "status": "success",
            "image_path": str(saved_path),
            "filename": filename,
            "output_directory": str(generator.output_dir)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate-article")
async def generate_article_endpoint(request: dict):
    """
    Generate article from arXiv paper.

    Request body:
    {
        "paper_id": "1706.03762" or "https://arxiv.org/abs/1706.03762",
        "output_format": "docx" or "md" (default: "docx")
    }
    """
    paper_id = request.get("paper_id")
    if not paper_id:
        raise HTTPException(status_code=400, detail="paper_id is required")

    output_format = request.get("output_format", "docx")
    if output_format not in ["docx", "md"]:
        raise HTTPException(status_code=400, detail="output_format must be 'docx' or 'md'")

    try:
        result_path = generate_article(paper_id, output_format=output_format)

        return {
            "success": True,
            "article_path": result_path,
            "paper_id": paper_id,
            "output_format": output_format,
            "file_exists": Path(result_path).exists(),
            "file_size": Path(result_path).stat().st_size if Path(result_path).exists() else 0
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/articles")
async def list_articles():
    """List all generated articles with metadata."""
    article_dir = Path(config.ARTICLE_OUTPUT_DIR)
    if not article_dir.exists():
        return {"articles": []}

    articles = []
    for article_file in sorted(article_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
        articles.append({
            "name": article_file.name,
            "path": str(article_file),
            "size": article_file.stat().st_size,
            "modified": article_file.stat().st_mtime,
            "format": "md"
        })

    for article_file in sorted(article_dir.glob("*.docx"), key=lambda x: x.stat().st_mtime, reverse=True):
        articles.append({
            "name": article_file.name,
            "path": str(article_file),
            "size": article_file.stat().st_size,
            "modified": article_file.stat().st_mtime,
            "format": "docx"
        })

    # Sort by modified time
    articles.sort(key=lambda x: x["modified"], reverse=True)

    return {
        "articles": articles,
        "count": len(articles)
    }


@app.get("/api/articles/{article_name}")
async def get_article(article_name: str):
    """Get specific article file."""
    article_dir = Path(config.ARTICLE_OUTPUT_DIR)
    article_path = article_dir / article_name

    if not article_path.exists():
        raise HTTPException(status_code=404, detail="Article not found")

    if article_path.suffix == ".md":
        return FileResponse(str(article_path), media_type="text/markdown")
    elif article_path.suffix == ".docx":
        return FileResponse(str(article_path), media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format")


# Data Portal API
@app.post("/api/v1/dataportal/ingest")
async def dataportal_ingest(refresh: bool = False):
    """
    Trigger dataportal ingestion pipeline.

    Args:
        refresh: Back up an existing catalog, then reconcile without deleting history.
    """
    try:
        counts = ingest_all(refresh=refresh)
        return {"status": "success", "datasets": counts}
    except IngestionError as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from None
    except Exception:
        raise HTTPException(status_code=500, detail="Ingestion failed") from None


@app.get("/api/v1/dataportal/topics")
async def dataportal_topics(codes: Optional[str] = Query(None), sort: Optional[str] = Query(None)):
    topic_ids = _parse_code_list(codes)
    topics = fetch_topics(sort=sort, topic_ids=topic_ids)
    return {"total": len(topics), "data": topics}


@app.get("/api/v1/dataportal/indicators")
async def dataportal_indicators(
    codes: Optional[str] = Query(None),
    topics: Optional[str] = Query(None),
    sort: Optional[str] = Query(None),
):
    indicator_ids = _parse_code_list(codes)
    topic_ids = _parse_code_list(topics)
    indicators = fetch_indicators(sort=sort, indicator_ids=indicator_ids, topic_ids=topic_ids)
    return {"total": len(indicators), "data": indicators}


@app.get("/api/v1/dataportal/locations")
async def dataportal_locations(codes: Optional[str] = Query(None), sort: Optional[str] = Query(None)):
    location_ids = _parse_code_list(codes)
    locations = fetch_locations(sort=sort, location_ids=location_ids)
    return {"total": len(locations), "data": locations}


@app.get("/api/v1/dataportal/sources")
async def dataportal_sources(sort: Optional[str] = Query(None)):
    sources = fetch_sources(sort=sort)
    return {"total": len(sources), "data": sources}


@app.get("/api/v1/dataportal/analytics/summary")
async def dataportal_summary(
    indicators: Optional[str] = Query(None),
    topics: Optional[str] = Query(None),
    since: Optional[str] = Query(None),
    save: bool = Query(False, alias="save"),
):
    indicator_ids = _parse_code_list(indicators)
    topic_ids = _parse_code_list(topics)
    try:
        since_year = int(since) if since is not None else None
    except ValueError:
        raise HTTPException(status_code=400, detail="since must be an integer year")
    summary = summarize_dataportal(
        indicator_ids=indicator_ids,
        topic_ids=topic_ids,
        since_year=since_year,
        save_snapshot=save,
    )
    return summary


@app.get("/api/v1/dataportal/data")
async def dataportal_data(
    request: Request,
    indicators: Optional[str] = Query(None),
    topics: Optional[str] = Query(None),
    locations: Optional[str] = Query(None),
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    page_size: Optional[int] = Query(None, alias="pageSize"),
    page_number: Optional[int] = Query(None, alias="pageNumber"),
    output_format: str = Query("json", alias="format"),
    sort: Optional[str] = Query(None),
):
    return _build_dataportal_output(
        request,
        indicators=indicators,
        topics=topics,
        locations=locations,
        start=start,
        end=end,
        page_size=page_size,
        page_number=page_number,
        sort=sort,
        output_format=output_format,
    )


@app.get("/api/v1/dataportal/data/indicators/{indicator_codes}/locations/{location_codes}/start/{start_year}/end/{end_year}")
async def dataportal_data_path(
    request: Request,
    indicator_codes: str,
    location_codes: str,
    start_year: int,
    end_year: int,
    page_size: Optional[int] = Query(None, alias="pageSize"),
    page_number: Optional[int] = Query(None, alias="pageNumber"),
    output_format: str = Query("json", alias="format"),
    sort: Optional[str] = Query(None),
):
    indicators = None if indicator_codes.lower() == "all" else indicator_codes
    locations = None if location_codes.lower() == "all" else location_codes
    return _build_dataportal_output(
        request,
        indicators=indicators,
        topics=None,
        locations=locations,
        start=str(start_year),
        end=str(end_year),
        page_size=page_size,
        page_number=page_number,
        sort=sort,
        output_format=output_format,
    )


# Beehiiv RSS Feed Endpoints
@app.post("/api/beehiiv/feeds")
async def fetch_beehiiv_feed(request: dict):
    """
    Fetch and return Beehiiv RSS feed data.

    Request body:
        feed_url: RSS feed URL
        force_refresh: If True, fetch fresh data without saving
    """
    try:
        feed_url = request.get("feed_url")
        if not feed_url:
            raise HTTPException(status_code=400, detail="feed_url is required")

        force_refresh = request.get("force_refresh", False)
        reader = BeehiivReader(feed_url)
        feed_data = reader.fetch_feed(force_refresh=force_refresh)
        return feed_data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching feed: {str(e)}")


@app.post("/api/beehiiv/feed-info")
async def get_beehiiv_feed_info(request: dict):
    """
    Get feed metadata without fetching full articles.

    Request body:
        feed_url: RSS feed URL
    """
    try:
        feed_url = request.get("feed_url")
        if not feed_url:
            raise HTTPException(status_code=400, detail="feed_url is required")

        reader = BeehiivReader(feed_url)
        feed_info = reader.get_feed_info()
        return feed_info
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching feed info: {str(e)}")


@app.get("/api/beehiiv/articles")
async def get_beehiiv_articles(limit: Optional[int] = None):
    """
    Get all stored Beehiiv articles.

    Args:
        limit: Maximum number of articles to return
    """
    try:
        articles = get_stored_articles()

        if limit:
            articles = articles[:limit]

        return {
            "articles": articles,
            "count": len(articles)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching articles: {str(e)}")


@app.get("/api/beehiiv/articles/{article_id}")
async def get_beehiiv_article(article_id: str, feed_url: str = None):
    """
    Get a specific Beehiiv article by ID.

    Args:
        article_id: Article ID or link
        feed_url: Optional feed URL to search in
    """
    try:
        if feed_url:
            import urllib.parse
            decoded_url = urllib.parse.unquote(feed_url) if feed_url.startswith("http") else feed_url
            reader = BeehiivReader(decoded_url)
            article = reader.get_article_by_id(article_id)
        else:
            # Search in all stored articles
            articles = get_stored_articles()
            article = next((a for a in articles if a.get("id") == article_id or a.get("link") == article_id), None)

        if not article:
            raise HTTPException(status_code=404, detail="Article not found")

        return article
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching article: {str(e)}")


@app.post("/api/beehiiv/polling/start")
async def start_beehiiv_polling(request: dict):
    """
    Start automatic polling for Beehiiv feeds.

    Request body:
        feed_urls: List of feed URLs to poll
        interval: Polling interval in seconds (default: 3600)
    """
    global _beehiiv_polling_active, _beehiiv_polling_thread

    if _beehiiv_polling_active:
        return {"status": "already_running", "message": "Polling is already active"}

    feed_urls = request.get("feed_urls", [])
    interval = request.get("interval", config.BEEHIIV_POLL_INTERVAL)

    if not feed_urls:
        raise HTTPException(status_code=400, detail="feed_urls is required")

    # Update config temporarily
    config.BEEHIIV_FEEDS = feed_urls
    config.BEEHIIV_POLL_INTERVAL = interval

    _beehiiv_polling_active = True
    _beehiiv_polling_thread = threading.Thread(target=_poll_beehiiv_feeds, daemon=True)
    _beehiiv_polling_thread.start()

    return {
        "status": "started",
        "feeds": feed_urls,
        "interval": interval
    }


@app.post("/api/beehiiv/polling/stop")
async def stop_beehiiv_polling():
    """Stop automatic polling for Beehiiv feeds."""
    global _beehiiv_polling_active

    if not _beehiiv_polling_active:
        return {"status": "not_running", "message": "Polling is not active"}

    _beehiiv_polling_active = False

    return {"status": "stopped"}


@app.get("/api/beehiiv/polling/status")
async def get_beehiiv_polling_status():
    """Get status of automatic polling."""
    return {
        "active": _beehiiv_polling_active,
        "feeds": config.BEEHIIV_FEEDS if _beehiiv_polling_active else [],
        "interval": config.BEEHIIV_POLL_INTERVAL if _beehiiv_polling_active else None
    }


@app.post("/api/generate-self-playing-game")
async def generate_self_playing_game(request: dict):
    """
    Generate a self-playing game from a prompt.
    Phase 1: Deterministic simulations only (no user input).
    """
    prompt = request.get("prompt", "")
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")

    try:
        generator = SelfDesigningGame()

        # Generate game code
        design_result = generator.design_game(prompt)

        if not design_result['valid']:
            return {
                'success': False,
                'error': f"Code generation failed: {design_result['error']}",
                'raw_response': design_result.get('raw_response', ''),
                'code': design_result.get('code', ''),
                'response_time': design_result.get('response_time', 0)
            }

        # Execute game code
        execution_result = generator.execute_game(design_result['code'])

        # Save game and results
        game_dir = generator.save_game(
            design_result['code'],
            execution_result,
            Path(config.GAME_OUTPUT_DIR)
        )

        return {
            'success': execution_result['success'],
            'code': design_result['code'],
            'execution': {
                'success': execution_result['success'],
                'stdout': execution_result['stdout'],
                'stderr': execution_result['stderr'],
                'returncode': execution_result['returncode'],
                'execution_time': execution_result['execution_time']
            },
            'game_directory': str(game_dir),
            'response_time': design_result.get('response_time', 0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

