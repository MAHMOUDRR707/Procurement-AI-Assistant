from src.config import load_settings
from pymongo import MongoClient

s = load_settings()
print("Loaded DB:", s.mongo.db, "Collection:", s.mongo.collection)


uri = s.mongo.uri.replace('mongodb://admin:123456@mongodb:', 'mongodb://admin:123456@localhost:')
print("Corrected URI:", uri)

client = MongoClient(uri, **(s.mongo.options or {}))
coll = client[s.mongo.db][s.mongo.collection]
print(s.mongo.uri)

print(" Connected with test URI!")
print("count:", coll.estimated_document_count())