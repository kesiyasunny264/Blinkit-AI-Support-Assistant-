
import sys
from pathlib import Path

import streamlit as st
import requests

# Get the project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Add project root to Python's import path
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.config import INTERNAL_API_KEY

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Blinkit | AI Support Desk",
    page_icon="🟢",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = "http://127.0.0.1:8000"

AI_MODES = [
    "Basic Chat",
    "RAG Assistant",
    "Support Agent",
    "Operations",
]

# ==================================================
# SESSION STATE
# ==================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "mode" not in st.session_state:
    st.session_state.mode = "Support Agent"

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

if "rag_source" not in st.session_state:
    st.session_state.rag_source = "Policy PDF"

# ==================================================
# DESIGN / CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background: #F6F8F5;
    color: #202820;
}

.block-container {
    max-width: 1200px;
    padding: 1.5rem 2rem 3rem 2rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E4EAE2;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] * {
    color: #26372A;
}

/* Branding */
.brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 0 18px 0;
}

.brand-icon {
    background: #0C831F;
    color: white;
    border-radius: 12px;
    width: 42px;
    height: 42px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 23px;
}

.brand-name {
    color: #087A24;
    font-size: 22px;
    font-weight: 800;
}

.brand-sub {
    color: #718073;
    font-size: 11px;
}

/* Main header */
.top-header {
    background: #FFFFFF;
    border: 1px solid #E4EAE2;
    border-radius: 16px;
    padding: 20px 24px;
    margin-bottom: 20px;
}

.top-title {
    font-size: 27px;
    font-weight: 800;
    color: #183D20;
}

.top-description {
    color: #68766B;
    font-size: 14px;
    margin-top: 5px;
}

/* Dashboard cards */
.info-card {
    background: #FFFFFF;
    border: 1px solid #E4EAE2;
    border-radius: 14px;
    padding: 17px;
    min-height: 105px;
}

.info-label {
    font-size: 12px;
    color: #718073;
    font-weight: 600;
}

.info-value {
    color: #183D20;
    font-size: 18px;
    font-weight: 750;
    margin-top: 8px;
}

.info-detail {
    color: #78857A;
    font-size: 12px;
    margin-top: 4px;
}

/* Welcome section */
.welcome-card {
    background: #EAF5E9;
    border: 1px solid #D6E9D3;
    border-radius: 17px;
    padding: 25px;
    margin: 12px 0 20px 0;
}

.welcome-heading {
    color: #176B2C;
    font-size: 23px;
    font-weight: 800;
}

.welcome-description {
    color: #425B46;
    font-size: 14px;
    line-height: 1.7;
    margin-top: 8px;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background: #FFFFFF;
    border: 1px solid #E4EAE2;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 12px;
}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li {
    color: #26372A;
    line-height: 1.7;
}

/* Chat input */
[data-testid="stChatInput"] {
    background: #FFFFFF;
    border: 1px solid #C9D8C8;
    border-radius: 14px;
}

/* Buttons */
.stButton > button {
    background: #087A24;
    color: #FFFFFF !important;
    border: 1px solid #087A24;
    border-radius: 10px;
    min-height: 42px;
    font-weight: 600;
}

.stButton > button:hover {
    background: #065F1C;
    color: #FFFFFF !important;
    border-color: #065F1C;
}

/* Suggested prompt buttons */
div[data-testid="stHorizontalBlock"] .stButton > button {
    text-align: left;
}

/* Radio controls */
[data-testid="stRadio"] label {
    color: #26372A !important;
}

/* Dividers */
hr {
    border-color: #E4EAE2;
}

/* Captions */
.stCaption {
    color: #718073 !important;
}

/* Links */
a {
    color: #087A24 !important;
}

