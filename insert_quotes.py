import json
import psycopg2
import os

DATABASE_URL = os.getenv("DATABASE_URL")

with open("quotes_output.json", encoding="utf-8") as f:
    quotes = json.load(f)

conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()

for q in quotes:
    cur.execute(
        """
        INSERT INTO quotes (text, author, language)
        VALUES (%s, %s, %s)
        """,
        (q["text"], q["author"], q["language"])
    )

conn.commit()
cur.close()
conn.close()

print("✅ Quotes inserted successfully")
