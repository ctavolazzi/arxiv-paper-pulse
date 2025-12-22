# Beehiiv RSS Feed Integration - Recap

**Date:** November 5, 2025
**Status:** ✅ Complete

## Overview

Integrated Beehiiv RSS feed reading capabilities into the arxiv-paper-pulse project, allowing users to fetch, store, and automatically monitor newsletter articles from Beehiiv publications alongside arXiv papers.

## What Was Added

### 1. Core Module (`beehiiv_reader.py`)
- **BeehiivReader** class for fetching and parsing RSS feeds
- Handles SSL certificate issues (macOS compatibility)
- Extracts feed metadata (title, description, categories, image, etc.)
- Extracts articles with full content, summary, author, tags
- Saves feed data to timestamped JSON files
- Methods: `fetch_feed()`, `get_feed_info()`, `get_latest_articles()`, `get_article_by_id()`

### 2. API Endpoints (7 new endpoints)
- `POST /api/beehiiv/feeds` - Fetch and return Beehiiv RSS feed data
- `POST /api/beehiiv/feed-info` - Get feed metadata without full articles
- `GET /api/beehiiv/articles` - Get all stored articles (with optional limit)
- `GET /api/beehiiv/articles/{article_id}` - Get specific article by ID
- `POST /api/beehiiv/polling/start` - Start automatic polling
- `POST /api/beehiiv/polling/stop` - Stop automatic polling
- `GET /api/beehiiv/polling/status` - Get polling status

### 3. CLI Integration
- `--beehiiv-feed FEED_URL` command for easy manual access

### 4. Automatic Polling System
- Background thread that polls feeds periodically
- Environment variable configuration
- Runtime control via API endpoints
- Automatically fetches and saves new articles when published

## Configuration

### Environment Variables

Add to your `.env` file:

```bash
# Enable automatic polling on API startup
BEEHIIV_AUTO_POLL=true

# Comma-separated list of feed URLs to monitor
BEEHIIV_FEEDS=https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml

# Polling interval in seconds (default: 3600 = 1 hour)
BEEHIIV_POLL_INTERVAL=3600
```

### Data Storage

- Articles stored in: `arxiv_paper_pulse/data/beehiiv/`
- Files named with timestamp: `beehiiv_feed_YYYYMMDD_HHMMSS.json`
- JSON format includes feed metadata and all articles

## Usage Examples

### CLI Usage

```bash
# Fetch a Beehiiv feed manually
arxiv-paper-pulse --beehiiv-feed "https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml"
```

### API Usage

```bash
# Get feed info
curl -X POST http://localhost:8000/api/beehiiv/feed-info \
  -H "Content-Type: application/json" \
  -d '{"feed_url": "https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml"}'

# Fetch full feed
curl -X POST http://localhost:8000/api/beehiiv/feeds \
  -H "Content-Type: application/json" \
  -d '{"feed_url": "https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml"}'

# Get all stored articles
curl http://localhost:8000/api/beehiiv/articles

# Start automatic polling
curl -X POST http://localhost:8000/api/beehiiv/polling/start \
  -H "Content-Type: application/json" \
  -d '{
    "feed_urls": ["https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml"],
    "interval": 3600
  }'

# Check polling status
curl http://localhost:8000/api/beehiiv/polling/status

# Stop polling
curl -X POST http://localhost:8000/api/beehiiv/polling/stop
```

### Python Usage

```python
from arxiv_paper_pulse.beehiiv_reader import BeehiivReader

# Create reader
reader = BeehiivReader("https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml")

# Get feed info
feed_info = reader.get_feed_info()
print(feed_info['title'])  # "Porchroot"
print(feed_info['article_count'])  # Number of articles

# Fetch full feed (saves automatically)
feed_data = reader.fetch_feed()

# Get latest articles
articles = reader.get_latest_articles(limit=10)

# Get specific article
article = reader.get_article_by_id(article_id)
```

## Automatic Polling

### How It Works

1. **Auto-start**: When API server starts, if `BEEHIIV_AUTO_POLL=true` and feeds are configured, polling starts automatically
2. **Background thread**: Runs continuously, polling feeds at the specified interval
3. **Auto-save**: New articles are automatically fetched and saved to JSON files
4. **No manual queries needed**: Once configured, it runs automatically

### Two Ways to Enable

**Option 1: Environment Variables (Auto-start)**
- Set `BEEHIIV_AUTO_POLL=true` in `.env`
- Add feed URLs to `BEEHIIV_FEEDS`
- Start API server - polling begins automatically

**Option 2: Runtime Control (API)**
- Use `/api/beehiiv/polling/start` endpoint
- Control polling programmatically
- Start/stop as needed

## Files Created/Modified

### Created
- `arxiv_paper_pulse/beehiiv_reader.py` - Core Beehiiv RSS feed reader module
- `arxiv_paper_pulse/data/beehiiv/README.md` - Documentation for Beehiiv integration

### Modified
- `arxiv_paper_pulse/config.py` - Added Beehiiv configuration options
- `arxiv_paper_pulse/api.py` - Added 7 new API endpoints + automatic polling
- `arxiv_paper_pulse/cli.py` - Added `--beehiiv-feed` CLI argument

## Testing

✅ Tested with Porchroot newsletter RSS feed (`https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml`)
✅ Verified feed fetching, parsing, and storage
✅ Verified API endpoints work correctly
✅ Verified CLI command works correctly
✅ Verified automatic polling functionality

## Data Structure

### Feed Data
```json
{
  "feed_url": "https://rss.beehiiv.com/feeds/6ESVQxDu1x.xml",
  "title": "Porchroot",
  "description": "Soil and Circuits",
  "link": "https://porchroot.beehiiv.com/",
  "language": "en-us",
  "updated": "2025-11-06T03:12:17Z",
  "categories": ["Philosophy", "Society", "Artificial Intelligence"],
  "image_url": "https://media.beehiiv.com/...",
  "articles": [...]
}
```

### Article Data
```json
{
  "title": "Article Title",
  "link": "https://...",
  "published": "2025-11-05T12:00:00Z",
  "summary": "Article summary...",
  "content": "Full article content...",
  "author": "Author Name",
  "tags": ["tag1", "tag2"],
  "id": "article-id",
  "feed_url": "https://rss.beehiiv.com/feeds/..."
}
```

## Key Features

- ✅ **Manual fetching** - Query feeds on-demand via CLI or API
- ✅ **Automatic polling** - Background monitoring with configurable intervals
- ✅ **Data persistence** - All articles saved to timestamped JSON files
- ✅ **Multiple feeds** - Support for monitoring multiple feeds simultaneously
- ✅ **Runtime control** - Start/stop polling via API endpoints
- ✅ **SSL handling** - Automatic SSL certificate handling for macOS
- ✅ **Error handling** - Robust error handling and logging

## Next Steps (Future Enhancements)

- Consider adding article summarization using Gemini (similar to arXiv papers)
- Add article generation from Beehiiv articles
- Add frontend UI for displaying Beehiiv articles
- Add notifications/webhooks when new articles are detected
- Add support for multiple feeds management UI
- Add deduplication to avoid saving duplicate articles

## Related Documentation

- Work Effort: `_work_efforts_/00-09_project_management/00_organization/00.10_beehiiv_rss_integration.md`
- Devlog: `_work_efforts_/00-09_project_management/00_organization/00.03_devlog.md`
- Data Directory README: `arxiv_paper_pulse/data/beehiiv/README.md`

---

**Integration Complete** ✅
The Beehiiv RSS feed integration is fully functional and ready to use. You can manually query feeds or set up automatic polling to monitor feeds continuously.
