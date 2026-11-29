"""Backend: serves the pages and handles registration / login (Flask).
Task & habit data itself lives in the browser's localStorage, one key per user."""
import json, os, re, threading
from pathlib import Path
from flask import Flask, jsonify, redirect, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE = Path(__file__).parent
USERS_FILE = BASE / "users.json"
lock = threading.Lock()

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = os.environ.get("SECRET_KEY") or "dev-fallback-secret-key"
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

USER_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")

def load_users():
    try:
        return json.loads(USERS_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_users(users):
    USERS_FILE.write_text(json.dumps(users, indent=2))

def creds():
    d = request.get_json(silent=True) or {}
    return str(d.get("user_id", "")).strip(), str(d.get("password", ""))

@app.post("/api/register")
def register():
    uid, pw = creds()
    if not USER_RE.match(uid):
        return jsonify(error="User ID must be 3-30 letters, numbers, . _ -"), 400
    if len(pw) < 6:
        return jsonify(error="Password must be at least 6 characters."), 400
    with lock:
        users = load_users()
        if uid.lower() in {u.lower() for u in users}:
            return jsonify(error="That User ID is already taken."), 409
        users[uid] = generate_password_hash(pw)
        save_users(users)
    session["user_id"] = uid
    return jsonify(user_id=uid)

@app.post("/api/login")
def login():
    uid, pw = creds()
    with lock:
        users = load_users()
    match = next((u for u in users if u.lower() == uid.lower()), None)
    if not match or not check_password_hash(users[match], pw):
        return jsonify(error="Invalid User ID or password."), 401
    session["user_id"] = match
    return jsonify(user_id=match)

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)

@app.get("/api/me")
def me():
    uid = session.get("user_id")
    return (jsonify(user_id=uid), 200) if uid else (jsonify(error="Not logged in"), 401)

@app.get("/login")
def login_page():
    if session.get("user_id"):
        return redirect("/")
    return send_from_directory("static", "login.html")

@app.get("/")
def index():
    if not session.get("user_id"):
        return redirect("/login")
    return send_from_directory("static", "index.html")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
