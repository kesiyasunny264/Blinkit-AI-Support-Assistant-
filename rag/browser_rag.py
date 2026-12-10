
from tavily import TavilyClient
from google import genai

from backend.config import TAVILY_API_KEY, MODEL


# Initialize clients
tavily = TavilyClient(api_key=TAVILY_API_KEY)
client = genai.Client()


# Search the web using Tavily
def browser_search(query: str):

    search_results = tavily.search(
        query=query,
        max_results=3
    )

    return search_results


# Summarize search results using Gemini
def browser_rag(query: str):

    results = browser_search(query)

    search_context = "\n\n".join(
        [
            f"Title: {item.get('title', '')}\n"
            f"Content: {item.get('content', '')}\n"
            f"URL: {item.get('url', '')}"
            for item in results.get("results", [])
        ]
    )

    if not search_context:
        return "No relevant web search results found."

    prompt = f"""
    Answer the user's question using the following web search results.

    User question:
    {query}

    Search results:
    {search_context}

    Give a clear and concise answer.
    Mention relevant source URLs when appropriate.
    """

    response = client.interactions.create(
        model=MODEL,
        input=prompt
    )

    return response.output_text
