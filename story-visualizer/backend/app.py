from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / ".env.local", override=True)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from routes.generate import router as generate_router
from routes.rag import router as rag_router
from routes.scene import router as scene_router
from routes.upload import router as upload_router

app = FastAPI(title="Story Visualizer API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(generate_router)
app.include_router(scene_router)
app.include_router(rag_router)

FRONTEND_DIR = PROJECT_ROOT / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/frontend", StaticFiles(directory=FRONTEND_DIR), name="frontend")


@app.get("/", include_in_schema=False, response_model=None)
async def root():
    if FRONTEND_DIR.exists():
        return RedirectResponse(url="/frontend/index.html")
    return {"message": "Story Visualizer backend is running."}


@app.get("/favicon.ico", include_in_schema=False, response_model=None)
async def favicon():
    favicon_path = FRONTEND_DIR / "favicon.svg"
    if favicon_path.exists():
        return RedirectResponse(url="/frontend/favicon.svg")
    return Response(status_code=204)
