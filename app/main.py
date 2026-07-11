import logging
import os
import random
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

LOG_DIR = Path("log")
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("fastapi_app")
logger.setLevel(logging.INFO)
logger.propagate = False

formatter = logging.Formatter(
    "%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s"
)

if not logger.handlers:
    file_handler = logging.FileHandler(LOG_DIR / "app.log")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
)


def configure_tracing() -> TracerProvider:
    """Configure OTLP trace export to Jaeger (or another OTLP-compatible backend)."""
    resource = Resource.create(
        {
            SERVICE_NAME: os.getenv("OTEL_SERVICE_NAME", "fastapi-basic-app"),
            SERVICE_VERSION: "1.0.0",
            "deployment.environment": os.getenv("APP_ENV", "development"),
        }
    )
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "localhost:4317"),
        insecure=os.getenv("OTEL_EXPORTER_OTLP_INSECURE", "true").lower()
        in {"true", "1", "yes"},
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return provider


tracer_provider = configure_tracing()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Application starting", extra={"request_id": "system"})
    yield
    logger.info("Application shutting down", extra={"request_id": "system"})
    tracer_provider.shutdown()


app = FastAPI(
    title="Basic FastAPI Service",
    version="1.0.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app, excluded_urls="/health,/metrics")


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    started_at = time.perf_counter()
    route_path = request.url.path

    try:
        response = await call_next(request)
    except Exception:
        duration = time.perf_counter() - started_at
        REQUEST_COUNT.labels(request.method, route_path, "500").inc()
        REQUEST_LATENCY.labels(request.method, route_path).observe(duration)
        logger.exception(
            "%s %s failed in %.4fs",
            request.method,
            route_path,
            duration,
            extra={"request_id": request_id},
        )
        return JSONResponse(
            status_code=500,
            content={"request_id": request_id, "detail": "Internal server error"},
            headers={"X-Request-ID": request_id},
        )

    duration = time.perf_counter() - started_at
    REQUEST_COUNT.labels(request.method, route_path, str(response.status_code)).inc()
    REQUEST_LATENCY.labels(request.method, route_path).observe(duration)

    logger.info(
        "%s %s status=%s duration=%.4fs",
        request.method,
        route_path,
        response.status_code,
        duration,
        extra={"request_id": request_id},
    )

    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/metrics", include_in_schema=False)
async def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/fast/{name}")
async def fast_by_name(name: str, request: Request) -> dict[str, str]:
    return {
        "request_id": request.state.request_id,
        "name": name,
    }


@app.get("/fast/{name}/{details}")
async def fast_with_details(name: str, details: str, request: Request) -> dict[str, str | int]:
    return {
        "request_id": request.state.request_id,
        "name": name,
        "details": details,
        "random_details": random.randint(1, 10_000),
    }


@app.get("/numbers/{number}")
async def numbers(number: int, request: Request) -> dict[str, int | str]:
    return {
        "request_id": request.state.request_id,
        "number": number,
        "random_number": random.randint(1, max(number, 1)),
    }
