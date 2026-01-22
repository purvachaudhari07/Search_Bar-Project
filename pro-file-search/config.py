import os

# Configuration Settings

# 1. Target Directory (Where your downloaded books/ppts live)
# We set this to the local data folder by default.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_DIRECTORY = os.path.join(BASE_DIR, "data", "Medical_Library")

# 2. Index Paths (Where we save the "Cheat Sheet")
INDEX_FILE = os.path.join(BASE_DIR, "index_data", "bm25_index.pkl")
VECTOR_DB_PATH = os.path.join(BASE_DIR, "index_data", "faiss_index")

# 3. AI Settings
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
