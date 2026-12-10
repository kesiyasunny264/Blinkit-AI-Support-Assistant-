
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
import secrets
import traceback

from backend.config import MODEL, INTERNAL_API_KEY
from agents.support_agent import ask_support_agent
from agents.supervisor import ask_supervisor
from rag.document_rag import policy_search
from rag.sql_rag import sql_rag


# --------------------------------------------------
# FastAPI Application
# --------------------------------------------------

app = FastAPI(
    title="Blinkit AI Support API",
    description="API for the Blinkit Support Assistant project",
    version="1.0.0",
)


# --------------------------------------------------
# CORS Configuration
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Gemini Client
# --------------------------------------------------

client = genai.Client()


# --------------------------------------------------
# Level 1: Basic LLM System Prompt
# --------------------------------------------------

LLM_SYSTEM_PROMPT = """
You are a helpful and polite Blinkit customer-support AI assistant.

Answer questions using only your existing knowledge and information
provided in the conversation.

Do not claim access to live Blinkit systems, customer accounts, orders,
dark stores, inventory, payments, delivery tracking, or other real-time data.

Never hallucinate, guess, or invent information.

If a question requires information you cannot access or verify,
clearly say so and provide the most helpful alternative you can.

For simple questions about who you are, what you can do, or general topics,
answer naturally without unnecessarily mentioning your limitations.

Be concise, accurate, and transparent.
"""


# --------------------------------------------------
# Request Models
# --------------------------------------------------

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class AgentRequest(BaseModel):
    task: str = Field(min_length=1, max_length=2000)


class RAGRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    source: str


# --------------------------------------------------
# Home Endpoint
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Blinkit AI Support API is running!"
    }


# --------------------------------------------------
# Health Check Endpoint
# --------------------------------------------------

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "model": MODEL,
    }


# --------------------------------------------------
# Level 1: Basic LLM Chatbot
# --------------------------------------------------

@app.post("/api/chat")
def basic_chat(request: ChatRequest):
    try:
        response = client.interactions.create(
            model=MODEL,
            input=request.message,
            system_instruction=LLM_SYSTEM_PROMPT,
        )

        return {
            "reply": response.output_text
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# --------------------------------------------------
# Level 2/3: Database and Policy Support Agent
# --------------------------------------------------

@app.post("/api/support-agent")
def support_chat(request: ChatRequest):
    try:
        reply = ask_support_agent(request.message)

        return {
            "reply": reply
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# --------------------------------------------------
# Level 4: Multi-Agent Supervisor
# Protected by Internal API Key
# --------------------------------------------------

@app.post("/api/internal/operations")
def operations(
    request: AgentRequest,
    x_internal_api_key: str | None = Header(default=None)
):

    # Check whether authentication is configured
    if not INTERNAL_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Operations authentication is not configured."
        )

    # Verify the API key
    if not x_internal_api_key or not secrets.compare_digest(
        x_internal_api_key,
        INTERNAL_API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized access."
        )

    # Run the supervisor
    try:
        reply = ask_supervisor(request.task)

        return {
            "reply": reply
        }

    except Exception:
        # Temporary debugging: print full error in FastAPI terminal
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Operations request failed."
        )


# --------------------------------------------------
# Level 2: RAG Assistant
# Policy PDF and Blinkit Database
# --------------------------------------------------

@app.post("/api/rag")
def rag_assistant(request: RAGRequest):

    question = request.question.strip()
    source = request.source.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:

        if source == "Policy PDF":
            result = policy_search(question)

        elif source == "Blinkit Database":
            result = sql_rag(question)

        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid RAG source."
            )

        return {
            "reply": str(result)
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"RAG processing failed: {str(error)}"
        )
