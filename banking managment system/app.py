import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
import google.generativeai as genai

# --- FLASK SETUP ---
app = Flask(__name__)
app.secret_key = "secret123"

# --- AI HELPDESK SETUP ---
# WARNING: Put your NEW API key here. Keep it secret!
genai.configure(api_key="AIzaSyCQIZLYkJND4srh1FROpTx50TufqPOd-9o") 
ai_model = genai.GenerativeModel('gemini-1.5-flash')

# --- DATABASE SETUP ---
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="ms1634@shinde",
        database="banking_management_system",
        port=3306
    )

# ==========================================
# PUBLIC ROUTES
# ==========================================
@app.route("/")
def home():
    return render_template("index.html")

# ==========================================
# ADMIN PORTAL ROUTES
# ==========================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user:
            session["admin"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html")

@app.route("/open_account", methods=["GET", "POST"])
def open_account():
    if "admin" not in session:
        return redirect(url_for("login"))
        
    if request.method == "POST":
        acc_no = request.form.get("account_no")
        name = request.form.get("name")
        balance = request.form.get("balance")
        password = request.form.get("password")

        db = get_db()
        cursor = db.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO accounts (account_no, name, balance, password) VALUES (%s, %s, %s, %s)",
                (acc_no, name, balance, password)
            )
            if float(balance) > 0:
                cursor.execute(
                    "INSERT INTO transactions (account_no, transaction_type, amount) VALUES (%s, %s, %s)",
                    (acc_no, "Deposit", balance)
                )
            db.commit()
            flash(f"Account {acc_no} successfully created for {name}!", "success")
        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Database Error: {err}", "error")
        finally:
            cursor.close()
            db.close()

        return redirect(url_for("dashboard"))
    return render_template("open_account.html")

@app.route("/deposit", methods=["GET", "POST"])
def deposit():
    if "admin" not in session: return redirect(url_for("login"))
    if request.method == "POST":
        acc_no = request.form.get("account_no")
        amount = request.form.get("amount")

        db = get_db()
        cursor = db.cursor()
        cursor.execute("UPDATE accounts SET balance = balance + %s WHERE account_no=%s", (amount, acc_no))
        cursor.execute("INSERT INTO transactions (account_no, transaction_type, amount) VALUES (%s, %s, %s)", (acc_no, "Deposit", amount))
        db.commit()
        cursor.close()
        db.close()

        flash(f"Successfully deposited {amount} into account {acc_no}", "success")
        return redirect(url_for("dashboard"))
    return render_template("deposit.html")

@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    if "admin" not in session: return redirect(url_for("login"))
    if request.method == "POST":
        acc_no = request.form.get("account_no")
        amount = float(request.form.get("amount"))

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT balance FROM accounts WHERE account_no=%s", (acc_no,))
        row = cursor.fetchone()

        if row:
            if row[0] >= amount:
                cursor.execute("UPDATE accounts SET balance = balance - %s WHERE account_no=%s", (amount, acc_no))
                cursor.execute("INSERT INTO transactions (account_no, transaction_type, amount) VALUES (%s, %s, %s)", (acc_no, "Withdraw", amount))
                db.commit()
                flash(f"Successfully withdrew {amount} from account {acc_no}", "success")
            else:
                flash("Error: Insufficient funds for this withdrawal.", "error")
        else:
            flash("Error: Account not found.", "error")

        cursor.close()
        db.close()
        return redirect(url_for("dashboard"))
    return render_template("withdrawl.html")

@app.route("/search", methods=["GET", "POST"])
def search():
    if "admin" not in session: return redirect(url_for("login"))
    result = None
    if request.method == "POST":
        acc_no = request.form.get("account_no")
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM accounts WHERE account_no=%s", (acc_no,))
        result = cursor.fetchone()
        cursor.close()
        db.close()
    return render_template("search.html", result=result)

@app.route("/report")
def report():
    if "admin" not in session: return redirect(url_for("login"))
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM accounts")
    accounts = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template("report.html", accounts=accounts)

