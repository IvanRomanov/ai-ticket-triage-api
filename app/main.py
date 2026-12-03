"""Bounded support-ticket triage API with deterministic fallback."""

from __future__ import annotations

import json
import os
from typing import Literal, Protocol

import httpx
from fastapi import FastAPI
from pydantic import BaseModel, Field

Category = Literal["billing", "access", "technical", "general"]
Priority = Literal["low", "normal", "high", "urgent"]


class TicketIn(BaseModel):
    ticket_id: str = Field(min_length=1, max_length=100)
    subject: str = Field(min_length=1, max_length=300)
    message: str = Field(min_length=1, max_length=10_000)


class TriageOut(BaseModel):
    ticket_id: str
    category: Category
    priority: Priority
    summary: str
    suggested_team: str
    provider: str


class Classifier(Protocol):
    async def classify(self, ticket: TicketIn) -> TriageOut: ...


class RulesClassifier:
    async def classify(self, ticket: TicketIn) -> TriageOut:
        text = f"{ticket.subject} {ticket.message}".lower()
        if any(word in text for word in ("refund", "invoice", "payment", "charged", "billing")):
            category: Category = "billing"
            team = "Billing Support"
        elif any(word in text for word in ("login", "log in", "password", "locked out", "access")):
            category = "access"
            team = "Account Support"
        elif any(word in text for word in ("error", "bug", "crash", "not working", "failed", "timeout")):
            category = "technical"
            team = "Technical Support"
        else:
            category = "general"
            team = "Customer Support"

        if any(word in text for word in ("data loss", "security breach", "fraud", "cannot access production")):
            priority: Priority = "urgent"
        elif any(word in text for word in ("blocked", "business stopped", "all users", "outage")):
            priority = "high"
        elif any(word in text for word in ("when possible", "minor", "question")):
            priority = "low"
        else:
            priority = "normal"

        summary = " ".join(ticket.message.split())[:180]
        return TriageOut(
            ticket_id=ticket.ticket_id,
            category=category,
            priority=priority,
            summary=summary,
            suggested_team=team,
            provider="rules",
        )


class OpenAICompatibleClassifier:
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def classify(self, ticket: TicketIn) -> TriageOut:
        prompt = (
            "Classify this support ticket. Return JSON only with keys category, priority, summary, suggested_team. "
            "category must be billing/access/technical/general; priority must be low/normal/high/urgent. "
            "Do not propose or execute actions.\n"
            + json.dumps(ticket.model_dump(), ensure_ascii=False)
        )
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
        return TriageOut(
            ticket_id=ticket.ticket_id,
            category=data["category"],
            priority=data["priority"],
            summary=str(data["summary"])[:180],
            suggested_team=str(data["suggested_team"])[:100],
            provider="llm",
        )


def create_app(classifier: Classifier | None = None) -> FastAPI:
    app = FastAPI(title="AI Ticket Triage API", version="1.0.0")
    rules = RulesClassifier()
    if classifier is not None:
        selected: Classifier = classifier
    elif os.getenv("LLM_API_KEY"):
        selected = OpenAICompatibleClassifier(
            api_key=os.environ["LLM_API_KEY"],
            base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        )
    else:
        selected = rules

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/triage", response_model=TriageOut)
    async def triage(ticket: TicketIn) -> TriageOut:
        try:
            return await selected.classify(ticket)
        except Exception:
            fallback = await rules.classify(ticket)
            return fallback.model_copy(update={"provider": "rules_fallback"})

    return app


app = create_app()
