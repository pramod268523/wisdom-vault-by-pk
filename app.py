from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import math
from profile_data import PROFILE
import os
from migrations import create_tables
from db import placeholder, get_db, IS_POSTGRES, get_cursor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")
print("DB PATH:", os.path.abspath(DB_PATH))
print("DB exists?", os.path.exists(DB_PATH))
app = Flask(__name__)
DATABASE = "database.db"
QUOTES_PER_PAGE = 10

# -------- DATABASE HELPERS --------

# def get_db():
#     return sqlite3.connect(DATABASE)

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT 'Unknown',
                language TEXT NOT NULL,
                is_favorite INTEGER DEFAULT 0
            )
        """)

# init_db()
create_tables()

# def migrate_author_default():
#     with get_db() as conn:
#         try:
#             conn.execute("""
#                 CREATE TABLE quotes_new (
#                     id INTEGER PRIMARY KEY,
#                     text TEXT NOT NULL,
#                     author TEXT NOT NULL DEFAULT 'Unknown',
#                     language TEXT NOT NULL,
#                     is_favorite INTEGER DEFAULT 0
#                 )
#             """)
#             conn.execute("""
#                 INSERT INTO quotes_new (id, text, author, language)
#                 SELECT id, text,  COALESCE(author, 'Unknown'), language FROM quotes 
#             """)
#             conn.execute("DROP TABLE quotes")
#             conn.execute("ALTER TABLE quotes_new RENAME TO quotes")
#             print("Migration completed: 'author' column added with default values.")
#         except Exception:
#             pass  # Table already has 'author' column

# migrate_author_default()
# -------- PUBLIC SITE --------
@app.route("/wisdomvault/")
def home():
    language = request.args.get("lang", "eng")
    page = int(request.args.get("page", 1))
    total_pages = 0
    offset = (page - 1) * QUOTES_PER_PAGE

    with get_db() as conn:
        cur = conn.cursor()
        ph = placeholder()
        recs = cur.execute(
            f"SELECT COUNT(*) FROM quotes WHERE language={ph}",
            (language,)
        )
        
        if recs is not None:
            total = recs.fetchone()[0]
            total_pages = math.ceil(total / QUOTES_PER_PAGE)

        rows = cur.execute(
            f"SELECT * FROM quotes WHERE language={ph} LIMIT {ph} OFFSET {ph}",
            (language, QUOTES_PER_PAGE, offset)
        )
        quotes = []
        if rows is not None:
            rows = rows.fetchall()
            quotes = [{"id": r[0], "text": r[1], "language": r[2]} for r in rows]
        cur.close()
        # conn.close()
    # [r[0] for r in rows]
    

    return render_template(
        "quotes.html",
        quotes=quotes,
        page=page,
        total_pages=total_pages,
        lang=language
    )


