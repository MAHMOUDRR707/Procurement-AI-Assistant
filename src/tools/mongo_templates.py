"""
MongoDB Aggregation Pipeline Templates

This module provides pre-built MongoDB aggregation pipelines for common procurement queries.
All pipelines use a normalization stage (_coercion_stage) to handle various data formats
from the CSV import (dates, amounts with currency symbols, etc.).

Query Functions:
- total_orders_by_period: Count orders in a date range
- top_spending_quarter: Find highest spending quarter in a fiscal year
- most_frequent_line_items: Get most common line items (optionally filtered by date)
- top_vendor_spend: Get top vendors by spending in a date range
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from src.config import load_settings

# Load schema configuration
_s = load_settings()
DF = _s.schema.date_field  # Date field name (e.g., "Creation Date")
AF = _s.schema.amount_field  # Amount field name (e.g., "Total Price")
DESC = _s.schema.desc_field  # Description field name (e.g., "Item Description")
VENDOR = _s.schema.vendor_field  # Vendor field name (e.g., "Supplier Name")
CURR = _s.schema.currency_symbol  # Currency symbol (e.g., "$")
DATE_FMT = _s.schema.date_format  # Date format (e.g., "%m/%d/%Y")

def _coercion_stage() -> List[Dict[str, Any]]:
    """
    Create MongoDB aggregation pipeline stages to normalize raw CSV data.
    
    This stage handles data type conversions and cleaning:
    - Dates: Converts string dates to Date objects (handles empty strings)
    - Amounts: Removes currency symbols and commas, converts to Double
    - Descriptions: Converts to strings, handles nulls
    - Vendors: Converts to strings, handles nulls
    
    Returns:
        List of MongoDB aggregation pipeline stages for data normalization
        
    Note:
        Uses $getField to safely access fields that may contain special characters
        in their names (like spaces in "Creation Date")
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

def total_orders_by_period(start: str, end: str) -> List[Dict[str, Any]]:
    """
    Count total orders in a date range.
    
    Args:
        start: Start date in YYYY-MM-DD format
        end: End date in YYYY-MM-DD format
        
    Returns:
        MongoDB aggregation pipeline that returns count of orders
        
    Example:
        Pipeline returns: [{"total_orders": 12345}]
    """
    return [
        *_coercion_stage(),
        # Filter documents within date range
        {"$match": {
            "norm_date": {
                "$gte": datetime.fromisoformat(start),
                "$lte": datetime.fromisoformat(end)
            }
        }},
        # Count matching documents
        {"$count": "total_orders"}
    ]

def top_spending_quarter(fiscal_year: int) -> List[Dict[str, Any]]:
    """
    Find the quarter with highest spending in a fiscal year.
    
    Args:
        fiscal_year: Fiscal year as integer (e.g., 2013)
        
    Returns:
        MongoDB aggregation pipeline that returns quarter number and total spend
        
    Example:
        Pipeline returns: [{"_id": 3, "total_spend": 123456.78}]
        
    Note:
        Quarters are calculated as: Q1=1, Q2=2, Q3=3, Q4=4
        Quarter is determined by: ceil(month / 3)
    """
    return [
        *_coercion_stage(),
        # Calculate fiscal year and quarter from date
        {"$addFields": {
            "fy": {"$year": "$norm_date"},
            "fq": {"$ceil": {"$divide": [{"$month": "$norm_date"}, 3]}}
        }},
        # Filter to specific fiscal year
        {"$match": {"fy": int(fiscal_year)}},
        # Group by quarter and sum spending
        {"$group": {
            "_id": "$fq",
            "total_spend": {"$sum": "$norm_amount"}
        }},
        # Sort by spending (descending)
        {"$sort": {"total_spend": -1}},
        # Return only top quarter
        {"$limit": 1}
    ]

def most_frequent_line_items(
    limit: int = 10,
    start: Optional[str] = None,
    end: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Find most frequently ordered line items, optionally filtered by date range.
    
    Args:
        limit: Maximum number of results to return (default: 10)
        start: Optional start date in YYYY-MM-DD format
        end: Optional end date in YYYY-MM-DD format
        
    Returns:
        MongoDB aggregation pipeline that returns item descriptions and counts
        
    Example:
        Pipeline returns: [{"_id": "Item Name", "count": 123}, ...]
    """
    pipe = [*_coercion_stage()]
    
    # Filter out null/empty descriptions (required for accurate grouping)
    pipe += [{"$match": {
        "norm_desc": {
            "$ne": None,
            "$ne": "",
            "$exists": True
        }
    }}]
    
    # Apply date filter if provided
    if start and end:
        pipe += [{"$match": {
            "norm_date": {
                "$gte": datetime.fromisoformat(start),
                "$lte": datetime.fromisoformat(end)
            }
        }}]
    
    # Group by description and count occurrences
    pipe += [
        {"$group": {
            "_id": "$norm_desc",
            "count": {"$sum": 1}
        }},
        # Sort by count (descending)
        {"$sort": {"count": -1}},
        # Limit results
        {"$limit": int(limit)}
    ]
    
    return pipe

def top_vendor_spend(start: str, end: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Find top vendors by total spending in a date range.
    
    Args:
        start: Start date in YYYY-MM-DD format
        end: End date in YYYY-MM-DD format
        limit: Maximum number of vendors to return (default: 10)
        
    Returns:
        MongoDB aggregation pipeline that returns vendor names and total spending
        
    Example:
        Pipeline returns: [{"_id": "Vendor Name", "total_spend": 123456.78}, ...]
    """
    return [
        *_coercion_stage(),
        # Filter documents within date range
        {"$match": {
            "norm_date": {
                "$gte": datetime.fromisoformat(start),
                "$lte": datetime.fromisoformat(end)
            }
        }},
        # Group by vendor and sum spending
        {"$group": {
            "_id": "$norm_vendor",
            "total_spend": {"$sum": "$norm_amount"}
        }},
        # Sort by total spend (descending)
        {"$sort": {"total_spend": -1}},
        # Limit to top N vendors
        {"$limit": int(limit)}
    ]
