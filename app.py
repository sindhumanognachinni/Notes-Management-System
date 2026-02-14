
# app.py
# Complete Flask app with registration, login, and private notes (CRUD).
# Comments below explain every step for a beginner.

from flask import Flask, render_template, request, redirect, session, flash, url_for
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer

import random

def generate_captcha():
    return str(random.randint(100000, 999999))  # 6-digit number

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Sindhu@2004",
        database="notesdb"
    )


# --------------------
# App Initialization
# --------------------
app = Flask(__name__)
app.secret_key = "myverysecretkey"  # change this in production
mail = Mail(app)
s = URLSafeTimedSerializer(app.secret_key)


# --------------------
# Database Connection Helper
# --------------------
def get_db_connection():
    """
    Create and return a new MySQL connection.
    Edit host/user/password/database if yours are different.
    """
    conn = mysql.connector.connect(
        host="localhost",
        user="root",       # change if your MySQL username is different
        password="Sindhu@2004",       # enter MySQL password if you have one
        database="notesdb" # the DB created from the SQL script above
    )
    return conn

# --------------------
# Home (redirect)
# --------------------
@app.route('/')
def home():
    # If logged in -> show notes, else -> show login
    if 'user_id' in session:
        return redirect('/viewall')
    return redirect('/login')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

# --------------------
# Register Route
# --------------------
from werkzeug.security import generate_password_hash
from flask import request, render_template, redirect, flash

# --------------------
# Register Route
# --------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name  = request.form.get('last_name', '').strip()
        username   = request.form.get('username', '').strip()
        email      = request.form.get('email', '').strip()
        password   = request.form.get('password', '')

        if not first_name or not last_name or not username or not email or not password:
            flash("Please fill all fields.", "danger")
            return redirect('/register')

        hashed_pw = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "SELECT id FROM users WHERE username = %s OR email = %s",
            (username, email)
        )

        if cur.fetchone():
            cur.close()
            conn.close()
            flash("Username or Email already exists.", "danger")
            return redirect('/register')

        cur.execute(
            """
            INSERT INTO users (first_name, last_name, username, email, password)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (first_name, last_name, username, email, hashed_pw)
        )

        conn.commit()
        cur.close()
        conn.close()

        flash("Registration successful! Please login.", "success")
        return redirect('/login')

    return render_template('register.html')

# --------------------
# Login Route
# --------------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    # -------- GET --------
    if request.method == 'GET':
        captcha = generate_captcha()
        session['captcha'] = captcha
        return render_template('login.html', captcha=captcha)

    # -------- POST --------
    username = request.form['username'].strip()
    password = request.form['password']
    captcha_input = request.form['captcha_input']

    # CAPTCHA validation
    if captcha_input != session.get('captcha'):
        flash("Invalid CAPTCHA. Please try again.", "danger")
        return redirect('/login')

    if not username or not password:
        flash("Please enter username and password.", "danger")
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM users WHERE username = %s", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        flash("Login successful!", "success")
        return redirect('/viewall')

    flash("Invalid username or password.", "danger")
    return redirect('/login')

#---------------FORGOT PASSWORD-------------------------------
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        print("➡️ FORGOT PASSWORD POST CALLED")

        email = request.form.get("email")
        print("➡️ EMAIL:", email)

        token = s.dumps(email, salt="password-reset")
        reset_link = url_for("reset_password", token=token, _external=True)
        print("➡️ RESET LINK:", reset_link)

        msg = Message(
            subject="Password Reset",
            sender=app.config["MAIL_USERNAME"],
            recipients=[email],
            body=f"Click this link to reset password:\n{reset_link}"
        )

        print("➡️ BEFORE MAIL SEND")
        mail.send(msg)
        print("✅ AFTER MAIL SEND")

        return "Reset link sent"

    return render_template("forgot_password.html")



app.config.update(
    MAIL_SERVER="smtp.gmail.com",
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USE_SSL=False,
    MAIL_USERNAME="sindhumanognachinni@gmail.com",
    MAIL_PASSWORD="pemvbvahozinrckp"
)

mail = Mail(app)



#---------RESET PASSWORD--------------------

@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    try:
        email = s.loads(token, salt="password-reset", max_age=600)
    except:
        return "Link expired or invalid"

    if request.method == "POST":
        new_password = request.form.get("password")

        if not new_password:
            return "Password required", 400

        # 👉 IKKADA DB update logic (next step lo cheptanu)
        return "Password reset successful"

    return render_template("reset_password.html")



# --------------------
# Logout Route
# --------------------
@app.route('/logout')
def logout():
    # Clear session data
    session.clear()
    flash("You have been logged out.", "info")
    return redirect('/login')

# --------------------
# Add Note (CREATE)
# --------------------
@app.route('/addnote', methods=['GET', 'POST'])
def addnote():
    # Ensure user is logged in
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        user_id = session['user_id']

        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect('/addnote')

        conn = get_db_connection()
        cur = conn.cursor()
        # Save note with user_id to keep notes private
        cur.execute("INSERT INTO notes (title, content, user_id) VALUES (%s, %s, %s)",
                    (title, content, user_id))
        conn.commit()
        cur.close()
        conn.close()

        flash("Note added successfully.", "success")
        return redirect('/viewall')

    # GET -> show add note form
    return render_template('addnote.html')

# --------------------
# View All Notes (READ ALL for logged-in user)
# --------------------
@app.route('/viewall')
def viewall():
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    search = request.args.get('search', '')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    if search:
        cur.execute("""
            SELECT id, title, content, created_at
            FROM notes
            WHERE user_id = %s
            AND (title LIKE %s OR content LIKE %s)
            ORDER BY created_at DESC
        """, (user_id, f"%{search}%", f"%{search}%"))
    else:
        cur.execute("""
            SELECT id, title, content, created_at
            FROM notes
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (user_id,))

    notes = cur.fetchall()
    cur.close()
    conn.close()

    return render_template('viewnotes.html', notes=notes, search=search)


