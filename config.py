import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
FAISS_INDEX_DIR = "faiss_index"

MAX_HISTORY_LEN = 6

ALBION_GOLD = 0xDFA857
ALBION_BLUE = 0x3498DB
ALBION_RED = 0xE74C3C