/* Hide Streamlit footer */
footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def send_message(message):

    mode = st.session_state.mode

    # Basic LLM
    if mode == "Basic Chat":
        endpoint = f"{API_URL}/api/chat"
        payload = {
            "message": message
        }

    # RAG Assistant
    elif mode == "RAG Assistant":
        endpoint = f"{API_URL}/api/rag"
        payload = {
            "question": message,
            "source": st.session_state.rag_source
        }

    # Agentic AI
    elif mode == "Support Agent":
        endpoint = f"{API_URL}/api/support-agent"
        payload = {
            "message": message
        }

    # Multi-agent AI
    elif mode == "Operations":
        endpoint = f"{API_URL}/api/internal/operations"
        payload = {
            "task": message
        }

    else:
        raise ValueError("Invalid AI mode selected.")

    # Operations authentication
    headers = {}

    if mode == "Operations":

        if not INTERNAL_API_KEY:
            raise ValueError(
                "Operations API key is not configured."
            )

        headers["X-Internal-API-Key"] = INTERNAL_API_KEY

    # Send request to backend
    response = requests.post(
        endpoint,
        json=payload,
        headers=headers,
        timeout=180,
    )

    response.raise_for_status()

    data = response.json()

    if "reply" not in data:
        raise ValueError(
            "The backend response does not contain a reply."
        )

    return data["reply"]


# ==================================================
# MODE INFORMATION
# ==================================================

MODE_DETAILS = {

    "Basic Chat": {
        "title": "General Customer Assistance",
        "description": "Ask general questions and get helpful answers.",
        "icon": "💬",
        "endpoint": "Basic LLM",
    },

    "RAG Assistant": {
        "title": "Knowledge Retrieval Assistant",
        "description": "Find answers using Blinkit policies and database records.",
        "icon": "📚",
        "endpoint": "Retrieval-Augmented Generation",
    },

    "Support Agent": {
        "title": "Intelligent Customer Support",
        "description": "Investigate orders, refunds and Blinkit policies.",
        "icon": "🤖",
        "endpoint": "Agentic AI",
    },

    "Operations": {
        "title": "Support Operations Intelligence",
        "description": "Analyse refund patterns and operational quality.",
        "icon": "📊",
        "endpoint": "Multi-Agent System",
    },
}


# ==================================================
# SUGGESTED QUESTIONS
# ==================================================

