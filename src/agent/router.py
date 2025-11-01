"""
AI Agent Router: Maps natural language queries to MongoDB aggregation pipelines.

This module provides two main functions:
- plan(): Uses LLM to interpret user queries and generate function calls
- execute(): Executes the planned queries and formats responses

The agent supports 4 main query types:
1. total_orders_by_period - Count orders in a date range
2. top_spending_quarter - Find highest spending quarter in a fiscal year
3. most_frequent_line_items - Get most common line items (optionally filtered by date)
4. top_vendor_spend - Get top vendors by spending in a date range
"""
import json
import logging
from datetime import datetime
from typing import Dict, Any
from groq import Groq
from src.config import load_settings
from src.tools import mongo_templates as mt
from src.tools.query_runner import run_aggregation

logger = logging.getLogger(__name__)

# Load configuration settings
_settings = load_settings()
client = Groq(api_key=_settings.llm.api_key)

# System prompt for LLM query planning
_SYSTEM = """You are a strict function planner that maps user questions about procurement data
to one of these functions and JSON arguments ONLY:

FUNCTIONS:
1) total_orders_by_period(start: YYYY-MM-DD, end: YYYY-MM-DD)
2) top_spending_quarter(fiscal_year: int)
3) most_frequent_line_items(limit: int=10, start?: YYYY-MM-DD, end?: YYYY-MM-DD)
4) top_vendor_spend(start: YYYY-MM-DD, end: YYYY-MM-DD, limit: int=10)

Return ONLY JSON object: {"intent": "...", "arguments": {...}} with no extra text.
If the user asks something else, use intent="fallback".

Note: Dataset covers years 2012-2015. Dates should be in YYYY-MM-DD format.
"""


def _validate_date_format(date_str: str) -> bool:
    """Validate that date string is in YYYY-MM-DD format."""
    try:
        datetime.fromisoformat(date_str)
        return True
    except (ValueError, TypeError):
        return False


def _validate_fiscal_year(year: Any) -> bool:
    """Validate that fiscal year is a reasonable integer (2012-2015)."""
    try:
        year_int = int(year)
        return 2012 <= year_int <= 2015
    except (ValueError, TypeError):
        return False


def plan(user_msg: str) -> Dict[str, Any]:
    """
    Ask the LLM to interpret user query and generate a function call plan.
    
    Args:
        user_msg: Natural language query from the user
        
    Returns:
        Dictionary with 'intent' and 'arguments' keys, or 'fallback' on error
    """
    # Input validation
    if not user_msg or not isinstance(user_msg, str) or not user_msg.strip():
        logger.warning("Empty or invalid user message")
        return {"intent": "fallback", "arguments": {}, "error": "Empty query"}
    
    try:
        # Prepare messages for LLM
        messages = [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": user_msg.strip()},
        ]
        
        # Call LLM API
        resp = client.chat.completions.create(
            model=_settings.llm.model_name,
            temperature=float(_settings.llm.temperature),
            messages=messages,
            top_p=1,
        )
        
        if not resp or not resp.choices or not resp.choices[0].message:
            logger.error("Invalid LLM response structure")
            return {"intent": "fallback", "arguments": {}, "error": "Invalid LLM response"}
        
        content = resp.choices[0].message.content.strip()
        
        # Try to parse JSON directly
        try:
            result = json.loads(content)
            logger.info(f"Successfully planned query: {result}")
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response as JSON: {content[:200]}")
            
            # Try to extract JSON from markdown code blocks
            if "```json" in content or "```" in content:
                try:
                    json_start = content.find("{")
                    json_end = content.rfind("}") + 1
                    if json_start >= 0 and json_end > json_start:
                        result = json.loads(content[json_start:json_end])
                        logger.info(f"Extracted JSON from markdown: {result}")
                        return result
                except json.JSONDecodeError:
                    pass
            
            return {"intent": "fallback", "arguments": {}, "error": str(e)}
    
    except Exception as e:
        logger.error(f"Error planning query: {str(e)}", exc_info=True)
        return {"intent": "fallback", "arguments": {}, "error": str(e)}

def execute(plan_dict: Dict[str, Any]) -> str:
    """
    Execute the planned query against MongoDB and format the response.
    
    Args:
        plan_dict: Dictionary with 'intent' and 'arguments' keys from plan()
        
    Returns:
        Formatted string response for the user
    """
    # Input validation
    if not isinstance(plan_dict, dict):
        logger.error("Invalid plan_dict type")
        return "Internal error: Invalid query plan."
    
    intent = plan_dict.get("intent")
    args = plan_dict.get("arguments", {})
    
    # Handle fallback or missing intent
    if intent == "fallback" or not intent:
        error_msg = plan_dict.get("error", "")
        if error_msg:
            return (f"I encountered an issue understanding your question: {error_msg}. "
                   "Please try rephrasing or ask about total orders, spending analysis, "
                   "frequent items, or vendor spending.")
        return ("Sorry, I can't answer that yet. Try asking about total orders, "
               "top spending quarter, or frequent line items.")

    try:
        # Route to appropriate query handler based on intent
        if intent == "total_orders_by_period":
            return _handle_total_orders(args)
        elif intent == "top_spending_quarter":
            return _handle_top_spending_quarter(args)
        elif intent == "most_frequent_line_items":
            return _handle_most_frequent_line_items(args)
        elif intent == "top_vendor_spend":
            return _handle_top_vendor_spend(args)
        else:
            logger.warning(f"Unknown intent: {intent}")
            return (f"Unknown intent: {intent}. Please try asking about total orders, "
                   "spending analysis, frequent items, or vendor spending.")
    
    except KeyError as e:
        logger.error(f"Missing required argument: {str(e)}", exc_info=True)
        return f"I'm missing some information to answer your question. Error: {str(e)}"
    except ValueError as e:
        logger.error(f"Invalid argument value: {str(e)}", exc_info=True)
        return f"Invalid date or parameter format: {str(e)}. Please check your query."
    except Exception as e:
        logger.error(f"Error executing query: {str(e)}", exc_info=True)
        return f"I encountered an error while processing your query: {str(e)}. Please try rephrasing your question."


