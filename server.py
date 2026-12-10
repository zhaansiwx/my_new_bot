import sqlite3
from datetime import datetime
import bcrypt
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Library API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- ДЕРЕКҚОР ----------
def get_db():
    conn = sqlite3.connect("library.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""CREATE TABLE IF NOT EXISTS readers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )""")

    cursor.execute("""CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        available INTEGER NOT NULL DEFAULT 1
    )""")

    cursor.execute("""CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reader_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        returned INTEGER NOT NULL DEFAULT 0
    )""")

    conn.commit()
    conn.close()

init_db()

# ---------- СХЕМАЛАР ----------
class UserIn(BaseModel):
    username: str
    password: str

class BookIn(BaseModel):
    title: str
    author: str

class LoanIn(BaseModel):
    reader_id: int
    book_id: int

# ---------- AUTH ----------
@app.post("/register", status_code=201)
def register(user: UserIn):
    pw_hash = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO readers (username, password_hash) VALUES (?, ?)",
            (user.username, pw_hash)
        )
        conn.commit()
        new_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(400, "Логин бос емес")
    conn.close()
    return {"id": new_id, "username": user.username}

@app.post("/login")
def login(user: UserIn):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM readers WHERE username = ?", (user.username,))
    row = cursor.fetchone()
    conn.close()
    if not row or not bcrypt.checkpw(user.password.encode(), row["password_hash"].encode()):
        raise HTTPException(401, "Қате логин немесе құпиясөз")
    return {"id": row["id"], "username": row["username"]}

# ---------- BOOKS CRUD ----------
@app.get("/books")
def get_books():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM books")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/books", status_code=201)
def add_book(book: BookIn):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO books (title, author) VALUES (?, ?)",
        (book.title, book.author)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id, "title": book.title, "author": book.author, "available": 1}

@app.put("/books/{book_id}")
def update_book(book_id: int, book: BookIn):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE books SET title = ?, author = ? WHERE id = ?",
        (book.title, book.author, book_id)
    )
    conn.commit()
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(404, "Кітап табылмады")
    conn.close()
    return {"id": book_id, "title": book.title, "author": book.author}

@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(404, "Кітап табылмады")
    conn.close()
    return {"message": "Өшірілді"}

# ---------- LOANS ----------
@app.post("/loans", status_code=201)
def take_book(loan: LoanIn):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO loans (reader_id, book_id) VALUES (?, ?)",
        (loan.reader_id, loan.book_id)
    )
    cursor.execute("UPDATE books SET available = 0 WHERE id = ?", (loan.book_id,))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id, "reader_id": loan.reader_id, "book_id": loan.book_id}

@app.put("/loans/{loan_id}/return")
def return_book(loan_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
    cursor.execute("SELECT book_id FROM loans WHERE id = ?", (loan_id,))
    row = cursor.fetchone()
    if row:
        cursor.execute("UPDATE books SET available = 1 WHERE id = ?", (row["book_id"],))
    conn.commit()
    conn.close()
    return {"message": "Қайтарылды"}