SUGGESTIONS = {

    "Basic Chat": [
        "What can you help me with?",
        "How does Blinkit customer support work?",
        "How can I report a missing item?",
    ],

    "RAG Assistant": [
        "What is the cancellation policy?",
        "What is the refund policy for missing items?",
        "How many orders are in the database?",
        "How many customers are registered?",
    ],

    "Support Agent": [
        "Tell me the status of order 10245.",
        "Explain the refund policy for missing items.",
        "Check the refund status for order 10245.",
    ],

    "Operations": [
        "Analyse refund issues in the database.",
        "Find operational quality problems by city.",
        "Identify stores with delivery delays.",
    ],
}


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("""
    <div class="brand">
        <div class="brand-icon">🟢</div>
        <div>
            <div class="brand-name">Blinkit AI</div>
            <div class="brand-sub">CUSTOMER SUPPORT DESK</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("### Workspace")

    selected_mode = st.radio(
        "Choose an AI assistant",
        AI_MODES,
        index=AI_MODES.index(st.session_state.mode),
        label_visibility="collapsed",
    )

    if selected_mode != st.session_state.mode:

        st.session_state.mode = selected_mode
        st.session_state.messages = []
        st.session_state.pending_prompt = None

        st.rerun()

    st.divider()

    st.markdown("### Assistant Information")

    details = MODE_DETAILS[st.session_state.mode]

    st.markdown(
        f"**{details['icon']} {details['title']}**"
    )

    st.caption(details["description"])

    # RAG SOURCE SELECTOR
    if st.session_state.mode == "RAG Assistant":

        st.divider()

        st.markdown("### Knowledge Source")

        rag_source = st.selectbox(
            "Select a source",
            ["Policy PDF", "Blinkit Database"],
            key="rag_source",
        )

        if rag_source == "Policy PDF":
            st.caption(
                "Searches the Blinkit Policy and FAQ PDF."
            )

        else:
            st.caption(
                "Retrieves information from the Blinkit SQL database."
            )

    st.divider()

    # New conversation
    if st.button(
        "＋ New Conversation",
        use_container_width=True,
    ):

        st.session_state.messages = []
        st.session_state.pending_prompt = None

        st.rerun()

    st.markdown(
        "<div style='color:#879488;font-size:11px;margin-top:25px;'>"
        "BLINKIT AI PROJECT<br>Local Development Version"
        "</div>",
        unsafe_allow_html=True,
    )


# ==================================================
# MAIN HEADER
# ==================================================

details = MODE_DETAILS[st.session_state.mode]

st.markdown("""
<div class="top-header">
    <div class="top-title">Blinkit Support Desk</div>
    <div class="top-description">
        AI-powered customer assistance and support intelligence
    </div>
</div>
""", unsafe_allow_html=True)


# ==================================================
# DASHBOARD INFORMATION CARDS
# ==================================================

col1, col2 = st.columns(2)

with col1:

    st.markdown("""
    <div class="info-card">
        <div class="info-label">CURRENT ASSISTANT</div>
        <div class="info-value">🤖 AI Assistant</div>
        <div class="info-detail">Ready to assist</div>
    </div>
    """, unsafe_allow_html=True)

with col2:

    st.markdown(f"""
    <div class="info-card">
        <div class="info-label">ACTIVE MODE</div>
        <div class="info-value">
            {details['icon']} {st.session_state.mode}
        </div>
        <div class="info-detail">{details['endpoint']}</div>
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# WELCOME SECTION
# ==================================================

if not st.session_state.messages:

    st.markdown(f"""
    <div class="welcome-card">
        <div class="welcome-heading">
            Hello! How can we help you today? 👋
        </div>
        <div class="welcome-description">
            Welcome to the Blinkit AI Support Desk.
            Select a suggested question below or type your own message.
            Your selected assistant is <b>{st.session_state.mode}</b>.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Suggested questions")

    suggestions = SUGGESTIONS[st.session_state.mode]

    for i in range(0, len(suggestions), 2):

        columns = st.columns(2)

        for j, col in enumerate(columns):

            index = i + j

            if index < len(suggestions):

                with col:

                    if st.button(
                        "✦  " + suggestions[index],
                        key=f"suggestion_{st.session_state.mode}_{index}",
                        use_container_width=True,
                    ):

                        st.session_state.pending_prompt = (
                            suggestions[index]
                        )

                        st.rerun()

    st.divider()


# ==================================================
# CONVERSATION HISTORY
# ==================================================

else:

    st.markdown("### Conversation")

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message["role"] == "assistant":
                st.caption("Blinkit AI Assistant")


# ==================================================
# CHAT INPUT
# ==================================================

prompt = st.chat_input(
    "Type your question here..."
)

if prompt is None:
    prompt = st.session_state.pending_prompt

st.session_state.pending_prompt = None


# ==================================================
# PROCESS MESSAGE
# ==================================================

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner(
            "AI assistant is analysing your request..."
        ):

            try:

                answer = send_message(prompt)

                st.markdown(answer)

                st.caption("Blinkit AI Assistant")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                })

            except requests.exceptions.ConnectionError:

                answer = (
                    "I cannot connect to the backend right now. "
                    "Please check whether the FastAPI server is running."
                )

                st.error(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                })

            except requests.exceptions.Timeout:

                answer = (
                    "Your request is taking longer than expected. "
                    "Please try again."
                )

                st.error(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                })

            except requests.exceptions.HTTPError as e:

                answer = f"The backend returned an error: {e}"

                st.error(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                })

            except Exception as e:

                answer = f"Something went wrong: {e}"

                st.error(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                })


# ==================================================
# FOOTER
# ==================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center;color:#879488;font-size:12px;">
        Blinkit AI Support Desk · Powered by Gemini and Agentic AI
        <br>
        Academic Project · Local Development Environment
    </div>
    """,
    unsafe_allow_html=True,
)
