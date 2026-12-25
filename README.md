# arxiv-paper-pulse

A Python package that fetches recent AI and physics papers from arXiv and summarizes them using Google's Gemini API with advanced features including full PDF processing, structured output, context caching, and multi-paper analysis.

## Features

### Core Functionality

- **Fetch Papers:** Uses [arxiv.py](https://github.com/lukasschwab/arxiv.py) to query arXiv for AI and physics papers.
- **Advanced Summarization:** Powered by Google's Gemini API with multiple model options.
- **JSON Storage:** Summaries are stored in JSON files with optional structured output.
- **CLI and Library Usage:** Run it from the command line or import it in your projects.
- **REST API:** FastAPI server with endpoints for all features.

### Advanced Gemini API Features

- **📄 Full PDF Processing:** Analyze entire research papers (not just abstracts) using Gemini's File API
- **📊 Structured Output:** Get JSON-formatted analyses with Pydantic schemas
- **💾 Context Caching:** Cost-optimized caching system (~75% cost savings for repeated queries)
- **🔗 Long Context Analysis:** Analyze multiple papers together (up to 1M tokens)
- **🌐 URL Context Tool:** Direct arXiv URL processing without downloads
- **🔍 Google Search Grounding:** Real-world context and applications
- **🧠 Thinking Mode:** Configurable reasoning budgets for complex papers
- **⚡ Batch Processing:** Async batch API for cost-efficient bulk processing (~50% savings)
- **🔎 Semantic Search:** Embedding-based paper similarity and clustering
- **💬 Interactive Chat:** Multi-turn conversations about papers
- **🤖 Function Calling:** Autonomous arXiv search and analysis tools
- **📈 Smart Model Selection:** Automatic model choice based on task complexity

## Installation

Clone the repository, then install locally:

```bash
pip install .
```

### Retrieve a paper without a Gemini key

Install the project with the command above. It includes `arxiv` and the normal project dependencies, including `google-genai`. This Python path does not import the Gemini SDK or create a model client.

```python
from arxiv_paper_pulse import ArxivSummarizer
reader = ArxivSummarizer(query="cat:cs.RO", max_results=1)
papers = reader.fetch_raw_data(force_pull=True)
```

Each call fetches fresh results, even with `force_pull=False`. Open the printed path under `arxiv_paper_pulse/data/raw/YYYY-MM-DD_HHMMSS_raw.json` relative to the working directory. The file contains the returned list. Searches leave summaries and briefings untouched.

With the API running, `POST /api/search?query=cat%3Acs.RO&max_results=1` returns `status`, `count` and `papers` without credentials. An empty search succeeds with zero papers. An upstream failure returns HTTP 500 with `detail`.

### Opt into enriched metadata and compare papers

The default (schema 1) keeps exactly `id`, `entry_id`, `title`, `published`, `url`, `abstract` and `query`. To add metadata, pass the integer keyword `schema_version=2` or call `POST /api/search?query=cat%3Acs.RO&max_results=3&schema_version=2`. Unsupported values raise `ValueError` in Python or return HTTP 422. Both schemas save the same array they return. If a filename already exists, the writer inserts a sequence such as `_seq000001` before `_raw.json`.

```python
from arxiv_paper_pulse import ArxivSummarizer
from arxiv_paper_pulse.paper_identity import analyze_papers

reader = ArxivSummarizer(query="cat:cs.RO", max_results=3)
papers = reader.fetch_raw_data(schema_version=2)
view = analyze_papers(papers, source="robotics")
print(len(view["observations"]), len(view["papers"]), len(view["revisions"]))
for paper_id, observation in view["latest"].items():
    print(paper_id, observation["version_id"], observation["record"]["title"])
```

Schema 2 adds `schema_version`, `source` (`arxiv`), ordered `authors`, `categories`, `primary_category`, `updated`, `doi`, `journal_ref`, `comment`, `pdf_url`, `canonical_url`, `retrieved_at` and four identity fields. For `2501.12345v2`, these are `arxiv_id="2501.12345"`, `paper_id="arxiv:2501.12345"`, `version=2` and `version_id="arxiv:2501.12345v2"`. The canonical link points to the observed abstract. New timestamps use UTC ISO 8601. Missing scalars are null and missing lists are empty. Enrichment uses the existing result without additional requests.

To compare with selected snapshots, pass an ordered sequence of (label, records) pairs as `history`. For example, given a loaded earlier JSON array named `prior`, use `analyze_papers(papers, source="today", history=[("yesterday", prior)])`. The view includes the supplied history followed by the batch. Each observation retains its snapshot, zero-based position, query, retrieval time when available, copied record and classification. Filter on `snapshot` to inspect just the new batch. No archive is scanned or rewritten.

The maps retain the first observation per paper and per known revision. `latest` selects the highest observed numeric revision per paper. An unversioned row can establish paper identity but never supplies a guessed revision. Contradictory identifiers remain separate. Raw search and Data Portal counts always include repeats. See [identity rules and verification](./_work_efforts_/00-09_project_management/00_organization/00.17_scientific_paper_identity.md) for classification and tie-breaking.

### Verify retrieval

From the checkout in Bash with Python 3.12, create a disposable environment and run the focused offline tests. Disabling dotenv requires `python-dotenv>=1.2`. The GUI retry tests need Python with Tkinter installed and run without a display.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e . 'pytest>=8.3.4,<9' 'python-dotenv>=1.2'
portal_tmp=$(mktemp -d)
DATAPORTAL_DATA_DIR="$portal_tmp" DATAPORTAL_DB_PATH="$portal_tmp/test.db" \
  env -u GEMINI_API_KEY -u GOOGLE_API_KEY PYTHON_DOTENV_DISABLED=1 BEEHIIV_AUTO_POLL=false \
  python -m pytest -q tests/test_{retrieval,paper_identity,core,dataportal,dataportal_recovery,cli_article_selection,gui_crawl}.py \
  tests/test_api_endpoints.py::TestBasicEndpoints \
  tests/test_briefing.py::{test_initialize_briefing_file,test_update_briefing_report,test_markdown_formatting} \
  tests/test_gemini_features.py::{TestModelSelection,TestPDFProcessing,TestStructuredOutput,TestContextCaching,TestMultiPaperAnalysis,TestURLContext}
```

For an opt-in live check, run this once in the same environment. It requests one paper, compares the saved JSON and checks for extra files in a temporary directory. Allow at least three seconds between arXiv requests and use one connection at a time.

```bash
env -u GEMINI_API_KEY -u GOOGLE_API_KEY PYTHON_DOTENV_DISABLED=1 timeout 90 python tests/live_retrieval.py
```

To check schema 2, run the following command once. It requests up to three robotics papers and checks links, revisions, metadata, UTC times and the saved array. Leave at least three seconds between live checks.

```bash
env -u GEMINI_API_KEY -u GOOGLE_API_KEY PYTHON_DOTENV_DISABLED=1 timeout 90 python tests/live_metadata.py
```

### Back up and restore the Data Portal

Run this Bash example after the editable install above. The subshell uses a new working directory and a synthetic paper. Keep the printed directory to inspect the files.

```bash
(
  set -eu
  unset GEMINI_API_KEY GOOGLE_API_KEY
  export PYTHON_DOTENV_DISABLED=1 BEEHIIV_AUTO_POLL=false
  root=$(mktemp -d)
  cd "$root"
  echo "$root"
  export DATAPORTAL_DATA_DIR="$root/catalog"
  export DATAPORTAL_DB_PATH="$root/catalog/live.db"
  mkdir -p arxiv_paper_pulse/data/raw
  echo '[{"id":"2501.12345v1","title":"Example"}]' > arxiv_paper_pulse/data/raw/one.json

  python -m arxiv_paper_pulse.dataportal
  python -m arxiv_paper_pulse.dataportal backup "$DATAPORTAL_DB_PATH" "$root/backup.db"
  python -c 'from arxiv_paper_pulse import dataportal as p; assert p.ingest_all()["arxiv_raw"] == 1; assert p.fetch_data()["total"] == 1'
  python -c 'from arxiv_paper_pulse import dataportal as p; print(p.ingest_all(refresh=True))'
  python -m arxiv_paper_pulse.dataportal restore "$root/backup.db" "$root/restored.db"
  DATAPORTAL_DB_PATH="$root/restored.db" python -c 'from arxiv_paper_pulse import dataportal as p; data=p.fetch_data(); assert data["total"] == 1; print(data["data"][0]["metadata"])'
)
```

Both commands use SQLite's online backup API and verify the reopened copy before publishing it. Choose a **fresh destination** outside source directories and version control. Stop writers before switching the portal to a restored path. Set `DATAPORTAL_DB_PATH` before starting Python. Keep the original and the separate source files until you verify your records, labels and provenance. The database contains metadata and paths, so back up external documents separately.

`ingest_all()` and `POST /api/v1/dataportal/ingest` reconcile one dataset at a time. Python `refresh=True` or HTTP `?refresh=true` first saves a verified copy of an existing catalog under `DATAPORTAL_DATA_DIR/backups/`. Keep this directory private and manage retention manually. A failed backup blocks refresh. Neither mode removes records when files disappear or arrays are empty. Counts include unchanged inputs. Keep the same working directory and paths for replay. Save changed raw evidence as a new snapshot. Conflicts at the same observation key fail the batch.

For an existing summary or newsletter article, supply a complete replacement. Populated fields can change, but omitting them or replacing them with nulls, blank strings or empty containers fails the dataset. A text summary can coexist with structured analysis. Duplicate JSON keys and invalid Unicode are rejected. Recovery checks the format of observation IDs. Keep the original snapshots to verify historical positions.

On an ingestion error (HTTP 500), earlier datasets may already be committed. Correct the indicated source and retry. See [the recovery checkpoint](./_work_efforts_/00-09_project_management/00_organization/00.18_database_integrity_and_recovery.md) for validation, failure cases and limitations.

### Environment Setup

Gemini summaries and other model operations require `GEMINI_API_KEY`. Configuration reads the environment at import time. Before starting Python, export the key or create a `.env` file in the project root.

```bash
GEMINI_API_KEY=your_api_key_here
```

Optional configuration flags:

```bash
USE_PDF_PROCESSING=true
USE_STRUCTURED_OUTPUT=false
USE_CONTEXT_CACHING=true
USE_GROUNDING=false
USE_URL_CONTEXT=false
CACHE_TTL_SECONDS=3600
THINKING_BUDGET_DEFAULT=1000
THINKING_BUDGET_COMPLEX=5000
AUTO_MODEL_SELECTION=true
```

## Usage

### Command Line Interface

#### Basic Usage

```bash
# Fetch and summarize papers (abstracts only)
arxiv-paper-pulse --query "cat:cs.AI" --max_results 10

# Process full PDF papers
arxiv-paper-pulse --query "cat:cs.AI" --pdf

# Use structured JSON output
arxiv-paper-pulse --structured

# Enable context caching for cost savings
arxiv-paper-pulse --caching

# Analyze multiple papers together
arxiv-paper-pulse --analyze-multiple --max_results 5

# Use URL context tool (no PDF download)
arxiv-paper-pulse --url-context

# Enable Google Search grounding
arxiv-paper-pulse --grounding

# Use batch processing (async, cost-efficient)
arxiv-paper-pulse --batch

# Select specific model
arxiv-paper-pulse --model gemini-2.5-pro

# Use streaming responses
arxiv-paper-pulse --streaming
```

#### Advanced Examples

```bash
# Full analysis with all features
arxiv-paper-pulse \
  --query "cat:cs.AI AND abs:transformer" \
  --max_results 5 \
  --pdf \
  --structured \
  --caching \
  --briefing-format technical

# Multi-paper comparative analysis
arxiv-paper-pulse \
  --analyze-multiple \
  --max_results 3 \
  --structured
```

### Python Library Usage

#### Basic Summarization

```python
from arxiv_paper_pulse.core import ArxivSummarizer

# Create summarizer
summarizer = ArxivSummarizer(
    max_results=10,
    query="cat:cs.AI",
    model="gemini-2.5-flash"
)

# Summarize papers (abstracts)
summaries = summarizer.summarize_papers()
```

#### PDF Processing

```python
# Process full PDF papers
summarizer = ArxivSummarizer()
summaries = summarizer.summarize_papers(force_pull=True)

# For individual PDFs
paper = {"entry_id": "2301.12345", "title": "Paper Title"}
summary = summarizer.gemini_summarize_from_pdf(paper, use_pdf=True)
```

#### Structured Output

```python
from arxiv_paper_pulse.models import PaperAnalysis

# Get structured JSON analysis
analysis = summarizer.gemini_summarize(
    abstract_text,
    use_structured_output=True
)

# analysis is a PaperAnalysis Pydantic model
print(analysis.problem_statement)
print(analysis.methodology.approach)
print(analysis.results.key_findings)
print(analysis.relevance_score)
```

#### Context Caching

```python
# Enable caching for cost savings
summarizer = ArxivSummarizer(use_caching=True)

# First call - creates cache
summary1 = summarizer.gemini_summarize_from_pdf(paper)

# Subsequent calls use cached context (~75% cost savings)
summary2 = summarizer.gemini_summarize_from_pdf(paper)
```

#### Multi-Paper Analysis

```python
# Analyze multiple papers together
papers = [
    {"entry_id": "2301.12345", "title": "Paper 1"},
    {"entry_id": "2302.12345", "title": "Paper 2"},
    {"entry_id": "2303.12345", "title": "Paper 3"},
]

comparative_analysis = summarizer.analyze_multiple_papers(
    papers,
    use_structured_output=True
)

# Get structured comparison
print(comparative_analysis.common_themes)
print(comparative_analysis.conflicting_findings)
print(comparative_analysis.emerging_patterns)
```

#### URL Context Tool

```python
# Process paper directly from URL (no download)
summary = summarizer.gemini_summarize_with_url_context(
    "https://arxiv.org/abs/2301.12345",
    use_grounding=True  # Include Google Search grounding
)
```

#### Semantic Search

```python
from arxiv_paper_pulse.embeddings import PaperEmbeddings

embeddings_gen = PaperEmbeddings()

# Generate embeddings
papers = [...]
embeddings = embeddings_gen.generate_batch_embeddings(papers)

# Find similar papers
target_paper = papers[0]
similar = embeddings_gen.find_similar_papers(
    target_paper,
    papers,
    top_k=5,
    threshold=0.7
)

# Cluster papers
clusters = embeddings_gen.cluster_papers(papers, n_clusters=5)
```

#### Interactive Chat

```python
from arxiv_paper_pulse.chat import PaperChatSession

# Create chat session with papers
papers = [...]
chat = PaperChatSession(papers)

# Ask questions
response = chat.ask("What are the main contributions across these papers?")
print(response)

# Continue conversation
response = chat.ask("Which paper has the best experimental results?")
print(response)

# Get conversation history
history = chat.get_history()
```

#### Batch Processing

```python
from arxiv_paper_pulse.batch_processor import BatchPaperProcessor

processor = BatchPaperProcessor(model="gemini-2.5-flash")

# Submit batch job
batch_id = processor.submit_batch(papers)

# Check status
status = processor.check_batch_status(batch_id)

# Wait for completion
final_status = processor.wait_for_completion(batch_id)

# Get results
results = processor.get_batch_results(batch_id)
```

### REST API

Start the API server:

```bash
python run_api.py
# or
uvicorn arxiv_paper_pulse.api:app --reload
```

#### API Endpoints

**Basic Endpoints:**
- `GET /` - Frontend or API info
- `GET /health` - Health check
- `GET /api/papers` - Get latest summaries
- `GET /api/briefing` - Get latest briefing
- `POST /api/summarize` - Summarize papers
- `POST /api/summarize-stream` - Stream summary

**Advanced Endpoints:**
- `POST /api/summarize-pdf` - Summarize from PDF
- `POST /api/summarize-structured` - Get structured JSON
- `POST /api/analyze-multiple` - Multi-paper analysis
- `POST /api/url-context` - URL context processing
- `POST /api/embeddings/generate` - Generate embeddings
- `POST /api/embeddings/similar` - Find similar papers
- `POST /api/batch/submit` - Submit batch job
- `GET /api/batch/{batch_id}/status` - Check batch status
- `GET /api/batch/{batch_id}/results` - Get batch results
- `POST /api/chat/create` - Create chat session
- `POST /api/chat/ask` - Ask question in chat

#### Example API Calls

```bash
# Summarize papers
curl -X POST "http://localhost:8000/api/summarize" \
  -H "Content-Type: application/json" \
  -d '{"query": "cat:cs.AI", "max_results": 10}'

# Get structured analysis
curl -X POST "http://localhost:8000/api/summarize-structured" \
  -H "Content-Type: application/json" \
  -d '{"abstract": "Paper abstract here"}'

# Generate embeddings
curl -X POST "http://localhost:8000/api/embeddings/generate" \
  -H "Content-Type: application/json" \
  -d '{"papers": [...]}'
```

## Models

### Available Models

- `gemini-2.5-flash` (default) - Best price-performance, balanced
- `gemini-2.5-pro` - Deep analysis, complex reasoning
- `gemini-2.5-flash-lite` - High-volume, fast summaries

Auto-selection is enabled by default based on:
- **Volume:** High volume (50+ papers) → flash-lite
- **Complexity:** Complex queries → pro
- **Default:** Balanced → flash

### Model Selection

```python
# Manual selection
summarizer = ArxivSummarizer(model="gemini-2.5-pro")

# Auto-selection (default)
summarizer = ArxivSummarizer()  # Automatically selects based on query/volume
```

## Cost Optimization

### Context Caching

Enable caching to save ~75% on repeated queries:

```python
summarizer = ArxivSummarizer(use_caching=True)
# or
USE_CONTEXT_CACHING=true in .env
```

### Batch Processing

Use batch API for ~50% cost savings on bulk processing:

```python
processor = BatchPaperProcessor()
batch_id = processor.submit_batch(papers)  # ~50% cheaper
```

### Model Selection

- Use `gemini-2.5-flash-lite` for high-volume screening
- Use `gemini-2.5-flash` for balanced performance
- Use `gemini-2.5-pro` only for complex deep analysis

## Rate Limiting

Automatic rate limiting and retry logic is built-in:

```python
from arxiv_paper_pulse.utils import retry_with_backoff, RateLimiter

# Automatic retries with exponential backoff
@retry_with_backoff(max_retries=3, base_delay=1.0)
def api_call():
    # Your API call
    pass

# Rate limiter for manual control
limiter = RateLimiter(max_calls=100, time_window=60.0)  # 100 calls per minute
limiter.wait_if_needed()
```

## Configuration

All features can be configured via environment variables or code:

| Feature | Env Var | Default | Description |
|---------|---------|---------|-------------|
| PDF Processing | `USE_PDF_PROCESSING` | `false` | Enable full PDF analysis |
| Structured Output | `USE_STRUCTURED_OUTPUT` | `false` | Enable JSON schemas |
| Context Caching | `USE_CONTEXT_CACHING` | `false` | Enable caching |
| Grounding | `USE_GROUNDING` | `false` | Enable Google Search |
| URL Context | `USE_URL_CONTEXT` | `false` | Enable URL tool |
| Cache TTL | `CACHE_TTL_SECONDS` | `3600` | Cache lifetime |
| Thinking Budget | `THINKING_BUDGET_DEFAULT` | `1000` | Default reasoning tokens |
| Auto Model Select | `AUTO_MODEL_SELECTION` | `true` | Auto-select models |

## Examples

### Example 1: Full Paper Analysis

```python
from arxiv_paper_pulse.core import ArxivSummarizer

summarizer = ArxivSummarizer(
    max_results=5,
    query="cat:cs.AI AND abs:transformer",
    use_caching=True
)

# Fetch and analyze full PDFs
papers = summarizer.fetch_raw_data()
for paper in papers:
    summary = summarizer.gemini_summarize_from_pdf(paper, use_pdf=True)
    print(f"{paper['title']}: {summary[:200]}...")
```

### Example 2: Structured Analysis

```python
from arxiv_paper_pulse.core import ArxivSummarizer

summarizer = ArxivSummarizer()

# Get structured analysis
abstract = "Large language models have shown remarkable capabilities..."
analysis = summarizer.gemini_summarize(abstract, use_structured_output=True)

# Access structured fields
print(f"Problem: {analysis.problem_statement}")
print(f"Approach: {analysis.methodology.approach}")
print(f"Findings: {analysis.results.key_findings}")
print(f"Score: {analysis.relevance_score}/10")
```

### Example 3: Multi-Paper Comparison

```python
from arxiv_paper_pulse.core import ArxivSummarizer

summarizer = ArxivSummarizer()

papers = summarizer.fetch_raw_data()
comparison = summarizer.analyze_multiple_papers(
    papers[:3],
    use_structured_output=True
)

print("Common Themes:")
for theme in comparison.common_themes:
    print(f"  - {theme}")

print("\nConflicting Findings:")
for conflict in comparison.conflicting_findings:
    print(f"  - {conflict}")
```

## Project Structure

```
arxiv-paper-pulse/
├── arxiv_paper_pulse/
│   ├── core.py              # Main summarization logic
│   ├── config.py            # Configuration and feature flags
│   ├── models.py            # Pydantic schemas
│   ├── api.py               # FastAPI REST endpoints
│   ├── cli.py               # Command-line interface
│   ├── batch_processor.py   # Batch processing
│   ├── embeddings.py       # Semantic search
│   ├── chat.py             # Interactive chat
│   ├── tools.py            # Function calling
│   └── utils.py            # Utilities and rate limiting
├── frontend/               # Web frontend
├── tests/                  # Test suite
└── data/                   # Generated summaries and briefings
```

## License

See LICENSE file.

## Contributing

Contributions welcome! Please open an issue or submit a pull request.

## Acknowledgments

- Uses [arxiv.py](https://github.com/lukasschwab/arxiv.py) for arXiv queries
- Powered by [Google's Gemini API](https://ai.google.dev/gemini-api/docs)
