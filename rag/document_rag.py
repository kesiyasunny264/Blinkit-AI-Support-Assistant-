
from pypdf import PdfReader

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore

from backend.config import PDF_PATH


# 1. Load text from the policy PDF
def load_policy_documents():

    if not PDF_PATH.exists():
        raise FileNotFoundError(f"Policy PDF not found: {PDF_PATH}")

    reader = PdfReader(str(PDF_PATH))

    documents = []

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""

        if text.strip():
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": PDF_PATH.name,
                        "page": page_number
                    }
                )
            )

    return documents


# 2. Split the PDF text into chunks
def create_policy_index():

    documents = load_policy_documents()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1200,
        chunk_overlap=150
    )

    chunks = splitter.split_documents(documents)

    # 3. Create Gemini embeddings
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001"
    )

    # 4. Store chunks in an in-memory vector store
    policy_index = InMemoryVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings
    )

    print(f"PDF pages loaded: {len(documents)}")
    print(f"Text chunks created: {len(chunks)}")

    return policy_index


# 5. Create the policy index
policy_index = create_policy_index()


# 6. Search the policy document
def policy_search(query: str):

    results = policy_index.similarity_search(query, k=3)

    return "\n\n".join(
        [
            f"Page: {doc.metadata.get('page', 'Unknown')}\n"
            f"{doc.page_content}"
            for doc in results
        ]
    )
