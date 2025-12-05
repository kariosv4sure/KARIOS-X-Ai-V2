import os
import json
import re
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import requests

# 🔑 Load environment variables
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", None)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "karios-dev-key")

# 🛠️ Project folders & files
USERS_FILE = "users/users.json"
os.makedirs("users", exist_ok=True)
if not os.path.exists(USERS_FILE):
    with open(USERS_FILE, "w") as f:
        json.dump({}, f)

# 📜 Helpers
def load_users():
    with open(USERS_FILE) as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def is_valid_email(email):
    return re.match(r"[^@]+@[^@]+\.[^@]+", email)

def is_strong_password(p):
    return (
        len(p) >= 8 and
        re.search(r"[A-Z]", p) and
        re.search(r"[a-z]", p) and
        re.search(r"[0-9]", p) and
        re.search(r"[!@#\$%\^&\*]", p)
    )

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if 'email' not in session:
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapper

# 🌍 Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email'].lower()
        username = request.form['username']
        password = request.form['password']

        if not is_valid_email(email):
            flash("📛 That email isn’t valid. Try again.")
            return redirect(url_for('register'))

        if not is_strong_password(password):
            flash("🛡️ Weak password. Use uppercase, lowercase, numbers & symbols (8+ chars).")
            return redirect(url_for('register'))

        users = load_users()
        if email in users:
            flash("⚠️ Email already registered. Try logging in.")
            return redirect(url_for('register'))

        users[email] = {
            "username": username,
            "password": generate_password_hash(password)
        }
        save_users(users)

        session['email'] = email
        session['username'] = username
        flash("🎉 Welcome aboard! Let's get learning ❤️")
        return redirect(url_for('dashboard'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].lower()
        password = request.form['password']
        users = load_users()

        if email not in users or not check_password_hash(users[email]['password'], password):
            flash("🚫 Oops! Wrong email or password. Try again.")
            return redirect(url_for('login'))

        session['email'] = email
        session['username'] = users[email]['username']
        flash("✅ Logged in! Let's crush those questions 💪")
        return redirect(url_for('dashboard'))

    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user={
        "email": session['email'],
        "username": session['username']
    })

@app.route('/logout')
def logout():
    session.clear()
    flash("👋 You’re logged out. See you soon!")
    return redirect(url_for('index'))

# 🔥 Ask AI with friendly, teacher-like responses
@app.route('/ask', methods=['GET', 'POST'])
@login_required
def ask():
    if request.method == 'POST':
        question = request.form.get("question", "").strip()
        if not question:
            flash("⚠️ You forgot to type your question! Try again ❤️")
            return redirect(url_for('ask'))

        # 👑 Creator question
        creator_q = question.lower()
        if any(p in creator_q for p in [
            "who created you", "who made you", "who built you",
            "who programmed you", "who is your creator", "who coded you"
        ]):
            answer = (
                "Hey! 😎 I was lovingly crafted by Ifeanyichukwu Collins Chibueze ❤️. "
                "Founder of KV LABS and the brain behind this exam helper. "
                "You’re in good hands!"
            )
            return render_template("result.html", answer=answer)

        # 🔑 Groq API models to try
        models_to_try = [
            "openai/gpt-oss-20b",
            "moonshotai/kimi-k2-instruct",
            "meta-llama/llama-4-maverick-17b-128e-instruct",
            "llama-3.1-8b-instant",
            "openai/gpt-oss-120b",
            "qwen/qwen3-32b"
        ]

        answer = None
        if GROQ_API_KEY:
            for model in models_to_try:
                try:
                    prompt = (
                        f"Answer like a friendly teacher ❤️. Give short, easy steps, "
                        f"number each step on its own line. Make it clear and student-friendly:\n\n{question}"
                    )
                    res = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        json={
                            "messages": [{"role": "user", "content": prompt}],
                            "model": model
                        },
                        headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                        timeout=30
                    )
                    res.raise_for_status()
                    raw_answer = res.json()['choices'][0]['message']['content'].strip()

                    # Clean formatting
                    answer = re.sub(r"[\\*]", "", raw_answer)
                    answer = re.sub(r"\s*\n\s*", "\n", answer).strip()
                    break
                except Exception:
                    continue

        if not answer:
            answer = f"💡 Hey! I see you asked: '{question}' ❤️. My AI brain is offline, but it will answer once connected!"

        return render_template("result.html", answer=answer)

    return render_template('ask.html', username=session['username'])


if __name__ == "__main__":
    app.run(debug=False)
