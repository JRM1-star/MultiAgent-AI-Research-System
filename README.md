# Multi-Agent Research Assistant

[![CI](https://github.com/JRM1-star/MultiAgent-AI-Research-System/actions/workflows/ci.yml/badge.svg)](https://github.com/JRM1-star/MultiAgent-AI-Research-System/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/built%20with-LangChain-1c3c3c)](https://python.langchain.com/)
[![Groq](https://img.shields.io/badge/inference-Groq-orange)](https://groq.com/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

An automated research pipeline that searches the web, scrapes the most relevant source, and produces a structured, critiqued report. LangChain agents and chains drive it, Groq provides inference, and a Streamlit UI sits on top.

<!-- TODO: add after deploying -> **Live demo:** https://your-app.streamlit.app -->

## Features

- 🔍 **Automated web search** for recent sources on any topic (Tavily)
- 📄 **Scraping** of the most relevant result (BeautifulSoup)
- ✍️ **Structured report generation** (Introduction, Key Findings, Conclusion, Sources)
- 🧐 **Critic stage** that scores the report out of 10 and lists strengths and gaps
- 🖥️ **Streamlit UI** with live step progress and PDF download
- 💾 **Topic caching** (SQLite, 24h TTL) plus a daily cap on uncached runs to protect API quota
- 📊 **Evaluation script** measuring latency, critic scores and URL grounding
- ✅ **Tests and CI**: pytest with fully mocked LLM and search calls, ruff, GitHub Actions

## How It Works

The pipeline runs four stages in sequence:

```
User Topic
    │
    ▼
┌─────────────────┐
│  Search Agent    │  Tavily web search → list of candidate sources
└────────┬─────────┘
         ▼
┌─────────────────┐
│  Reader Agent    │  Picks best URL, scrapes with BeautifulSoup
└────────┬─────────┘
         ▼
┌─────────────────┐
│  Writer Chain    │  Synthesizes into a structured report
└────────┬─────────┘
         ▼
┌─────────────────┐
│  Critic Chain    │  Scores report, lists strengths/gaps, gives verdict
└────────┬─────────┘
         ▼
   Final Result
```

1. **Search Agent**: uses Tavily to find recent sources on the topic.
2. **Reader Agent**: picks the most relevant URL from the search results and scrapes it (first 3,000 characters).
3. **Writer Chain**: turns the search results and scraped content into a structured report.
4. **Critic Chain**: reviews the report and returns a score out of 10, strengths, areas to improve and a one-line verdict. The critique is advisory; the report is not rewritten yet (see Roadmap).

Every run records per-stage timings and every URL the agents actually retrieved, which the evaluation script uses to check whether links in a report are traceable to retrieved sources.

## Project Structure

```
.
├── app.py                  # Streamlit UI
├── pipeline.py             # Orchestrates the pipeline; caching, progress callback, timings
├── agents.py               # Agent + chain definitions (search, reader, writer, critic)
├── tools.py                # web_search (Tavily) and scrape_url (BeautifulSoup) tools
├── cache.py                # SQLite topic cache + daily run limit
├── export.py               # Markdown report -> PDF
├── metrics.py              # URL grounding, score parsing, latency stats
├── evaluate.py             # Runs the pipeline over topics.txt and writes EVAL.md
├── topics.txt              # Evaluation topics
├── tests/                  # pytest suite (no network or API calls)
├── .github/workflows/ci.yml
├── ruff.toml
├── pyproject.toml / uv.lock
├── requirements.txt        # Runtime dependencies
└── requirements-dev.txt    # + pytest, ruff, fpdf2
```

## Tech Stack

- **[LangChain](https://python.langchain.com/)**: agent orchestration and prompt chains
- **[Groq](https://groq.com/)** (`openai/gpt-oss-120b`): LLM inference
- **[Tavily](https://tavily.com/)**: web search API
- **BeautifulSoup4**: scraping and text extraction
- **[Streamlit](https://streamlit.io/)**: UI
- **fpdf2**: PDF export
- **SQLite**: caching and run limits
- **pytest, ruff, GitHub Actions**: tests, lint, CI

## Prerequisites

- Python >= 3.12
- A [Groq API key](https://console.groq.com/)
- A [Tavily API key](https://tavily.com/)

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/JRM1-star/MultiAgent-AI-Research-System.git
cd MultiAgent-AI-Research-System
```

### 2. Install dependencies

Using `uv` (matches the lockfile):

```bash
uv sync
```

Or using `pip`:

```bash
pip install -r requirements.txt
```

### 3. Set environment variables

Create a `.env` file in the project root (it is gitignored):

```
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

## Usage

### Web app

```bash
streamlit run app.py
```

Enter a topic, watch the four steps run, then read the report and critique or download the report as a PDF. Repeating a topic within 24 hours is served from the cache.

### Command line

```bash
python pipeline.py
```

You are prompted for a topic. The pipeline prints one line per stage (`[1/4]` to `[4/4]`), then the final report and the critique.

### As a library

```python
from pipeline import run_research_pipeline

result = run_research_pipeline("The impact of AI on renewable energy")
print(result["report"])
print(result["critic_result"], result["score"])
```

Pass `progress=callback` to receive `(step, message)` updates, or `use_cache=False` to bypass the cache.

## Output

`run_research_pipeline()` returns a dictionary with:

| Key | Description |
|---|---|
| `search_results` | Output of the Search Agent |
| `reader_results` | Output of the Reader Agent (scraped content summary) |
| `report` | Final structured research report |
| `critic_result` | Score, strengths, areas to improve, and verdict |
| `score` | Critic score parsed to a number (`None` if it could not be parsed) |
| `retrieved_urls` | Every URL the agents saw, including raw tool output |
| `timings` | Seconds spent in each stage |
| `total_seconds` | Total pipeline time |
| `cached` | `True` if served from the cache |

## Evaluation

`evaluate.py` runs the pipeline (without cache) over the topics in `topics.txt` and reports:

- end-to-end latency (average, median, p95)
- critic score distribution
- **URL grounding**: the share of links in a report that appear in what the agents actually retrieved. This detects invented links. It does not prove the claims are correct.

```bash
python evaluate.py --limit 3     # smoke test
python evaluate.py --sleep 6     # all topics; raise --sleep if Groq rate-limits you
```

Results are written to `EVAL.md`, `eval_results.json` and `eval_results.csv`.

<!-- TODO: after running evaluate.py, paste the contents of EVAL.md here and delete this comment -->

## Development

```bash
pip install -r requirements-dev.txt
ruff check .
pytest -q
```

Tests mock Groq and Tavily, so they need no API keys or network. CI runs ruff and pytest on every push and pull request.

## Deployment (Streamlit Community Cloud)

1. Push the repo to GitHub.
2. On [share.streamlit.io](https://share.streamlit.io) create a new app with file `app.py` and Python 3.12.
3. In the app's **Secrets**, add:

```toml
GROQ_API_KEY = "..."
TAVILY_API_KEY = "..."
DAILY_RUN_LIMIT = "30"
```

The SQLite cache is stored on the app's local disk and resets when the app restarts.

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | | API key for Groq LLM inference |
| `TAVILY_API_KEY` | Yes | | API key for Tavily web search |
| `DAILY_RUN_LIMIT` | No | `30` | Max uncached pipeline runs per day |
| `CACHE_TTL_HOURS` | No | `24` | How long a cached report stays valid |
| `CACHE_DB` | No | `.cache/research.db` | SQLite cache file location |

## Troubleshooting

| Issue | Likely Cause | Fix |
|---|---|---|
| `AuthenticationError` from Groq | Missing/invalid `GROQ_API_KEY` | Check `.env` is loaded and the key is correct |
| "Daily run limit reached" | `DAILY_RUN_LIMIT` hit | Wait a day, raise the limit, or search a topic that is already cached |
| Empty or irrelevant search results | Tavily rate limit or vague topic | Narrow the topic string, check Tavily quota |
| Scraped content is empty | Site blocks scrapers or uses JS rendering | BeautifulSoup can't render JS; try another topic or add a headless-browser fallback |
| Report cuts off mid-sentence | Scraped content is truncated at 3,000 characters | Raise the limit in `tools.py` |
| `multi_cell() got an unexpected keyword argument 'new_x'` | Old `fpdf` package installed instead of `fpdf2` | `pip uninstall fpdf fpdf2 -y` then `pip install "fpdf2>=2.8"` |
| Evaluation runs fail with rate-limit errors | Groq limits | Increase `--sleep` |

## Roadmap

- [x] Caching layer to avoid re-searching the same topic
- [x] PDF export
- [x] Tests, lint and CI
- [x] Evaluation harness (latency, URL grounding, critic scores)
- [ ] Scrape several sources instead of only the top result
- [ ] Build the source list in code instead of asking the LLM to list URLs
- [ ] Critic feedback loop: rewrite the report when the score is low
- [ ] Call search and scrape tools directly instead of through agents
- [ ] JSON output
- [ ] Swap-in support for other LLM providers (OpenAI, Anthropic)

## Contributing

Contributions are welcome. Please open an issue to discuss significant changes before submitting a pull request.

## Notes

- Requires Python >= 3.12.
- The scraper truncates page content to 3,000 characters to keep context manageable.
- Scraped web text is passed to the LLM as-is, so treat reports as drafts and check important claims against the cited sources.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
