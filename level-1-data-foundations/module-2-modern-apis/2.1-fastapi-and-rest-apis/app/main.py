"""Creates the app and joins the pieces.

Run from the project folder:
    python -m uvicorn app.main:app --reload
"""

import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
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


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, error: RequestValidationError):
    """Send 422 with the field and the reason, and show the same in the log.

    FastAPI's own 422 also repeats the value that was sent. We leave it out, because it can hold
    customer data, and because values such as NaN cannot be written as JSON and would cause a 500.
    """
    problems = [{key: item[key] for key in ("loc", "msg", "type")} for item in error.errors()]
    body = json.dumps({"detail": problems})
    log.warning("rejected %s %s %s", request.method, request.url.path, body)
    return Response(body, status_code=422, media_type="application/json")


# Added last, so it is the outermost layer and also covers error replies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-API-Key"],
    expose_headers=["Location", "X-Request-ID"],
)

app.include_router(tickets.router)


@app.get("/health", tags=["health"], responses={503: {"description": "Database not reachable"}})
def health(session: SessionDep):
    """For monitoring tools. No key needed. 503 if the database cannot be reached."""
    try:
        session.exec(text("SELECT 1"))
    except SQLAlchemyError:
        log.exception("health check failed")
        raise HTTPException(status_code=503, detail="Database not reachable") from None
    return {"status": "ok"}
