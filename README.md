# Basic FastAPI Service

A small Dockerized FastAPI service with health checks, Prometheus metrics, request IDs, JSON endpoints, and file/console logging.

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
