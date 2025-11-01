# Quick end-to-end test: LLM planning + Mongo execution
from src.agent.router import plan, execute

tests = [
    "How many orders in July 2022?",
    "Which quarter had the highest spending in 2021?",
    "Top 5 most frequent line items last year",
    "Show top 10 vendor spend between 2022-01-01 and 2022-12-31"
]


for q in tests:
    p = plan(q)
    print("Q:", q)
    print("PLAN:", p)
    print("ANS:", execute(p))
    print("-" * 60)
