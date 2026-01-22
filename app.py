from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import math
from profile_data import PROFILE


app = Flask(__name__)
DATABASE = "database.db"
QUOTES_PER_PAGE = 10

# -------- DATABASE HELPERS --------
def get_db():
    return sqlite3.connect(DATABASE)

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                language TEXT NOT NULL
            )
        """)

init_db()

# -------- PUBLIC SITE --------
@app.route("/wisdomvault")
def home():
    lang = request.args.get("lang", "en")
    page = int(request.args.get("page", 1))

    offset = (page - 1) * QUOTES_PER_PAGE

    with get_db() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM quotes WHERE language=?",
            (lang,)
        ).fetchone()[0]

        rows = conn.execute(
            "SELECT text FROM quotes WHERE language=? LIMIT ? OFFSET ?",
            (lang, QUOTES_PER_PAGE, offset)
        ).fetchall()

    quotes = [r[0] for r in rows]
    total_pages = math.ceil(total / QUOTES_PER_PAGE)

    return render_template(
        "index.html",
        quotes=quotes,
        page=page,
        total_pages=total_pages,
        lang=lang
    )

# -------- ADMIN PANEL --------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        quote = request.form["quote"]
        language = request.form["language"]

        with get_db() as conn:
            conn.execute(
                "INSERT INTO quotes (text, language) VALUES (?, ?)",
                (quote, language)
            )

        return redirect(url_for("admin"))

    return render_template("admin.html")

@app.route("/")
def myprofile():
    return render_template("myprofile.html", profile=PROFILE)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
    # app.run(debug=True)
