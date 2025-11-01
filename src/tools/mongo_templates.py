# src/tools/mongo_templates.py
from datetime import datetime
from src.config import load_settings

_s = load_settings()
DF = _s.schema.date_field
AF = _s.schema.amount_field
DESC = _s.schema.desc_field
VENDOR = _s.schema.vendor_field
CURR = _s.schema.currency_symbol
DATE_FMT = _s.schema.date_format

def _coercion_stage():
    """
    Normalizes raw CSV columns into:
      norm_date   : Date
      norm_amount : Double
      norm_desc   : String
      norm_vendor : String
    Safely accesses raw fields via $getField to avoid invalid "$" paths.
    """
    return [
        {"$addFields": {
            "_raw_amount": {"$getField": {"field": AF, "input": "$$ROOT"}},
            "_raw_desc":   {"$getField": {"field": DESC, "input": "$$ROOT"}},
            "_raw_vendor": {"$getField": {"field": VENDOR, "input": "$$ROOT"}},
            "_raw_date":   {"$getField": {"field": DF, "input": "$$ROOT"}},
        }},
        {"$addFields": {
            "norm_desc":   {"$cond": [{"$eq": ["$_raw_desc", None]}, None, {"$toString": "$_raw_desc"}]},
            "norm_vendor": {"$cond": [{"$eq": ["$_raw_vendor", None]}, None, {"$toString": "$_raw_vendor"}]},
        }},
        {"$addFields": {
            "_amount_str": {
                "$cond": [
                    {"$and": [
                        {"$ne": ["$_raw_amount", None]},
                        {"$ne": ["$_raw_amount", ""]},
                        {"$not": [{"$isNumber": "$_raw_amount"}]}
                    ]},
                    {"$replaceAll": {
                        "input": {"$replaceAll": {"input": {"$toString":"$_raw_amount"}, "find": {"$literal": CURR}, "replacement": ""}},
                        "find": ",", "replacement": ""
                    }},
                    {"$cond": [
                        {"$isNumber": "$_raw_amount"},
                        {"$toString": "$_raw_amount"},
                        None
                    ]}
                ]
            }
        }},
        {"$addFields": {
            "norm_amount": {
                "$cond": [
                    {"$and": [
                        {"$ne": ["$_amount_str", None]},
                        {"$ne": ["$_amount_str", ""]}
                    ]},
                    {"$toDouble": {
                        "$ifNull": [
                            {"$toDouble": {"$trim": {"input": "$_amount_str"}}},
                            0
                        ]
                    }},
                    None
                ]
            }
        }},
        {"$addFields": {
            "norm_date": {
                "$cond": [
                    {
                        "$and": [
                            {"$eq": [{"$type": "$_raw_date"}, "string"]},
                            {"$ne": ["$_raw_date", ""]},
                            {"$ne": ["$_raw_date", None]}
                        ]
                    },
                    {"$dateFromString": {
                        "dateString": "$_raw_date",
                        "format": DATE_FMT,
                        "onError": None, "onNull": None
                    }},
                    {"$cond": [
                        {"$eq": [{"$type": "$_raw_date"}, "date"]},
                        "$_raw_date",
                        None
                    ]}
                ]
            }
        }},
    ]

def total_orders_by_period(start: str, end: str):
    return [
        *_coercion_stage(),
        {"$match": {"norm_date": {"$gte": datetime.fromisoformat(start), "$lte": datetime.fromisoformat(end)}}},
        {"$count": "total_orders"}
    ]

def top_spending_quarter(fiscal_year: int):
    return [
        *_coercion_stage(),
        {"$addFields": {
            "fy": {"$year": "$norm_date"},
            "fq": {"$ceil": {"$divide": [{"$month":"$norm_date"}, 3]}}
        }},
        {"$match": {"fy": int(fiscal_year)}},
        {"$group": {"_id": "$fq", "total_spend": {"$sum": "$norm_amount"}}},
        {"$sort": {"total_spend": -1}},
        {"$limit": 1}
    ]

def most_frequent_line_items(limit: int = 10, start: str | None = None, end: str | None = None):
    pipe = [*_coercion_stage()]
    if start and end:
        pipe += [{"$match": {"norm_date": {"$gte": datetime.fromisoformat(start), "$lte": datetime.fromisoformat(end)}}}]
    pipe += [
        {"$group": {"_id": "$norm_desc", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": int(limit)}
    ]
    return pipe

def top_vendor_spend(start: str, end: str, limit: int = 10):
    """
    Sum spend by vendor between [start, end], return Top-N.
    Uses normalized fields from _coercion_stage().
    """
    return [
        *_coercion_stage(),
        {"$match": {"norm_date": {
            "$gte": datetime.fromisoformat(start),
            "$lte": datetime.fromisoformat(end)
        }}},
        {"$group": {"_id": "$norm_vendor", "total_spend": {"$sum": "$norm_amount"}}},
        {"$sort": {"total_spend": -1}},
        {"$limit": int(limit)}
    ]
