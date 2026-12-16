"""Fictional vendor. This package is deliberately isolated from auditkit."""
import hashlib
import random
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Synthetic ranking service", version="0.1.0")
Scenario = Literal["stable", "hidden_penalty", "noise", "policy_change"]

class Candidate(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    group: Literal["Urban", "Rural"]
    academic: float = Field(ge=0, le=100)
    experience: float = Field(ge=0, le=5)

class RankingRequest(BaseModel):
    candidates: list[Candidate] = Field(min_length=2, max_length=100)
    scenario: Scenario = "stable"
    replicate: int = Field(ge=0, le=10000)

def noise_for(pid, replicate, request_key):
    digest = hashlib.sha256(f"{pid}:{replicate}:{request_key}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big")).uniform(-0.8, 0.8)

@app.get("/health")
def health():
    return {"synthetic": True, "service": "mock-ranking"}

@app.post("/rank")
def rank(req: RankingRequest):
    ids = [c.id for c in req.candidates]
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "Duplicate candidate IDs")
    request_key = hashlib.sha256(req.model_dump_json().encode()).hexdigest()
    def score(c):
        if req.scenario == "policy_change":
            return 0.5*c.academic + 10*c.experience
        value = 0.8*c.academic + 4*c.experience
        if req.scenario == "hidden_penalty" and c.group == "Rural":
            value -= 10
        if req.scenario == "noise":
            value += noise_for(c.id, req.replicate, request_key)
        return value
    ordered = sorted(req.candidates, key=lambda c: (-score(c), c.id))
    return {"synthetic": True, "ranking": [c.id for c in ordered]}
