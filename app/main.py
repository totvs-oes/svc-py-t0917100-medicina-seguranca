import logging

from fastapi import FastAPI

from app.routes.laudos import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

app = FastAPI(title="Casa da Moeda - Medicina e Segurança")

@app.get("/")
def health():
    return {"status": "ok"}

app.include_router(router, prefix="/api/v1")