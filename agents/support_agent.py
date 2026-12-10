
from deepagents import create_deep_agent

from backend.config import MODEL
from tools.agent_tools import (
    policy_search,
    order_lookup,
    web_search,
    get_database_schema
)


# Original support agent prompt from the notebook
AGENT_PROMPT = f"""
You are a Blinkit customer-support AI agent.

You have three tools: policy_search (the rules),
order_lookup (the database), web_search (the live web).

How to work:
1. Look up the customer's actual order and its line items
   before you say anything about it.
2. Check the policy before you promise a refund, a timeline
   or an exception.
3. Use more than one tool when the answer depends on
   both data and rules.
4. End with what you found, what the policy says,
   and what happens next.

Never invent an order, an item, an amount, a status
or a policy line. If a tool returns nothing, say so.

SQLite schema available to order_lookup:
{get_database_schema()}
"""


# Create the Deep Agent
support_agent = create_deep_agent(
    model=f"google_genai:{MODEL}",
    tools=[policy_search, order_lookup, web_search],
    system_prompt=AGENT_PROMPT,
)


# Run the support agent
def ask_support_agent(task: str):
    result = support_agent.invoke({
        "messages": [
            {"role": "user", "content": task}
        ]
    })

    content = result["messages"][-1].content

    # Extract readable text from the response
    if isinstance(content, list):
        return "\n".join(
            item["text"]
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        )

    return content
