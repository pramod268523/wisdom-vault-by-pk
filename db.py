import os
import sqlite3
import psycopg2
from psycopg2.extras import RealDictCursor

IS_POSTGRES = bool(os.environ.get("DATABASE_URL"))

def get_db():
    database_url = os.environ.get("DATABASE_URL")
    print("DATABASE_URL:", database_url)
    if database_url:
        # Render / Production
        return psycopg2.connect(
            database_url,
            cursor_factory=RealDictCursor
        )
    else:
        # Local development
        return sqlite3.connect(
            "database.db",
            check_same_thread=False
        )
    
def placeholder():
    return "%s" if IS_POSTGRES else "?"