# Api to get the quotes for infinate scroll and search quote functionality
@app.route("/wisdomvault/api/quotes")
def api_get_quotes():
    language = request.args.get("lang", "all")
    page = int(request.args.get("page", 1))
    search = request.args.get("q", "").strip()

    offset = (page - 1) * QUOTES_PER_PAGE
    print(f"API Request - lang: {language}, page: {page}, search: '{search}'")
    query = "SELECT * FROM quotes WHERE 1=1"
    params = []
    ph = placeholder()
    conn = get_db()
    cur = get_cursor(conn)
    print("---- DEBUG START ----")
    print("API:", request.path)
    print("AUTOCOMMIT:", conn.autocommit)
    print("ISOLATION:", conn.isolation_level)

    cur.execute("SHOW search_path;")
    print("SEARCH_PATH:", cur.fetchone())

    cur.execute("SELECT current_database(), current_user, inet_server_addr();")
    print("DB IDENTITY:", cur.fetchone())

    print("QUERY:", query)
    print("PARAMS:", params)
    print("CURSOR TYPE:", type(cur))
    print("---- DEBUG END ----")

    ph = placeholder()

    query = "SELECT * FROM public.quotes WHERE 1=1"
    params = []

    if language != "all":
        query += f" AND language = {ph}"
        params.append(language)

    if search:
        query += f" AND text ILIKE {ph}"
        params.append(f"%{search}%")
    query += f" ORDER BY is_favorite DESC, id ASC LIMIT {ph} OFFSET {ph}"
    params.extend([QUOTES_PER_PAGE, offset])
    # query += " ORDER BY id DESC"

    print("FINAL QUERY:", query)
    print("PARAMS:", params)

    cur.execute(query, params)
    rows = cur.fetchall()

    print("ROWS FETCHED:", len(rows))
    
    cur.close()
    # conn.close()
    return jsonify(rows)
    # return jsonify([
    #             {
    #                 "id": q[0],
    #                 "text": q[1],
    #                 "author": q[2],
    #                 "language": q[3],
    #                 "is_favorite": q[4]
    #             } for q in rows
    #         ])


    # with get_db() as conn:
    #     cur = conn.cursor()
    #     cur.execute("SELECT * FROM quotes WHERE 1=1", [])
    #     rowsall = cur.fetchall()
    #     # cur.execute("SELECT current_database(), current_user, inet_server_addr();")
    #     print("DB IDENTITY:", cur.fetchone())


    #     print("FETCHED ROWS COUNT:", len(rowsall))
    #     print("ROWS:", rowsall)
    #     if language and language != "all":
    #         query += f" AND language = {ph}"
    #         params.append(language)

    #     if search:
    #         print(f"Searching for '{search}' in language '{language}'")
    #         query += f" AND text LIKE {ph}"
    #         params.append(f"%{search}%")
    #     # query += f" ORDER BY is_favorite DESC, id ASC LIMIT {ph} OFFSET {ph}"
    #     # params.extend([QUOTES_PER_PAGE, offset])
    #     print("FINAL QUERY:", query)
    #     print("PARAMS:", params)

    #     rows = cur.execute(query, params)
    #     print("EXECUTED QUERY.")
    #     print("ROWS:", rows)
    #     retquotes = jsonify([])
    #     if rows is not None:
    #         rows = rows.fetchall()
    #         retquotes = jsonify([
    #             {
    #                 "id": q[0],
    #                 "text": q[1],
    #                 "author": q[2],
    #                 "language": q[3],
    #                 "is_favorite": q[4]
    #             } for q in rows
    #         ])
    #         print(f"Fetched {len(rows)} quotes from database.")
    #         # UPDATE THE query to fetch all when language is all otherwise filter by language
    #     cur.close()
    # return retquotes


# API to make the quote as favorite or unfavorite

@app.route("/wisdomvault/api/favorite/<int:quote_id>", methods=["POST"])
def api_toggle_favorite(quote_id):
    print("TOGGLING FAVORITE FOR QUOTE ID:", quote_id)
    conn = get_db()
    conn.autocommit = True
    cur = get_cursor(conn)
    cur.execute("SELECT current_database(), current_user, inet_server_addr();")
    print("🧠 ADMIN DB IDENTITY:", cur.fetchone())

# with get_db() as conn:
    ph = placeholder()
    params = []
    params.append(quote_id)
    print("cur is closed?", cur.closed)
    cur.execute("SELECT * FROM public.quotes WHERE id = 1")
    print("HARDCODED FETCH:", cur.fetchone())
    cur.execute(
        f"SELECT is_favorite FROM public.quotes WHERE id={ph}",
        params
    )
    current_status = None
    # print("ROW FETCHED FOR FAVORITE STATUS:", cur.fetchone())
    current_status = cur.fetchone()
    # if row is not None:
    #     current_status = row
    # if current_status is None:
    #     return jsonify({"error": "Quote not found"}), 404

    print("CURRENT STATUS:", current_status['is_favorite'])
    new_status = False if current_status['is_favorite'] else True
    print("NEW STATUS TO SET:", new_status)
    cur.execute(
        f"UPDATE quotes SET is_favorite={ph} WHERE id={ph}",
        (new_status, quote_id)
    )
    conn.commit()
    cur.close()
    # conn.close()
    return jsonify({"success": True})
    # return jsonify({"id": quote_id, "is_favorite": new_status})

