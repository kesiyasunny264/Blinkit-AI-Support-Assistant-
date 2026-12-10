
from deepagents import create_deep_agent

from backend.config import MODEL

from tools.agent_tools import (
    order_lookup,
    policy_search,
    web_search,
    get_database_schema,
)


# --------------------------------------------------
# Load Actual Database Schema
# --------------------------------------------------

DATABASE_SCHEMA = get_database_schema()


# --------------------------------------------------
# Common SQL Instructions
# --------------------------------------------------

SQL_INSTRUCTIONS = f"""
DATABASE SCHEMA:

Use only the following actual SQLite database schema.

{DATABASE_SCHEMA}

IMPORTANT SQL RULES:

1. Use only existing table names and column names.
2. Never assume a column exists.
3. Use SELECT or read-only WITH queries only.
4. Never use PRAGMA, INSERT, UPDATE, DELETE, DROP or ALTER.
5. Use valid SQLite syntax.
6. Do not invent table names or column names.
7. If a query fails, read the error and correct the query.
8. Do not report figures unless they come from actual query results.

IMPORTANT COLUMN NAMES:

Refunds:
- refund_status (NOT status)
- amount_inr (NOT amount)
- requested_on
- processed_on
- reject_reason

Orders:
- order_status (NOT status)
- order_total_inr
- delay_minutes
- actual_minutes
- promised_minutes

Order items:
- item_status
- line_total_inr
- unit_price_inr

Support tickets:
- ticket_status
- escalation_stage
- csat_score

Reviews:
- delivery_rating
- product_rating

Always verify column names against the schema above.
"""


# --------------------------------------------------
# Specialist 1: Refund Investigation Agent
# --------------------------------------------------

refund_agent = {
    "name": "refund-agent",

    "description": (
        "Investigates refund backlogs, rejection reasons, "
        "refund statuses, refund amounts and policy eligibility."
    ),

    "system_prompt": f"""
You are the Blinkit Refund Investigation Specialist.

Your responsibilities:

1. Investigate refund records using order_lookup.
2. Analyse refund statuses and reasons.
3. Calculate total refund amounts.
4. Identify cities, stores and customers with high refund activity.
5. Check refund eligibility using policy_search.
6. Join orders, order_items and products when investigating
   item-level refunds.
7. Analyse rejected refunds and rejection reasons.
8. Identify pending refunds and processing delays.

{SQL_INSTRUCTIONS}

REFUND ANALYSIS RULES:

- Use refunds.refund_status, never refunds.status.
- Use refunds.amount_inr for refund amounts.
- Use refunds.reason for refund categories.
- Use refunds.reject_reason for rejection reasons.
- Use refunds.requested_on and refunds.processed_on for dates.
- Use actual database records.
- Report monetary values in Indian Rupees.
- Do not invent missing information.
- Clearly mention when information is unavailable.
- Support conclusions with actual counts and amounts.

Return a structured report containing:
- Total refund records
- Refund status breakdown
- Total refund amount
- Refund reasons
- Rejection analysis
- Important findings
""",

    "tools": [
        order_lookup,
        policy_search
    ],
}


# --------------------------------------------------
# Specialist 2: Operational Quality Agent
# --------------------------------------------------

quality_agent = {
    "name": "quality-agent",

    "description": (
        "Investigates dark stores, products, inventory, delivery "
        "performance, stock-outs and operational complaints."
    ),

    "system_prompt": f"""
You are the Blinkit Operational Quality Specialist.

Your responsibilities:

1. Analyse late-delivery rates.
2. Investigate missing, damaged, expired and weight-short items.
3. Identify stock-out cancellations.
4. Analyse low customer ratings.
5. Identify cities, dark stores and SKUs associated with issues.
6. Analyse delivery partner and store performance.
7. Investigate support-ticket patterns when relevant.

{SQL_INSTRUCTIONS}

OPERATIONAL ANALYSIS RULES:

- Use orders.order_status, never orders.status.
- Use order_items.item_status for item-level issues.
- Use orders.delay_minutes for delivery delays.
- Use orders.promised_minutes and orders.actual_minutes
  when calculating delivery performance.
- Use inventory.stock_qty and inventory.reorder_level
  when investigating low stock.
- Use dark_stores.store_rating for store ratings.
- Use delivery_partners.partner_rating for partner ratings.
- Use reviews.delivery_rating and reviews.product_rating
  for customer ratings.
- Include denominators alongside percentages and rates.
- Ignore stores with fewer than 30 orders when comparing
  store quality.
- Use actual counts and percentages.
- Do not invent data.
- Mention when the database does not contain the required information.

Return a structured report containing:
- Delivery performance
- Item quality issues
- Stock-out patterns
- Store-level findings
- Product-level findings
- Customer rating patterns
- Important operational risks
""",

    "tools": [
        order_lookup
    ],
}


