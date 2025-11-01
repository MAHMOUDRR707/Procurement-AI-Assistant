#!/bin/bash
# Setup script for MongoDB and data import
# Make sure to set environment variables before running this script

echo "🚀 Starting MongoDB containers..."
docker compose up -d

echo "⏳ Waiting for MongoDB to be ready..."
sleep 5

echo "📦 Copying CSV file to container..."
docker cp data/PURCHASEORDERDATAEXTRACT2012-2015_0.csv ca-mongo:/tmp/large_purchases.csv

echo "📥 Importing data into MongoDB..."
docker exec ca-mongo mongoimport \
  --username "${MONGO_ROOT_USERNAME}" \
  --password "${MONGO_ROOT_PASSWORD}" \
  --authenticationDatabase admin \
  --db "${MONGO_DB_NAME:-ca_procurement}" \
  --collection "${MONGO_DB_COLL:-purchases}" \
  --type csv \
  --headerline \
  /tmp/large_purchases.csv

echo " Setup complete!"
echo " MongoDB is running on port ${MONGO_PORT:-8006}"
echo " Mongo Express UI available at http://localhost:8081"