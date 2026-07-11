# Basic FastAPI Service

A small Dockerized FastAPI service with health checks, Prometheus metrics, request IDs, JSON endpoints, file/console logging, and Jaeger tracing. Jaeger is managed separately from this application.

## Start the application

```bash
docker compose up --build
```

The API is available at `http://localhost:5000`.

Interactive API documentation:

- Swagger UI: `http://localhost:5000/docs`
- ReDoc: `http://localhost:5000/redoc`

## Endpoints

```bash
curl http://localhost:5000/health
curl http://localhost:5000/metrics
curl http://localhost:5000/fast/alice
curl http://localhost:5000/fast/alice/profile
curl http://localhost:5000/numbers/100
```

You may supply your own request ID:

```bash
curl -H 'X-Request-ID: demo-123' http://localhost:5000/fast/alice
```

The response also includes the request ID in the `X-Request-ID` response header.

## Tracing configuration

The application does not start Jaeger. It exports traces to an independently managed
Jaeger collector (or OpenTelemetry Collector) through these environment variables:

```text
OTEL_SERVICE_NAME=fastapi-basic-app
OTEL_EXPORTER_OTLP_ENDPOINT=localhost:4317
OTEL_EXPORTER_OTLP_INSECURE=true
```

When using Compose, the endpoint defaults to `host.docker.internal:4317`, which
reaches a Jaeger container publishing OTLP gRPC port `4317` on the Docker host.
Override it for a remote collector:

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=jaeger.example.internal:4317 docker compose up --build
```

After making a request to an API endpoint, open your independently managed Jaeger UI,
select `fastapi-basic-app`, and click **Find Traces**.

`/health` and `/metrics` are intentionally excluded from tracing to avoid noisy
readiness and scraping spans.

## Logging

Logs are written to both standard output and:

```text
./log/app.log
```

The Compose bind mount preserves the log file on the host.

## Stop the application

```bash
docker compose down
```
