# Random Quote API

FastAPI service that returns a **random quote** (with author) on every call,
serving data from the hosted `quotes_filtered.json` file on the Hack Club CDN.

## Endpoints

| Method | Path      | Auth            | Description                        |
|--------|-----------|-----------------|------------------------------------|
| GET    | `/quote`  | `api-key` header| One random quote, every call       |
| GET    | `/`       | none            | API info / discovery               |
| GET    | `/health` | none            | Liveness check                     |

`/quote` accepts the key in either the `api-key` or `x-api-key` header.

### Example

```bash
curl https://your-app.vercel.app/quote -H "api-key: YOUR_KEY"
```

```json
{"quote": "Good timber does not grow with ease; ...", "author": "J. Willard Marriott"}
```

Missing/incorrect key → `401`. Upstream CDN unreachable and no cache → `503`.

## Configuration (environment variables)

| Variable            | Default   | Purpose                                   |
|---------------------|-----------|-------------------------------------------|
| `API_KEY`           | `changeme`| Key clients must send in the header       |
| `QUOTES_URL`        | CDN URL   | Location of the quotes JSON               |
| `CACHE_TTL_SECONDS` | `3600`    | How long quotes stay cached in memory     |

## Run locally

```bash
pip install -r requirements.txt
API_KEY=devkey uvicorn api.index:app --port 8000
# then:
curl http://127.0.0.1:8000/quote -H "api-key: devkey"
```

## Deploy to Vercel

1. Push this folder to a Git repo (or use `vercel deploy` from this folder).
2. In the project settings add the env var `API_KEY` (targets: Production, Preview, Development).
3. Deploy — `vercel.json` rewrites all paths to the FastAPI function in `api/index.py`.

The Python runtime reads `requirements.txt` automatically; framework is auto-detected as FastAPI/Python.
