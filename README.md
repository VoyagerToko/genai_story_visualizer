# GenAI Story Visualizer

Turn any story into a gallery of AI-generated scene images.  
Upload a book or story file, highlight a passage, and the app structures it into visual scenes and renders each one with a diffusion model.

---

## How it works

```
Story file (PDF / TXT)
        │
        ▼
  Text extraction
        │
        ▼
  Chunking + Embedding  ──►  FAISS vector store
        │
   (on /visualize)
        │
        ▼
  RAG retrieval (semantic + lexical)
        │
        ▼
  LLM scene structuring  (Llama 3.1 / any OpenAI-compatible endpoint)
        │    ┌ characters, environment, mood, actions, camera
        ▼
  Prompt builder
        │
        ▼
  Diffusion image generation  (FLUX / any compatible endpoint)
        │
        ▼
  Browser gallery
```

The backend is a **FastAPI** application; the frontend is a plain HTML + JavaScript single-page app served by the same process.

---

## Features

- Upload **PDF or plain-text** story files
- **RAG pipeline** — semantic search with FAISS + lexical Sørensen-Dice fallback, so relevant passages always inform image prompts
- **LLM scene structuring** — extracts characters, setting, mood, actions and camera angle from the selected text; falls back to a heuristic extractor when no LLM endpoint is configured
- **Diffusion image generation** — supports direct FLUX API calls, OpenAI-compatible `/images/generations` endpoints, or falls back to [Pollinations.ai](https://pollinations.ai) so images are always produced
- **Three art styles** — Cinematic, Realistic, Anime (selectable in the UI)
- **24-hour image cache** — identical prompts never hit the diffusion API twice
- Interactive **text viewer** — highlight any passage and click *Visualize Selection*

---

## Requirements

- Python 3.10+
- (Optional) NVIDIA NeMo embedding service
- (Optional) An OpenAI-compatible LLM endpoint (e.g. NVIDIA NIM, Ollama, vLLM)
- (Optional) A FLUX-compatible image generation endpoint

All three external services are optional — the app ships with local fallbacks for each one.

---

## Quick start

```bash
# 1. Clone
git clone https://github.com/VoyagerToko/genai_story_visualizer.git
cd genai_story_visualizer/story-visualizer

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env — see the Configuration section below

# 5. Run the server
cd backend
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

---

## Configuration

Copy `.env.example` to `.env` inside `story-visualizer/` and fill in the values you need.

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Runtime environment |
| `APP_HOST` | `127.0.0.1` | Bind address |
| `APP_PORT` | `8000` | Bind port |
| **Embeddings** | | |
| `NEMO_EMBED_ENDPOINT` | *(empty)* | NeMo embedding service base URL |
| `NEMO_EMBED_MODEL` | `nvidia/nv-embedqa-e5-v5` | Embedding model name |
| `NEMO_API_KEY` | *(empty)* | API key for the embedding service |
| **LLM scene structuring** | | |
| `LLM_SCENE_ENDPOINT` | *(empty)* | OpenAI-compatible chat completions endpoint |
| `LLM_API_KEY` | *(empty)* | API key for the LLM service |
| `LLM_SCENE_MODEL` | `meta/llama-3.1-70b-instruct` | Model name to request |
| **Diffusion (FLUX)** | | |
| `FLUX_API_URL` | *(empty)* | FLUX / OpenAI image generation endpoint |
| `FLUX_MODEL` | `black-forest-labs/flux.1-dev` | Model name to request |
| `FLUX_API_KEY` | *(empty)* | API key (also checks `NVIDIA_API_KEY`) |
| `FLUX_MODE` | `base` | Generation mode passed to direct FLUX APIs |
| `FLUX_WIDTH` | `1024` | Output image width in pixels |
| `FLUX_HEIGHT` | `768` | Output image height in pixels |
| `FLUX_STEPS` | `30` | Diffusion steps |
| `FLUX_CFG_SCALE` | `3.5` | Guidance / CFG scale |
| `FLUX_SEED` | `0` | Seed (`0` = random) |
| `FLUX_NEGATIVE_PROMPT` | *(empty)* | Negative prompt passed to direct FLUX APIs |

When `FLUX_API_URL` is not set, images are fetched from [Pollinations.ai](https://pollinations.ai) — no key required.

---

## API reference

The interactive docs are available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) once the server is running.

| Method | Path | Description |
|---|---|---|
| `POST` | `/upload` | Upload a PDF or TXT file; returns `book_id`, extracted text and chunk count |
| `POST` | `/visualize` | Accepts selected text + style; returns scenes and image URLs |
| `GET` | `/scene/{scene_id}` | Retrieve a previously generated scene by ID |
| `POST` | `/rag/retrieve` | Debug endpoint — run a RAG query and inspect the retrieved chunks |

---

## Project structure

```
story-visualizer/
├── backend/
│   ├── app.py                  # FastAPI app, CORS, static file mount
│   ├── routes/
│   │   ├── upload.py           # POST /upload
│   │   ├── generate.py         # POST /visualize
│   │   ├── scene.py            # GET  /scene/{id}
│   │   └── rag.py              # POST /rag/retrieve
│   ├── services/
│   │   ├── rag_service.py      # Ingest + hybrid retrieval
│   │   ├── embedding_service.py# NeMo embed (local fallback)
│   │   ├── llm_service.py      # Scene structuring (local fallback)
│   │   ├── diffusion_service.py# FLUX image generation (Pollinations fallback)
│   │   └── prompt_builder.py   # Assembles the final image prompt
│   ├── db/
│   │   ├── vector_store.py     # FAISS wrapper
│   │   └── metadata_store.py   # In-memory book / chunk / scene store
│   ├── models/
│   │   └── schemas.py          # Pydantic request / response models
│   └── utils/
│       ├── parser.py           # PDF + TXT extraction (PyMuPDF / pdfplumber)
│       ├── chunking.py         # Sentence-aware text splitter
│       └── cache.py            # TTL + size-bounded cache
├── frontend/
│   ├── index.html
│   ├── app.js
│   ├── components/             # Upload, viewer, scenes UI components
│   ├── styles.css
│   └── favicon.svg
├── data/                       # Persisted data (git-ignored)
├── requirements.txt
└── .env.example
```

---

## License

This project is provided as-is for educational and research purposes.
