
from fastapi import FastAPI
from app.api.scripts import router as scripts_router
from app.api.evaluation import router as evaluation_router
from app.api.scene_facts import router as scene_facts_router
from app.api.fingerprint import router as fingerprint_router
from app.api.production_risk import router as production_risk_router
from app.api.script_chat import router as script_chat_router
from app.api.signup import router as signup_router
from app.api.auth import router as auth_router

app = FastAPI(
    title="Script Intelligence API",
    description="Script and pitch deck analysis platform",
    version="0.1.0"
)

app.include_router(scripts_router)
app.include_router(scene_facts_router)
app.include_router(evaluation_router)
app.include_router(fingerprint_router)
app.include_router(production_risk_router)
app.include_router(script_chat_router)
app.include_router(signup_router)
app.include_router(auth_router)

@app.get("/health")
def health():
    return {"status": "healthy"}
