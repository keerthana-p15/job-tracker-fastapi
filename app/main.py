from contextlib import asynccontextmanager
from fastapi import FastAPI

from .database import Base, engine
from .routers import applications, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Job Application Tracker API", version="1.0.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(applications.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
