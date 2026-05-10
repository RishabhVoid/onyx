import os
from dotenv import load_dotenv

load_dotenv()
OPENAI_API_KEY      = os.getenv("OPENAI_API_KEY")
GITHUB_TOKEN        = os.getenv("GITHUB_TOKEN", "")

N8N_WEBHOOK_URL       = os.getenv("N8N_WEBHOOK_URL", "")
NOTIFICATIONS_ENABLED = os.getenv("NOTIFICATIONS_ENABLED", "false").lower() == "true"
MONGO_URI     = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "onyx")
UPLOADS_DIR       = "./uploads"
LOCAL_STORAGE_DIR = "./storage"
EMBEDDING_MODEL  = "text-embedding-3-small"
CHUNK_MAX_CHARS     = 1500
CHUNK_NEW_AFTER     = 1200
CHUNK_COMBINE_UNDER = 300
RETRIEVAL_TOP_K = 5
RERANK_TOP_N    = 5
GITHUB_SKIP_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg",
    ".woff", ".woff2", ".ttf", ".eot",
    ".zip", ".tar", ".gz", ".lock"
}
GITHUB_CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp",
    ".c", ".h", ".go", ".rs", ".rb", ".php", ".swift",
    ".kt", ".scala", ".r", ".m", ".ipynb"
}
GITHUB_DOC_EXTENSIONS = {
    ".md", ".rst", ".txt", ".html", ".htm", ".pdf", ".docx"
}

