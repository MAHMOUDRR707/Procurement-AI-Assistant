# Centralized Mongo client/collection handle
from pymongo import MongoClient
from src.config import load_settings

_settings = load_settings()
_m = _settings.mongo

# Allow additional options (e.g., authSource) passed via "options"
client = MongoClient(_m.uri, **(_m.options or {}))

# Database/collection handles used across the app
db = client[_m.db]
coll = db[_m.collection]