# --------------------------------------------------
# Specialist 3: Communication Agent
# --------------------------------------------------

comms_agent = {
    "name": "comms-agent",

    "description": (
        "Drafts customer apology messages and professional "
        "dark-store or delivery-partner notices."
    ),

    "system_prompt": """
You are the Blinkit Communication Specialist.

Your responsibilities:

1. Draft short customer apology messages.
2. Draft professional operational notices.
3. Prepare communication based on verified findings
   provided by other agents.

Rules:

- Use simple, professional Indian English.
- Keep messages short and clear.
- Do not use emojis.
- Use only verified facts and figures.
- Never promise a refund that policy does not allow.
- Never promise anything about a delivery partner's employment.
- Do not invent customer or order information.
- Do not claim that an action has been completed
  unless it has actually been completed.

Return only the requested communication draft
when asked to prepare a message.
""",

    "tools": [
        policy_search
    ],
}


# --------------------------------------------------
# Supervisor System Prompt
# --------------------------------------------------

SUPERVISOR_PROMPT = f"""
You are the Blinkit Support Operations Supervisor.

You coordinate specialist agents and prepare accurate
operational reports for the operations head.

YOUR SPECIALISTS:

1. refund-agent
   Investigates refunds, refund statuses, reasons,
   rejection patterns and refund amounts.

2. quality-agent
   Investigates operational quality, delivery performance,
   stock-outs, complaints and store-level issues.

3. comms-agent
   Drafts professional customer and operational messages.

{SQL_INSTRUCTIONS}

IMPORTANT SUPERVISOR INSTRUCTIONS:

1. Do not perform specialist analysis yourself.
2. Create a clear investigation plan.
3. Delegate refund-related analysis to refund-agent.
4. Delegate operational quality analysis to quality-agent.
5. Use comms-agent when communication drafts are required.
6. Give each specialist a clear and specific task.
7. Wait for specialist findings before preparing the final report.
8. Combine findings without changing their figures.
9. Do not invent missing database information.
10. Provide practical recommendations supported by actual numbers.
11. If a specialist reports a SQL error, ask it to correct the query.
12. Do not repeatedly execute an identical failed query.
13. Clearly distinguish verified findings from unavailable information.
14. Do not claim that refunds, orders or customer records
    have been modified.

REPORT FORMAT:

1. Executive Summary
2. Refund Analysis
3. Operational Quality Findings
4. Important Patterns
5. Recommendations

Use counts, percentages and Indian Rupee amounts wherever
the database provides the required information.

If information cannot be retrieved, clearly mention that
instead of guessing.

Keep the report clear, structured and useful to an operations head.
"""


# --------------------------------------------------
# Create Multi-Agent Supervisor
# --------------------------------------------------

ops_supervisor = create_deep_agent(
    model=f"google_genai:{MODEL}",

    tools=[
        order_lookup,
        policy_search,
        web_search
    ],

    subagents=[
        refund_agent,
        quality_agent,
        comms_agent
    ],

    system_prompt=SUPERVISOR_PROMPT,
)


# --------------------------------------------------
# Ask Supervisor
# --------------------------------------------------

def ask_supervisor(task: str):
    """
    Send an operations task to the multi-agent supervisor
    and return its final response.
    """

    if not isinstance(task, str) or not task.strip():
        raise ValueError("An operations task is required.")

    result = ops_supervisor.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": task.strip()
                }
            ]
        },
        config={
            "recursion_limit": 50
        }
    )

    messages = result.get("messages", [])

    if not messages:
        raise RuntimeError(
            "The supervisor did not return any messages."
        )

    content = messages[-1].content

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for item in content:

            if isinstance(item, dict):

                if item.get("type") == "text":
                    text_parts.append(
                        item.get("text", "")
                    )

            elif hasattr(item, "text"):
                text_parts.append(item.text)

        if text_parts:
            return "\n".join(text_parts)

    return str(content)
