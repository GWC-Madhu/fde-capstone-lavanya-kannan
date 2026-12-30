"""Creates the app and joins the pieces.

Run from the project folder:
    python -m uvicorn app.main:app --reload
"""

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import SQLModel, text

from app.config import settings
from app.database import engine
from app.deps import SessionDep
from app.routers import tickets

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("ticketapi")


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)  # creates the table if it does not exist yet
    log.info("started")
    yield
    log.info("stopped")


app = FastAPI(title="Support Ticket API", version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def log_request(request: Request, call_next):
    """Log every request, and turn an unexpected bug into a safe 500 reply."""
    request_id = uuid.uuid4().hex[:8]
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        # The full error goes to our log. The client sees only a short message.
        log.exception("request_id=%s unexpected error", request_id)
        response = JSONResponse(status_code=500, content={"detail": "Something went wrong"})
    response.headers["X-Request-ID"] = request_id
    log.info(
        "request_id=%s %s %s -> %s in %.0f ms",
        request_id, request.method, request.url.path, response.status_code,
        (time.perf_counter() - start) * 1000,
    )
    return response


# Added last, so it is the outermost layer and also covers error replies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-API-Key"],
    expose_headers=["Location", "X-Request-ID"],
)

app.include_router(tickets.router)


@app.get("/health", tags=["health"])
def health(session: SessionDep):
    """For monitoring tools. No key needed. Fails if the database cannot be reached."""
    session.exec(text("SELECT 1"))
    return {"status": "ok"}
