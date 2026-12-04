import os
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]

# .env sets the PG* variables, which psycopg and the dbt profile read from the environment,
# and DATA_DIR, where the downloaded files are kept.
load_dotenv(REPO_ROOT / ".env")
DATA_DIR = REPO_ROOT / os.getenv("DATA_DIR", "data")  # an absolute DATA_DIR is kept as is