# --------------------
# View Single Note (READ ONE) - restricted
# --------------------
@app.route('/viewnotes/<int:note_id>')
def viewnotes(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    # Select note only if it belongs to current user
    cur.execute("SELECT id, title, content, created_at FROM notes WHERE id = %s AND user_id = %s", (note_id, user_id))
    note = cur.fetchone()
    cur.close()
    conn.close()

    if not note:
        # Either note doesn't exist or doesn't belong to the user
        flash("You don't have access to this note.", "danger")
        return redirect('/viewall')

    return render_template('singlenote.html', note=note)

# --------------------
# Update Note (UPDATE) - restricted
# --------------------
@app.route('/updatenote/<int:note_id>', methods=['GET', 'POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    # Check existence and ownership
    cur.execute("SELECT id, title, content FROM notes WHERE id = %s AND user_id = %s", (note_id, user_id))
    note = cur.fetchone()

    if not note:
        cur.close()
        conn.close()
        flash("You are not authorized to edit this note.", "danger")
        return redirect('/viewall')

    if request.method == 'POST':
        # Get updated data
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect(url_for('updatenote', note_id=note_id))

        # Update query guarded by user_id
        cur.execute("UPDATE notes SET title = %s, content = %s WHERE id = %s AND user_id = %s",
                    (title, content, note_id, user_id))
        conn.commit()
        cur.close()
        conn.close()
        flash("Note updated successfully.", "success")
        return redirect('/viewall')

    # If GET -> render update form with existing note data
    cur.close()
    conn.close()
    return render_template('updatenote.html', note=note)

# --------------------
# Delete Note (DELETE) - restricted
# --------------------
@app.route('/deletenote/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    # This route expects a POST request (safer than GET for delete)
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur = conn.cursor()
    # Delete only if the note belongs to the current user
    cur.execute("DELETE FROM notes WHERE id = %s AND user_id = %s", (note_id, user_id))
    conn.commit()
    cur.close()
    conn.close()
    flash("Note deleted.", "info")
    return redirect('/viewall')

# --------------------
# Run App
# --------------------
if __name__ == '__main__':
    # debug=True for development only
    app.run(debug=True) 