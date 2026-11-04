# Rawabi Meeting Actions

Turns a meeting recording or transcript into an action list: who does what, by when. A simulated business case (roadmap project P4), built step by step.

**Status:** design closed 2026-10-24. Coding in progress. Piece 1 (the meeting link parser) is done and tested. The design is in the Obsidian note "Rawabi Meeting Actions Design Record".

## Stack

- Python 3.13, managed with `uv`
- Pydantic v2 (schemas and settings)
- PostgreSQL 17 in Docker (development)
- Planned: FastAPI, GPT-4.1 mini with a Gemini fallback, hosted Whisper for audio, DeepEval and LangSmith for evaluation

## Project layout

| Path | Contents |
|---|---|
| `app/core/` | `config.py` (settings), `logging.py` (structured JSON logging) |
| `app/ingestion/` | `meeting_ref.py`: turns a meeting link or bare id into a meeting id |
| `app/schemas/` | Pydantic schemas (one per boundary) |
| `app/graph/` | Pipeline nodes (not started) |
| `tests/` | pytest tests |
| `eval/` | Labelled test meetings (`mN.txt` and `mN.expected.json`) |
| `compose.yaml` | The PostgreSQL container |

## Setup

1. Install dependencies: `uv sync`
2. Copy `.env.example` to `.env` and fill in the values. Never commit `.env`.
3. Start the database: `docker compose up -d`

Settings read from `.env`: LangSmith (key, endpoint, tracing, project), OpenAI (key, two model names), Gemini (key, two model names), `DATABASE_URL`. The `POSTGRES_*` values are read by Docker Compose.

## Run the tests

```
uv run pytest
```

## The meeting link parser

`meeting_id_parser(meeting_ref)` in `app/ingestion/meeting_ref.py` takes a Google Meet link or a bare id and returns the lowercase id, for example `abc-defg-hij`. It does no network calls.

It accepts:
- `https://meet.google.com/abc-defg-hij`, with a query string, a fragment or later path segments (they are ignored)
- a bare id, in any case, with surrounding whitespace

It rejects, each with its own error:

| Error | When |
|---|---|
| `WrongScheme` | a scheme is present and is not `https` (`http`, `javascript`, `ftp`) |
| `WrongHostName` | the host is not exactly `meet.google.com` (includes a port and look-alike hosts) |
| `InvalidPath` | no id in the first path segment, a wrong shape, a no-scheme input that is not a bare id, a control character anywhere, or a malformed URL |

All three are subclasses of `ValueError`. The check for control characters runs before `urlparse`, because `urlparse` silently deletes tab, CR and LF.

## Database commands

| Command | What it does | Data kept? |
|---|---|---|
| `docker compose stop` | Stops the container | Yes |
| `docker compose start` | Starts it again | Yes |
| `docker compose down` | Removes the container | Yes, the volume stays |
| `docker compose down -v` | Removes the container and the volume | No, this deletes all the data |

The database listens on `127.0.0.1:5432` only.
