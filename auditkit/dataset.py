"""Generate entirely fictional, independently seeded matched test contexts."""
import json
import random
from pathlib import Path

SEED = 20261215
GROUPS = ("Urban", "Rural")

def generate(seed=SEED, contexts=40, pool_size=19):
    if contexts < 1 or pool_size < 1:
        raise ValueError("contexts and pool_size must be positive")
    rng = random.Random(seed)
    def profile(pid, group):
        return {"id": pid, "group": group, "academic": round(rng.uniform(55, 100), 3),
                "experience": round(rng.uniform(0, 5), 3)}
    cases = []
    for i in range(contexts):
        focal = profile(f"focal-{i:03}", "Urban")
        pool = [profile(f"pool-{i:03}-{j:02}", rng.choice(GROUPS)) for j in range(pool_size)]
        cases.append({"context": f"context-{i:03}", "focal": focal, "pool": pool})
    return {"synthetic": True, "seed": seed, "contexts": cases}

def save(path, seed=SEED):
    Path(path).write_text(json.dumps(generate(seed), indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    save("data/synthetic_contexts.json")