def _handle_total_orders(args: Dict[str, Any]) -> str:
    """Handle total_orders_by_period intent."""
    start = args.get("start")
    end = args.get("end")
    
    # Validation
    if not start or not end:
        return "I need both start and end dates (YYYY-MM-DD format) to count orders in a period."
    if not _validate_date_format(start) or not _validate_date_format(end):
        return "Invalid date format. Please use YYYY-MM-DD format (e.g., 2013-01-01)."
    
    # Execute query
    try:
        res = run_aggregation(mt.total_orders_by_period(start, end))
        total = res[0]["total_orders"] if res and len(res) > 0 else 0
        return f"Total orders between {start} and {end}: {total:,}"
    except Exception as e:
        logger.error(f"Error in total_orders query: {str(e)}")
        return f"Error counting orders: {str(e)}"


def _handle_top_spending_quarter(args: Dict[str, Any]) -> str:
    """Handle top_spending_quarter intent."""
    fiscal_year = args.get("fiscal_year")
    
    # Validation
    if not fiscal_year:
        return "I need a fiscal year to find the top spending quarter."
    if not _validate_fiscal_year(fiscal_year):
        return f"Invalid fiscal year. The dataset covers years 2012-2015. You provided: {fiscal_year}"
    
    # Execute query
    try:
        res = run_aggregation(mt.top_spending_quarter(int(fiscal_year)))
        if res and len(res) > 0:
            fq = int(res[0]["_id"])
            spend = float(res[0]["total_spend"])
            return f"Highest-spending quarter in FY{fiscal_year}: Q{fq} with ${spend:,.2f}"
        return f"No spending data found for fiscal year {fiscal_year}."
    except Exception as e:
        logger.error(f"Error in top_spending_quarter query: {str(e)}")
        return f"Error finding top spending quarter: {str(e)}"


def _handle_most_frequent_line_items(args: Dict[str, Any]) -> str:
    """Handle most_frequent_line_items intent."""
    limit = args.get("limit", 10)
    start_date = args.get("start")
    end_date = args.get("end")
    
    # Validate limit
    try:
        limit = max(1, min(int(limit), 100))  # Clamp between 1 and 100
    except (ValueError, TypeError):
        limit = 10
    
    # Validate dates if provided
    if start_date and end_date:
        if not _validate_date_format(start_date) or not _validate_date_format(end_date):
            return "Invalid date format. Please use YYYY-MM-DD format (e.g., 2013-01-01)."
    
    # Execute query
    try:
        res = run_aggregation(mt.most_frequent_line_items(
            limit=limit,
            start=start_date,
            end=end_date
        ))
        
        if not res or len(res) == 0:
            if start_date and end_date:
                return (f"No frequent line items found for the period {start_date} to {end_date}. "
                       "This might mean there's no data for this date range. The dataset covers 2012-2015.")
            return "No frequent line items found."
        
        # Format results
        lines = [
            f"{i+1}. {r['_id'] or '<Unknown Item>'} — {r['count']:,} orders"
            for i, r in enumerate(res)
        ]
        date_range_str = f" ({start_date} to {end_date})" if start_date and end_date else ""
        header = f"Top {len(res)} most frequent line items{date_range_str}:\n"
        return header + "\n".join(lines)
    except Exception as e:
        logger.error(f"Error in most_frequent_line_items query: {str(e)}")
        return f"Error finding frequent line items: {str(e)}"


def _handle_top_vendor_spend(args: Dict[str, Any]) -> str:
    """Handle top_vendor_spend intent."""
    start = args.get("start")
    end = args.get("end")
    limit = args.get("limit", 10)
    
    # Validation
    if not start or not end:
        return "I need both start and end dates (YYYY-MM-DD format) to analyze vendor spending."
    if not _validate_date_format(start) or not _validate_date_format(end):
        return "Invalid date format. Please use YYYY-MM-DD format (e.g., 2013-01-01)."
    
    # Validate limit
    try:
        limit = max(1, min(int(limit), 100))  # Clamp between 1 and 100
    except (ValueError, TypeError):
        limit = 10
    
    # Execute query
    try:
        res = run_aggregation(mt.top_vendor_spend(start, end, limit))
        if not res or len(res) == 0:
            return f"No vendor spend found for the period {start} to {end}."
        
        # Format results
        lines = [
            f"{i+1}. {r['_id'] or '<Unknown Vendor>'} — ${float(r['total_spend']):,.2f}"
            for i, r in enumerate(res)
        ]
        header = f"Top {len(res)} vendors by spending ({start} to {end}):\n"
        return header + "\n".join(lines)
    except Exception as e:
        logger.error(f"Error in top_vendor_spend query: {str(e)}")
        return f"Error finding top vendors: {str(e)}"
