from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
from datetime import datetime 
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)
app.secret_key = "hostelguard-secret-key-change-later"
@app.template_filter("nice_date")
def nice_date(value):
    try:
        dt = datetime.fromisoformat(value)
        return dt.strftime("%d %b %Y, %I:%M %p")
    except:
        return value
def get_db():
    conn = sqlite3.connect("hostel5.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            room TEXT,
            Email TEXT UNIQUE,
            password TEXT,
            role TEXT DEFAULT 'student'
        )
    """)
    conn.execute("CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, student_name TEXT, room TEXT, place TEXT, out_time TEXT, return_time TEXT, type TEXT, reason TEXT, from_date TEXT, to_date TEXT, status TEXT)")
    conn.execute("INSERT OR IGNORE INTO users (name, room, Email, password, role) VALUES (?, ?, ?, ?, ?)", ("Warden", "Office", "warden@gmail.com", generate_password_hash("warden123"), "warden"))
    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()
        if user and user["role"] == "student" and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["room"] = user["room"]
            session["role"] = user["role"]
            if user["role"] == "warden":
                return redirect("/warden")
            return redirect("/student")
        return render_template("login.html", error="Email and password doesn't match")
    return render_template("login.html", error=None)

@app.route("/warden/login", methods=["GET", "POST"])
def warden_login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()
        if user and user["role"] == "warden" and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["room"] = user["room"]
            session["role"] = user["role"]
            return redirect("/warden")
        return render_template("warden_login.html", error="Email and password doesn't match")
    return render_template("warden_login.html", error=None)
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/student")
def student():
    if "user_id" not in session:
        return redirect("/")
    return render_template("student.html")

@app.route("/submit", methods=["POST"])
def submit():
    if "user_id" not in session:
        return redirect("/")
    conn = get_db()
    conn.execute(
        "INSERT INTO requests (student_name, room, place, reason, out_time, return_time, status) VALUES (?, ?, ?, ?, ?, ?, 'Pending')",
        (
            session["name"],
            session["room"],
            request.form["place"],
            request.form["reason"],
            request.form["out_time"],
            request.form["return_time"],
        ),
    )
    conn.commit()
    conn.close()
    return redirect("/status")

@app.route("/warden")
def warden():
    if session.get("role") != "warden":
        return redirect("/")
    conn = get_db()
    requests = conn.execute(
        "SELECT * FROM requests WHERE status = 'Pending' ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return render_template("warden.html", requests=requests)

    conn.commit()
    conn.close()
    return redirect("/student?sent=1")

@app.route("/approve/<int:req_id>", methods=["POST"])
def approve(req_id):
    conn = get_db()
    conn.execute("UPDATE requests SET status = 'Approved' WHERE id = ?", (req_id,))
    conn.commit()
    conn.close()
    return redirect("/warden")

@app.route("/reject/<int:req_id>", methods=["POST"])
def reject(req_id):
    conn = get_db()
    conn.execute("UPDATE requests SET status = 'Rejected' WHERE id = ?", (req_id,))
    conn.commit()
    conn.close()
    return redirect("/warden")
@app.route("/status")
def status():
    if "user_id" not in session:
        return redirect("/")
    conn = get_db()
    requests = conn.execute(
        "SELECT * FROM requests WHERE student_name = ? AND room = ? ORDER BY id DESC",
        (session["name"], session["room"]),
    ).fetchall()
    conn.close()
    return render_template("status.html", requests=requests, searched=True)
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        room = request.form["room"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, room, email, password) VALUES (?, ?, ?, ?)",
                (name, room, email, password),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return render_template("register.html", error="Email already registered. Please login.")
        conn.close()
        return redirect("/")
    return render_template("register.html", error=None)
if __name__ == "__main__":
     port = int(os.environ.get("PORT", 5000))
     app.run(host="0.0.0.0", port=port)