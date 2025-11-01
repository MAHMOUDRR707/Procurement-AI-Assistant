"""
MongoDB Query Runner

Thin wrapper around MongoDB aggregation for easy testing and mocking.
Provides a single entry point for executing aggregation pipelines.
"""
from typing import List, Dict, Any
from src.db import coll


def run_aggregation(pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Execute a MongoDB aggregation pipeline.
    
    Args:
        pipeline: List of MongoDB aggregation pipeline stages
        
    Returns:
        List of result documents from the aggregation
        
    Raises:
        pymongo.errors.OperationFailure: If aggregation fails
        Exception: For other errors (connection, etc.)
        
    Example:
        pipeline = [{"$match": {...}}, {"$group": {...}}]
        results = run_aggregation(pipeline)
    """
    if not pipeline or not isinstance(pipeline, list):
        raise ValueError("Pipeline must be a non-empty list of pipeline stages")
    
    return list(coll.aggregate(pipeline))
