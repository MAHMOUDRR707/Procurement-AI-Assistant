"""
Evaluation script for testing the AI assistant with various query types.
Tests accuracy and functionality of query generation and execution.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.agent.router import plan, execute

# Test cases covering different query types and edge cases
TEST_QUERIES = [
    # Basic time-based queries
    {
        "query": "How many orders in July 2022?",
        "expected_intent": "total_orders_by_period",
        "category": "Time-based count"
    },
    {
        "query": "What is the total number of orders from 2022-01-01 to 2022-12-31?",
        "expected_intent": "total_orders_by_period",
        "category": "Time-based count"
    },
    
    # Spending analysis
    {
        "query": "Which quarter had the highest spending in 2021?",
        "expected_intent": "top_spending_quarter",
        "category": "Spending analysis"
    },
    {
        "query": "Find the quarter with the most spending in fiscal year 2013",
        "expected_intent": "top_spending_quarter",
        "category": "Spending analysis"
    },
    
    # Frequency analysis
    {
        "query": "Top 5 most frequent line items last year",
        "expected_intent": "most_frequent_line_items",
        "category": "Frequency analysis"
    },
    {
        "query": "What are the 10 most frequently ordered items?",
        "expected_intent": "most_frequent_line_items",
        "category": "Frequency analysis"
    },
    {
        "query": "Show me most common line items in 2022",
        "expected_intent": "most_frequent_line_items",
        "category": "Frequency analysis"
    },
    
    # Vendor analysis
    {
        "query": "Show top 10 vendor spend between 2022-01-01 and 2022-12-31",
        "expected_intent": "top_vendor_spend",
        "category": "Vendor analysis"
    },
    {
        "query": "Which vendors had the highest spending in 2013?",
        "expected_intent": "top_vendor_spend",
        "category": "Vendor analysis"
    },
]

def run_evaluation():
    """Run evaluation on all test queries."""
    print("=" * 80)
    print("PROCUREMENT AI ASSISTANT - EVALUATION")
    print("=" * 80)
    print()
    
    results = {
        "total": len(TEST_QUERIES),
        "passed": 0,
        "failed": 0,
        "errors": 0
    }
    
    for i, test_case in enumerate(TEST_QUERIES, 1):
        query = test_case["query"]
        expected_intent = test_case["expected_intent"]
        category = test_case["category"]
        
        print(f"[{i}/{len(TEST_QUERIES)}] {category}")
        print(f"Query: {query}")
        print(f"Expected Intent: {expected_intent}")
        
        try:
            # Plan the query
            plan_result = plan(query)
            actual_intent = plan_result.get("intent", "unknown")
            arguments = plan_result.get("arguments", {})
            
            print(f"Actual Intent: {actual_intent}")
            print(f"Arguments: {arguments}")
            
            # Check intent matching
            if actual_intent == expected_intent:
                print(" Intent matched!")
                
                # Try to execute (if valid intent)
                if actual_intent != "fallback":
                    try:
                        response = execute(plan_result)
                        print(f"Response: {response[:100]}..." if len(response) > 100 else f"Response: {response}")
                        print(" Query executed successfully")
                        results["passed"] += 1
                    except Exception as e:
                        print(f"  Execution error: {str(e)}")
                        results["errors"] += 1
                else:
                    print("  Fallback intent - no execution")
                    results["failed"] += 1
            else:
                print(f"Intent mismatch! Expected: {expected_intent}, Got: {actual_intent}")
                results["failed"] += 1
            
        except Exception as e:
            print(f" Error processing query: {str(e)}")
            results["errors"] += 1
        
        print("-" * 80)
        print()
    
    # Print summary
    print("=" * 80)
    print("EVALUATION SUMMARY")
    print("=" * 80)
    print(f"Total Queries: {results['total']}")
    print(f" Passed: {results['passed']}")
    print(f" Failed: {results['failed']}")
    print(f" Errors: {results['errors']}")
    print(f"Success Rate: {(results['passed'] / results['total'] * 100):.1f}%")
    print("=" * 80)

if __name__ == "__main__":
    run_evaluation()

