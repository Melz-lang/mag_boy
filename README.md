# MagBoy

MagBoy is a research discovery web application for finding and analyzing scientific literature on magnesium oxide (MgO) nanoparticles.

It combines OpenAlex and Crossref search results with a semantic analysis layer powered by Ollama. The application can identify MgO nanoparticle studies, plant-mediated synthesis, plant sources and parts, morphology, particle size, and review articles.

## Features

- Search MgO nanoparticle literature by keyword, plant name, and starting year
- Retrieve papers from OpenAlex and Crossref
- Deduplicate and rank combined search results
- Analyze abstracts locally with the `qwen2.5:7b` Ollama model
- Detect plant-mediated synthesis and extract:
  - Scientific plant source
  - Plant part
  - Synthesis method
  - Morphology
  - Particle size range
  - Supporting evidence from the abstract
- Filter out review articles and papers not about MgO nanoparticles
- Cache search responses and semantic analysis results
- Display plant suggestions and research statistics in a browser interface

## Technology Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Literature APIs:** OpenAlex, Crossref
- **Semantic analysis:** Ollama with `qwen2.5:7b`
- **Semantic cache:** SQLite
- **Search cache:** JSON files
- **Frontend:** HTML, CSS, vanilla JavaScript

## Project Structure

```text
Magboy/
├── backend/
│   ├── main.py             # FastAPI application and academic search APIs
│   └── semantic_layer.py   # Ollama semantic analysis and SQLite cache
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── cache/                  # Cached Crossref/OpenAlex search responses
├── magboy_semantic.db      # Semantic analysis SQLite cache
└── requirements.txt.txt    # Python dependencies
```

## Prerequisites

- Python 3.10 or newer
- Ollama available locally
- Internet access for OpenAlex and Crossref searches

## Installation

From the project root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r .\requirements.txt.txt
```

Install and run Ollama, then download the model used by MagBoy:

```powershell
ollama pull qwen2.5:7b
ollama serve
```

Keep Ollama running while using semantic analysis features.

## Running the Application

Activate the virtual environment if needed, then start the FastAPI server:

```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Open:

- Application: <http://127.0.0.1:8000>
- Swagger API documentation: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Check server status and version |
| `GET` | `/api/suggestions?q=<text>` | Get matching plant suggestions |
| `GET` | `/api/search` | Search and analyze academic literature |
| `POST` | `/api/analyze` | Analyze one title and abstract |
| `POST` | `/api/analyze-bulk` | Analyze up to 100 paper objects |

### Search Parameters

`GET /api/search` accepts:

- `plant` — optional plant name filter
- `query` — custom search query; defaults to `magnesium oxide nanoparticles`
- `year_from` — earliest year, from 1900 to 2100
- `pages` — number of result pages per source, from 1 to 5

Example:

```text
http://127.0.0.1:8000/api/search?plant=Moringa%20oleifera&year_from=2020&pages=2
```

Example health check:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"
```

## Ollama Configuration

The semantic layer currently uses these defaults:

```text
Ollama URL: http://127.0.0.1:11434/api/generate
Model: qwen2.5:7b
```

They can be changed in `backend/semantic_layer.py`.

## Caching

- Search responses are cached for seven days in `cache/`.
- Semantic paper analysis is stored in `magboy_semantic.db` in the `semantic_results` table.
- Cached entries are reused when the same paper identifier is requested again.

Delete the cache directory or semantic database to force fresh retrieval or analysis.

## Troubleshooting

### Ollama is not running

Start Ollama and verify its service:

```powershell
ollama list
ollama serve
```

Then confirm the model is installed:

```powershell
ollama pull qwen2.5:7b
```

### Port 8000 is already in use

Stop the existing server or choose another port:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

Update the `API` value in `frontend/app.js` when using a port other than `8000`.

### Module import error

Run the server from the project root and ensure the virtual environment is active:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r .\requirements.txt.txt
```
