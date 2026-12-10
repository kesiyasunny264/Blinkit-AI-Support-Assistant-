
import re
import sqlite3
import pandas as pd

from tavily import TavilyClient

from backend.config import DB_PATH, TAVILY_API_KEY
from rag.document_rag import policy_index


# --------------------------------------------------
# Initialize Tavily
# --------------------------------------------------

tavily = TavilyClient(api_key=TAVILY_API_KEY)


# --------------------------------------------------
# Database Tables
# --------------------------------------------------

TABLES = [
    "cities",
    "dark_stores",
    "delivery_partners",
    "customers",
    "products",
    "inventory",
    "orders",
    "order_items",
    "refunds",
    "support_tickets",
    "reviews"
]


# --------------------------------------------------
# Get Database Schema
# --------------------------------------------------

def get_database_schema():
    """Return the actual SQLite schema."""

    db_uri = DB_PATH.resolve().as_uri() + "?mode=ro"

    with sqlite3.connect(db_uri, uri=True) as connection:
        placeholders = ",".join("?" for _ in TABLES)

        rows = connection.execute(
            f"""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
            AND name IN ({placeholders})
            AND sql IS NOT NULL
            ORDER BY name
            """,
            TABLES
        ).fetchall()

    if not rows:
        return "No database schema was found."

    return "\n\n".join(row[0] for row in rows)


# Load the real schema once.
DATABASE_SCHEMA = get_database_schema()


# --------------------------------------------------
# Tool 1: Policy Search
# --------------------------------------------------

def policy_search(query: str) -> str:
    """Search the Blinkit Ordering, Delivery and Refunds Policy."""

    if not isinstance(query, str) or not query.strip():
        return "Policy search failed: a valid query is required."

    try:
        docs = policy_index.similarity_search(query.strip(), k=3)

        if not docs:
            return "No relevant policy information was found."

        return "\n\n".join(
            document.page_content for document in docs
        )

    except Exception as error:
        return f"Policy search failed: {error}"


# --------------------------------------------------
# Tool 2: Read-only Database Lookup
# --------------------------------------------------

def order_lookup(sql: str):
    """
    Execute one read-only SELECT or WITH query.

    SQL errors are returned as text so the agent can
    inspect the error and attempt a corrected query.
    """

    if not isinstance(sql, str) or not sql.strip():
        return "SQL error: A valid SQL query is required."

    cleaned_sql = sql.strip()

    # Remove Markdown SQL code fences.
    cleaned_sql = re.sub(
        r"^```(?:sql)?\s*|\s*```$",
        "",
        cleaned_sql,
        flags=re.IGNORECASE
    ).strip()

    # Remove SQL comments.
    cleaned_sql = re.sub(
        r"/\*.*?\*/|--[^\n]*",
        "",
        cleaned_sql,
        flags=re.DOTALL
    ).strip()

    # Permit SELECT and WITH queries only.
    if not re.match(
        r"^(SELECT|WITH)\b",
        cleaned_sql,
        re.IGNORECASE
    ):
        return (
            "SQL error: Only SELECT and read-only WITH queries "
            "are permitted. Do not use PRAGMA, INSERT, UPDATE, "
            "DELETE, DROP, or other statements."
        )

    # Reject multiple SQL statements.
    query_without_trailing_semicolon = (
        cleaned_sql.rstrip().rstrip(";")
    )

    if ";" in query_without_trailing_semicolon:
        return "SQL error: Only one SQL statement is allowed."

    db_uri = DB_PATH.resolve().as_uri() + "?mode=ro"

    connection = None

    # Allow only read-related SQLite operations.
    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION
    }

    if hasattr(sqlite3, "SQLITE_RECURSIVE"):
        allowed_actions.add(sqlite3.SQLITE_RECURSIVE)

    def read_only_authorizer(
        action,
        arg1,
        arg2,
        database,
        trigger
    ):
        if action in allowed_actions:
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    try:
        connection = sqlite3.connect(
            db_uri,
            uri=True,
            timeout=10
        )

        connection.set_authorizer(read_only_authorizer)

        result = pd.read_sql_query(
            cleaned_sql,
            connection
        )

        if result.empty:
            return "The query executed successfully, but no records were found."

        return result.to_string(index=False)

    except Exception as error:
        return (
            f"SQL query failed: {error}\n"
            "Check the supplied database schema and column names, "
            "then try a corrected SELECT query."
        )

    finally:
        if connection is not None:
            connection.close()


# --------------------------------------------------
# Tool 3: Web Search
# --------------------------------------------------

def web_search(query: str) -> str:
    """Search the web for external information."""

    if not isinstance(query, str) or not query.strip():
        return "Web search failed: a valid query is required."

    try:
        results = tavily.search(
            query=query.strip(),
            max_results=3
        )

        search_results = results.get("results", [])

        if not search_results:
            return "No relevant web search results were found."

        return "\n\n".join(
            f"{item.get('title', 'No title')}\n"
            f"{item.get('content', '')}\n"
            f"{item.get('url', '')}"
            for item in search_results
        )

    except Exception as error:
        return f"Web search failed: {error}"


# --------------------------------------------------
# Verify Tools
# --------------------------------------------------

print(
    "3 tools ready:",
    [
        tool.__name__
        for tool in (
            policy_search,
            order_lookup,
            web_search
        )
    ]
)


# --------------------------------------------------
# Development Test
# --------------------------------------------------

if __name__ == "__main__":

    print("\nREFUNDS TABLE STRUCTURE:\n")

    db_uri = DB_PATH.resolve().as_uri() + "?mode=ro"

    with sqlite3.connect(db_uri, uri=True) as connection:

        columns = connection.execute(
            "PRAGMA table_info(refunds)"
        ).fetchall()

        for column in columns:
            print(f"{column[1]} - {column[2]}")

    print("\nCOMPLETE DATABASE SCHEMA:\n")
    print(DATABASE_SCHEMA)

    print("\nREFUND STATUS TEST:\n")

    print(
        order_lookup(
            """
            SELECT refund_status, COUNT(*) AS total
            FROM refunds
            GROUP BY refund_status
            """
        )
    )
