# Aegis-RAG-Bot 🧠🤖

Aegis-RAG-Bot is an advanced Discord bot leveraging **Retrieval-Augmented Generation (RAG)** to answer user queries with contextual precision. Built with **Python 3.13**, **LangChain**, and **discord.py**, the bot reads local knowledge base documents, generates high-quality vector embeddings via Hugging Face, and uses state-of-the-art LLMs to deliver accurate, source-backed responses directly in your Discord server.

## 🚀 Features

* **Retrieval-Augmented Generation (RAG):** Context-aware question answering based on your custom local documents.
* **Vector Search Acceleration:** Uses `faiss-cpu` for lightning-fast semantic document similarity lookups.
* **Modern AI Stack:** Fully integrated with `langchain-core`, `langchain-community`, and `sentence-transformers` (`all-MiniLM-L6-v2`).
* **Robust Discord Integration:** Fully asynchronous event handling via `discord.py` v2.
* **Dockerized Deployment:** Seamless setup and execution using an isolated **Python 3.13-slim** Docker container.

## 🛠️ Tech Stack & Dependencies

* **Language:** Python 3.13
* **Frameworks:** `discord.py` (v2.7+), `langchain` suite
* **Embeddings & Vector Store:** `sentence-transformers`, `faiss-cpu`
* **Environment & Architecture:** Docker, Docker Compose, `python-dotenv`

## 📦 Project Structure

```text
Aegis-RAG-Bot/
├── knowledge/              # Drop your text/markdown/PDF files here
├── main.py                 # Bot initialization and Discord event loop
├── rag_manager.py          # Embedding generation and vector store logic
├── quiz_components.py      # Quiz logic
├── config.py               # Contains constants
├── requirements.txt        # Python package dependencies
├── Dockerfile              # Docker image configuration (Python 3.13-slim)
├── docker-compose.yml      # Orchestration definition
└── .env                    # Environment variables (Tokens & API Keys)
```

## 🤖 Commands

The bot responds to the `!` prefix. Below is the list of available commands:

### 🧠 RAG & Interaction Commands
* **`!ask [your question]`** – Queries the RAG system. The bot will search the `knowledge/` directory vector store, extract the most relevant context, and generate an answer using the LLM.
* **`!quiz`** – Generates a random quiz consisting of 1 question and 4 multiple-choice answers. The bot searches the `knowledge/` directory to construct a relevant question based on your documents.
* **`!clear`** – Clears the chat conversation history between the AI and the requesting user, resetting the context for future questions.

### ⚙️ Management Commands
* **`!reload`** – Re-indexes and reloads the `knowledge/` directory without restarting the entire bot application. **Restricted:** This command can only be executed by the bot owner.

## ⚙️ Setup & Installation

1. Prerequisites <br>
Ensure you have the following installed on your host machine:

* Docker Desktop (Version 4.30.0+)
* Git

2. Clone the Repository
```bash
git clone https://github.com/SAMAKAKI/Aegis-RAG-Bot.git
cd Aegis-RAG-Bot
```

3. Configure Environment Variables <br>
Create a **.env** file in the root directory of the project:

```TOML
DISCORD_TOKEN=your_discord_bot_token_here
GROQ_API_KEY=your_groq_api_key_here # Not needed in this version (langchain have own chat groq)
```

4. Feed the Knowledge Base <br>
Place all documents, guidelines, manuals, or txt files that the bot should learn from inside the knowledge/ folder. <br><br>
P.s. I have supplemented the documents from the Albion Online Wiki

## 🐋 Running with Docker

The application is completely containerized. Run the following command to build the image and launch the bot:

```bash
docker-compose up --build
```

To run the container in the background (detached mode):

```bash
docker-compose up -d
```

To stop the bot:

```bash
docker-compose down
```

## 🪵 Production Logs & Diagnostics

The bot handles asynchronous operations smoothly. On startup, you should look for the following initialization sequence in your logs:

```plaintext
🧠 [RAG] Initializing Knowledge Base and Embeddings...
Loading weights: 100%|██████████| 103/103 [00:00<00:00]
INFO     discord.client logging in using static token
INFO     discord.gateway Shard ID None has connected to Gateway
Zalogowano jako bot: Aegis-RAG-Bot
✅ RAG Ready for queries!
```
