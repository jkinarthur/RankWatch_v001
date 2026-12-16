"""Audit-side API adapter: no imports from the vendor package."""
import httpx

class RankingClient:
    def __init__(self, client):
        self.client = client
    def rank(self, candidates, scenario, replicate):
        response = self.client.post("/rank", json={"candidates": candidates,
                                    "scenario": scenario, "replicate": replicate})
        response.raise_for_status()
        body = response.json()
        ranking = body.get("ranking")
        expected = {c["id"] for c in candidates}
        if body.get("synthetic") is not True or not isinstance(ranking, list) or len(ranking) != len(expected) or set(ranking) != expected:
            raise ValueError("Invalid or incomplete ranking response; audit stopped.")
        return ranking

def connect():
    # Deliberately restricted to the local, fictional service.
    transport = httpx.Client(base_url="http://127.0.0.1:8000", timeout=10, trust_env=False)
    return transport
