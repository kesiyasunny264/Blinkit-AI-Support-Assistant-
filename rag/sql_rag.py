
import sqlite3
import pandas as pd

from backend.config import DB_PATH, MODEL
from google import genai


# Initialize Gemini
client = genai.Client()


# 1. Get database schema
def get_database_schema():

    connection = sqlite3.connect(DB_PATH)

    schema = pd.read_sql(
        "SELECT name, sql FROM sqlite_master WHERE type='table'",
        connection
    )

    connection.close()

    return schema.to_string(index=False)


# 2. Generate SQL query using Gemini
def generate_sql_query(question: str):

    schema = get_database_schema()

    prompt = f"""
    You are an SQL expert.

    Database schema:
    {schema}

    User question:
    {question}

    Generate one SQLite SELECT query to answer the question.
    Return only the SQL query without markdown.
    """

    response = client.interactions.create(
        model=MODEL,
        input=prompt
    )

    return response.output_text.strip()


# 3. Execute SQL query
def execute_sql_query(sql: str):

    cleaned_sql = sql.strip().rstrip(";")

    if not cleaned_sql.lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")

    connection = sqlite3.connect(DB_PATH)

    try:
        result = pd.read_sql_query(cleaned_sql, connection)
        return result
    finally:
        connection.close()


# 4. Answer the user's question
def sql_rag(question: str):

    sql_query = generate_sql_query(question)

    print("Generated SQL:")
    print(sql_query)

    result = execute_sql_query(sql_query)

    if result.empty:
        return "No matching records found."

    prompt = f"""
    User question: {question}

    Database results:
    {result.to_string(index=False)}

    Answer the user's question using these database results.
    """

    response = client.interactions.create(
        model=MODEL,
        input=prompt
    )

    return response.output_text