# -------- ADMIN PANEL --------
@app.route("/wisdomvault/admin")
def admin():
    conn = get_db()
    conn.autocommit = True
    cur = get_cursor(conn)
    print("---- DEBUG START ----")
    print("API:", request.path)
    print("AUTOCOMMIT:", conn.autocommit)
    print("ISOLATION:", conn.isolation_level)

    cur.execute("SHOW search_path;")
    print("SEARCH_PATH:", cur.fetchone())

    cur.execute("SELECT current_database(), current_user, inet_server_addr();")
    print("DB IDENTITY:", cur.fetchone())

    # print("QUERY:", query)
    # print("PARAMS:", params)
    print("CURSOR TYPE:", type(cur))
    print("---- DEBUG END ----")


    # with get_db() as conn:
    quotes = []
    print("CURSOR CLOSED:", cur.closed)
    cur.execute("SELECT * FROM public.quotes ORDER BY id ASC")
    # print("EXECUTED ADMIN QUERY.")
    # print("ROWS:", rows.fetchall())
    rows = cur.fetchall()
    print("ROWS TYPE:", type(rows))
    print("ROWS:", rows)
    if rows is not None:
        print("ROWS FETCHED:", len(rows))
        quotes = rows
        # quotes = [{"id": r[0], "text": r[1], "author": r[2], "language": r[3], "is_favorite": r[4]} for r in rows]
    cur.close()
        # conn.close()

    return render_template("admin.html", quotes=quotes)

@app.route("/wisdomvault/admin/create", methods=["GET", "POST"])
def create_quote():
    print("USING POSTGRES:", IS_POSTGRES)
    if request.method == "POST":
        quote = request.form["text"]
        language = request.form["language"]
        author = request.form.get("author", "").strip()
        print("🔥 ADMIN CREATE QUOTE ROUTE HIT")
        print("FORM DATA:", dict(request.form))
        if not author:
            author = "Unknown"
        with get_db() as conn:
            try:
                print("Inserting quote into database...")
                cur = conn.cursor()
                ph = placeholder()
                cur.execute(
                    f"INSERT INTO quotes (text, author, language) VALUES ({ph}, {ph}, {ph})",
                    (quote, author, language)
                )
                conn.commit()
                # cur.close()
            except Exception as e:
                print("Error preparing to insert quote:", e)
                conn.rollback()
            finally:
                cur.close()
                # conn.close()
    return redirect(url_for("admin"))

    # return render_template("admin.html")
@app.route("/wisdomvault/admin/update/<int:quote_id>", methods=["POST"])
def update_quote(quote_id):
    new_text = request.form["text"]
    new_language = request.form["language"]

    with get_db() as conn:
        cur = conn.cursor()
        ph = placeholder()
        cur.execute(
            f"UPDATE quotes SET text={ph}, language={ph} WHERE id={ph}",
            (new_text, new_language, quote_id)
        )
        cur.close()
    conn.commit()
    return redirect(url_for("admin"))

@app.route("/wisdomvault/admin/delete/<int:quote_id>", methods=["POST"])
def delete_quote(quote_id):
    with get_db() as conn:
        cur = conn.cursor()
        ph = placeholder()
        cur.execute(f"DELETE FROM quotes WHERE id={ph}", (quote_id,))
        cur.close()
    conn.commit()
    return redirect(url_for("admin"))

@app.route("/")
def myprofile():
    return render_template("myprofile.html", profile=PROFILE)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
    # app.run(debug=True)
