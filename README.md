<img width="1200" height="664" alt="screenshot" src="https://github.com/user-attachments/assets/1ad59457-32f3-4279-8395-763b6efd4e8b" />

# AI Ticket Triage API

A FastAPI service that classifies support tickets into a category and urgency level. It works out of the box using deterministic rules and can optionally call an OpenAI-compatible chat-completions endpoint when an API key is configured.

## Why this project

It demonstrates a safe, bounded AI workflow: structured input, typed output, a deterministic fallback, and no autonomous external actions. This is a better first portfolio example than claiming to have built a fully autonomous multi-agent system.

## Features

- FastAPI endpoint and OpenAPI documentation
- Categories: `billing`, `access`, `technical`, `general`
- Priority: `low`, `normal`, `high`, `urgent`
- Rule-based mode requiring no API key
- Optional OpenAI-compatible provider via environment variables
- Fallback to deterministic rules on provider errors
- Tests for category, urgency, fallback, and validation

## Run locally

```bash
python -m venv .venv
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Example request

```bash
curl -X POST http://127.0.0.1:8000/triage \
  -H 'Content-Type: application/json' \
  -d '{"ticket_id":"T-100","subject":"Cannot log in","message":"I am locked out and the reset link has expired."}'
```

## Enable an OpenAI-compatible provider (optional)

Copy `.env.example` to `.env` and set `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`. Export these variables in your shell before starting the API. Do not commit `.env` or any real API key.

The provider is optional. If it is not configured, or if the remote call fails, the API uses the rules-based classifier. The demo deliberately does not execute suggested actions or send customer messages.

## Tests

```bash
pytest -q
```

## Production hardening ideas

Add authentication, request-size limits, PII redaction, rate limits, provider cost ceilings, prompt/version logging, human review for low-confidence classifications, and monitoring. Do not send confidential client tickets to an external model without explicit client approval and an appropriate data-processing agreement.
