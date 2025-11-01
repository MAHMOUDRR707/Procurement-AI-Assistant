# Thin wrapper around collection.aggregate for easy reuse/mocking
from src.db import coll

def run_aggregation(pipeline: list[dict]) -> list[dict]:
    return list(coll.aggregate(pipeline))
