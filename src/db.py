"""
MongoDB Database Connection Module

Provides centralized MongoDB client and collection handles.
All database connections should use these shared instances to avoid
creating multiple connections.
"""
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from src.config import load_settings

# Load MongoDB configuration
_settings = load_settings()
_m = _settings.mongo

# Create MongoDB client with authentication options
# Options may include: authSource, serverSelectionTimeoutMS, etc.
client = MongoClient(_m.uri, **(_m.options or {}))

# Database and collection handles used across the application
# These are lazy-loaded - actual connection happens on first use
db: Database = client[_m.db]
coll: Collection = db[_m.collection]
