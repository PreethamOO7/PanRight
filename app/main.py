
from fastapi import FastAPI
from app.api.scripts import router as scripts_router
from app.api.evaluation import router as evaluation_router

app = FastAPI(
    title="Script Intelligence API",
    description="Script and pitch deck analysis platform",
    version="0.1.0"
)

app.include_router(scripts_router)

app.include_router(evaluation_router)

@app.get("/health")
def health():
    return {"status": "healthy"}
