# Planner (LLM) + Executor that maps user questions to Mongo pipelines
import json
import logging
from groq import Groq
from src.config import load_settings
from src.tools import mongo_templates as mt
from src.tools.query_runner import run_aggregation

logger = logging.getLogger(__name__)

_settings = load_settings()
client = Groq(api_key=_settings.llm.api_key)

_SYSTEM = """You are a strict function planner that maps user questions about procurement data
to one of these functions and JSON arguments ONLY:

FUNCTIONS:
1) total_orders_by_period(start: YYYY-MM-DD, end: YYYY-MM-DD)
2) top_spending_quarter(fiscal_year: int)
3) most_frequent_line_items(limit: int=10, start?: YYYY-MM-DD, end?: YYYY-MM-DD)
4) top_vendor_spend(start: YYYY-MM-DD, end: YYYY-MM-DD, limit: int=10)

Return ONLY JSON object: {"intent": "...", "arguments": {...}} with no extra text.
If the user asks something else, use intent="fallback".
"""


def plan(user_msg: str) -> dict:
    """Ask the LLM to pick a function and arguments; return parsed JSON or fallback."""
    try:
        messages = [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": user_msg},
        ]
        resp = client.chat.completions.create(
            model=_settings.llm.model_name,
            temperature=float(_settings.llm.temperature),
            messages=messages,
            top_p=1,
        )
        content = resp.choices[0].message.content.strip()
        try:
            result = json.loads(content)
            logger.info(f"Planned query: {result}")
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

def execute(plan_dict: dict) -> str:
    """Run the selected function's aggregation against Mongo and format a readable answer."""
    intent = plan_dict.get("intent")
    args = plan_dict.get("arguments", {})
    
    # Handle fallback or errors
    if intent == "fallback" or not intent:
        error_msg = plan_dict.get("error", "")
        if error_msg:
            return f"I encountered an issue understanding your question: {error_msg}. Please try rephrasing or ask about total orders, spending analysis, frequent items, or vendor spending."
        return "Sorry, I can't answer that yet. Try asking about total orders, top spending quarter, or frequent line items."

    try:
        if intent == "total_orders_by_period":
            if not args.get("start") or not args.get("end"):
                return "I need both start and end dates (YYYY-MM-DD format) to count orders in a period."
            res = run_aggregation(mt.total_orders_by_period(**args))
            total = res[0]["total_orders"] if res else 0
            return f"Total orders between {args['start']} and {args['end']}: {total}"

        elif intent == "top_spending_quarter":
            if not args.get("fiscal_year"):
                return "I need a fiscal year to find the top spending quarter."
            res = run_aggregation(mt.top_spending_quarter(**args))
            if res:
                fq = int(res[0]["_id"])
                spend = float(res[0]["total_spend"])
                return f"Highest-spending quarter in FY{args['fiscal_year']}: Q{fq} with ${spend:,.2f}"
            return f"No spending data found for fiscal year {args['fiscal_year']}."

        elif intent == "most_frequent_line_items":
            limit = args.get("limit", 10)
            res = run_aggregation(mt.most_frequent_line_items(**args))
            if not res:
                return "No frequent line items found."
            lines = [f"{i+1}. {r['_id'] or '<Unknown Item>'} — {r['count']} orders" for i, r in enumerate(res)]
            header = f"Top {len(res)} most frequent line items:\n"
            return header + "\n".join(lines)
        
        elif intent == "top_vendor_spend":
            if not args.get("start") or not args.get("end"):
                return "I need both start and end dates (YYYY-MM-DD format) to analyze vendor spending."
            limit = args.get("limit", 10)
            res = run_aggregation(mt.top_vendor_spend(**args))
            if not res:
                return f"No vendor spend found for the period {args['start']} to {args['end']}."
            lines = [
                f"{i+1}. {r['_id'] or '<Unknown Vendor>'} — ${float(r['total_spend']):,.2f}"
                for i, r in enumerate(res)
            ]
            header = f"Top {len(res)} vendors by spending ({args['start']} to {args['end']}):\n"
            return header + "\n".join(lines)

        else:
            return f"Unknown intent: {intent}. Please try asking about total orders, spending analysis, frequent items, or vendor spending."
    
    except KeyError as e:
        logger.error(f"Missing required argument: {str(e)}", exc_info=True)
        return f"I'm missing some information to answer your question. Error: {str(e)}"
    except Exception as e:
        logger.error(f"Error executing query: {str(e)}", exc_info=True)
        return f"I encountered an error while processing your query: {str(e)}. Please try rephrasing your question."
