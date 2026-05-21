import os
import shutil
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_classic.chains import (
    create_retrieval_chain,
    create_history_aware_retriever,
)
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from config import FAISS_INDEX_DIR

embeddings_model = None
all_docs_chunks = []


def get_all_docs_chunks():
    """Allows other modules (e.g., main.py) to get loaded document chunks for quizzes."""
    return all_docs_chunks


def build_or_load_rag(force_reload=False):
    """Builds the vector store and prepares the list of document chunks for quizzes."""
    global embeddings_model, all_docs_chunks

    if embeddings_model is None:
        print("🧠 [RAG] Initializing embedding model...")
        embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    vector_store = None

    if force_reload and os.path.exists(FAISS_INDEX_DIR):
        print("🧹 [RAG] Deleting the old index from disk...")
        shutil.rmtree(FAISS_INDEX_DIR)

    print("⏳ [RAG] Processing .md files...")
    if os.path.exists("./knowledge") and os.listdir("./knowledge"):
        loader = DirectoryLoader(
            "./knowledge",
            glob="*.md",
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
        )
        documents = loader.load()
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800, chunk_overlap=100
        )
        all_docs_chunks = text_splitter.split_documents(documents)
        print(
            f"📄 Loaded {len(all_docs_chunks)} text chunks into the quiz database."
        )
    else:
        print("⚠️ [RAG] Directory 'knowledge' is empty!")
        all_docs_chunks = []

    if os.path.exists(FAISS_INDEX_DIR) and not force_reload:
        print("📁 [RAG] Loading FAISS index from disk...")
        try:
            vector_store = FAISS.load_local(
                FAISS_INDEX_DIR, embeddings_model, allow_dangerous_deserialization=True
            )
        except Exception as e:
            print(f"❌ Error loading index: {e}")
            vector_store = None

    if vector_store is None and all_docs_chunks:
        print("🧠 [RAG] Generating vectors for the new FAISS database...")
        vector_store = FAISS.from_documents(all_docs_chunks, embeddings_model)
        vector_store.save_local(FAISS_INDEX_DIR)

    if not vector_store:
        return None

    retriever = vector_store.as_retriever(search_kwargs={"k": 3})
    llm = ChatGroq(temperature=0.2, model_name="llama-3.1-8b-instant")

    contextualize_q_system_prompt = (
        "Given a chat history and the latest user question which might reference context in the chat history, "
        "formulate a standalone question which can be understood without the chat history."
    )
    contextualize_q_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", contextualize_q_system_prompt),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )
    history_retriever = create_history_aware_retriever(
        llm, retriever, contextualize_q_prompt
    )

    system_prompt = (
        "You are an expert assistant for the game Albion Online.\n"
        "Use the following pieces of retrieved context to answer the question.\n"
        "Keep the answer concise, maximum 3-4 sentences. Respond in the user's language.\n\n"
        "Context:\n{context}"
    )
    qa_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )

    question_answer_chain = create_stuff_documents_chain(llm, qa_prompt)
    return create_retrieval_chain(history_retriever, question_answer_chain)