@app.route("/statement", methods=["GET", "POST"])
def statement():
    if "admin" not in session: return redirect(url_for("login"))
    transactions = None
    acc_no = None
    if request.method == "POST":
        acc_no = request.form.get("account_no")
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM transactions WHERE account_no=%s ORDER BY created_at DESC", (acc_no,))
        transactions = cursor.fetchall()
        cursor.close()
        db.close()
        if not transactions:
            flash(f"No transactions found for account {acc_no}.", "error")
    return render_template("statement.html", transactions=transactions, acc_no=acc_no)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ==========================================
# CUSTOMER PORTAL ROUTES
# ==========================================
@app.route("/customer_login", methods=["GET", "POST"])
def customer_login():
    if request.method == "POST":
        acc_no = request.form.get("account_no")
        password = request.form.get("password")

        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM accounts WHERE account_no=%s AND password=%s", (acc_no, password))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user:
            session["customer"] = user["account_no"]
            session["customer_name"] = user["name"]
            return redirect(url_for("customer_dashboard"))
        else:
            flash("Invalid Account Number or Password", "error")

    return render_template("customer_login.html")

@app.route("/customer_dashboard")
def customer_dashboard():
    if "customer" not in session:
        return redirect(url_for("customer_login"))
        
    acc_no = session["customer"]
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT balance FROM accounts WHERE account_no=%s", (acc_no,))
    account = cursor.fetchone()
    
    cursor.execute("SELECT * FROM transactions WHERE account_no=%s ORDER BY created_at DESC", (acc_no,))
    transactions = cursor.fetchall()
    
    cursor.close()
    db.close()

    return render_template("customer_dashboard.html", balance=account["balance"], transactions=transactions)

@app.route("/customer_logout")
def customer_logout():
    session.pop("customer", None)
    session.pop("customer_name", None)
    return redirect(url_for("home"))

# ==========================================
# AI HELPDESK ROUTE
# ==========================================
@app.route("/ai_chat", methods=["POST"])
def ai_chat():
    user_msg = request.json.get("message", "")
    
    bank_context = f"""
    You are the official AI Helpdesk Assistant for 'Mahesh Co-op Bank'. 
    You are polite, professional, and helpful. 
    Keep your answers brief (1-3 sentences). 
    If a user asks how to do something, tell them to use the Admin Dashboard on the left panel.
    The user just said: {user_msg}
    """
    
    try:
        response = ai_model.generate_content(bank_context)
        bot_reply = response.text
    except Exception as e:
        print(f"AI Error: {e}")
        bot_reply = "I am currently updating my systems. Please try again in a moment!"

    return jsonify({"reply": bot_reply})

# ==========================================
# MAIN EXECUTION & STARTUP CHECKS
# ==========================================
if __name__ == "__main__":
    # Force creation of base.html if it doesn't exist yet
    template_path = os.path.join('templates', 'base.html')
    if not os.path.exists(template_path):
        os.makedirs('templates', exist_ok=True) # Ensure the folder exists too!
        with open(template_path, 'w', encoding='utf-8') as f:
            f.write("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{% block title %}Mahesh Co-op Bank{% endblock %}</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
</head>
<body>
    <div class="app-layout">
        <aside class="sidebar">
            <div class="sidebar-brand">
                <i class="fas fa-university logo-icon"></i>
                <h2>Mahesh Co-op</h2>
            </div>
            <nav class="sidebar-nav">
                {% block sidebar %}{% endblock %}
            </nav>
        </aside>
        <main class="main-content">
            <header class="top-bar">
                <div class="page-title">
                    <h3>{% block page_header %}Bank Dashboard{% endblock %}</h3>
                </div>
                <div class="user-info">
                    <i class="fas fa-user-circle" style="font-size: 24px; color: #004c99;"></i>
                    <a href="/logout" class="logout-link">Secure Logout</a>
                </div>
            </header>
            <div class="content-wrapper">
                {% block content %}{% endblock %}
            </div>
        </main>
    </div>
</body>
</html>""")
            print("🚨 AUTOMATIC FIX: I just created base.html inside the templates folder for you! 🚨")
            
    # Start the server
    app.run(debug=True)