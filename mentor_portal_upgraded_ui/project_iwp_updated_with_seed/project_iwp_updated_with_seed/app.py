from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_mysqldb import MySQL
from functools import wraps
import MySQLdb.cursors
import os

# Initialize Flask app
app = Flask(__name__)

# Secret key
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "super_secret_key_change_this")

# Database config
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'       # change if needed
app.config['MYSQL_PASSWORD'] = "gokul#0317"   # change if needed
app.config['MYSQL_DB'] = 'mentor_portal'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)


# ---------- LOGIN DECORATOR ----------
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            if role and session['user']['role'] != role:
                flash("Access denied.")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapped
    return decorator


# ---------- ROUTES ----------
@app.route("/")
def index():
    if 'user' in session:
        if session['user']['role'] == 'mentor':
            return redirect(url_for('mentor_dashboard'))
        else:
            return redirect(url_for('mentee_dashboard'))
    return render_template("index.html")


# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cursor.fetchone()
        cursor.close()

        # Use 'password' instead of 'password_hash'
        if user and user['password'] == password:  # plain text check
            session['user'] = {
                'id': user['id'],
                'username': user['username'],
                'role': user['role']
            }
            return redirect(url_for('index'))

        flash("Invalid username or password.")
    return render_template("login.html")



# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('index'))


# ---------- MENTOR DASHBOARD ----------
@app.route("/mentor")
@login_required(role="mentor")
def mentor_dashboard():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM mentees WHERE mentor_id=%s", (session['user']['id'],))
    mentees = cursor.fetchall()
    cursor.close()
    return render_template("mentor_dashboard.html", mentees=mentees)


# ---------- MENTOR: ADD MENTEE ----------
@app.route("/mentor/add", methods=["GET", "POST"])
@login_required(role="mentor")
def mentor_add_mentee():
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        marks = request.form.get('marks') or 0

        cursor = mysql.connection.cursor()
        cursor.execute(
            "INSERT INTO mentees (name,email,marks,mentor_id) VALUES (%s,%s,%s,%s)",
            (name, email, marks, session['user']['id'])
        )
        mysql.connection.commit()
        cursor.close()

        flash("Mentee added successfully.")
        return redirect(url_for('mentor_dashboard'))

    return render_template("mentor_add.html")


# ---------- MENTOR: EDIT MENTEE ----------
@app.route("/mentor/edit/<int:mentee_id>", methods=["GET", "POST"])
@login_required(role="mentor")
def mentor_edit_mentee(mentee_id):
    cursor = mysql.connection.cursor()
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        marks = request.form.get('marks') or 0

        cursor.execute(
            "UPDATE mentees SET name=%s,email=%s,marks=%s WHERE id=%s AND mentor_id=%s",
            (name, email, marks, mentee_id, session['user']['id'])
        )
        mysql.connection.commit()
        cursor.close()

        flash("Mentee updated successfully.")
        return redirect(url_for('mentor_dashboard'))

    cursor.execute("SELECT * FROM mentees WHERE id=%s AND mentor_id=%s",
                   (mentee_id, session['user']['id']))
    mentee = cursor.fetchone()
    cursor.close()

    if not mentee:
        flash("Mentee not found or access denied.")
        return redirect(url_for('mentor_dashboard'))

    return render_template("mentor_edit.html", mentee=mentee)


# ---------- MENTOR: DELETE MENTEE ----------
@app.route("/mentor/delete/<int:mentee_id>", methods=["POST"])
@login_required(role="mentor")
def mentor_delete_mentee(mentee_id):
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM mentees WHERE id=%s AND mentor_id=%s",
                   (mentee_id, session['user']['id']))
    mysql.connection.commit()
    cursor.close()

    flash("Mentee deleted successfully.")
    return redirect(url_for('mentor_dashboard'))


# ---------- MENTOR MEETINGS ----------
@app.route("/mentor/meetings")
@login_required(role="mentor")
def mentor_meetings():
    mentor_id = session["user"]["id"]

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT m.id, m.title, m.scheduled_at, me.name AS mentee_name, m.feedback
        FROM meetings m
        JOIN mentees me ON m.mentee_id = me.id
        WHERE m.mentor_id = %s
        ORDER BY m.scheduled_at ASC
    """, (mentor_id,))
    meetings = cur.fetchall()
    cur.close()

    return render_template("mentor_meetings.html", meetings=meetings)


@app.route("/mentor/meetings/add", methods=["GET", "POST"])
@login_required(role="mentor")
def mentor_add_meeting():
    mentor_id = session["user"]["id"]

    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name FROM mentees WHERE mentor_id=%s", (mentor_id,))
    mentees = cur.fetchall()

    if request.method == "POST":
        title = request.form["title"]
        mentee_id = request.form["mentee_id"]
        scheduled_at = request.form["scheduled_at"]

        cur.execute("""
            INSERT INTO meetings (title, mentor_id, mentee_id, scheduled_at)
            VALUES (%s, %s, %s, %s)
        """, (title, mentor_id, mentee_id, scheduled_at))
        mysql.connection.commit()
        cur.close()

        flash("Meeting scheduled successfully!")
        return redirect(url_for("mentor_meetings"))

    cur.close()
    return render_template("mentor_add_meeting.html", mentees=mentees)


@app.route("/mentor/meetings/<int:meeting_id>/feedback", methods=["GET", "POST"])
@login_required(role="mentor")
def mentor_feedback(meeting_id):
    cur = mysql.connection.cursor()

    if request.method == "POST":
        feedback = request.form["feedback"]
        cur.execute("UPDATE meetings SET feedback=%s WHERE id=%s AND mentor_id=%s",
                    (feedback, meeting_id, session["user"]["id"]))
        mysql.connection.commit()
        cur.close()
        flash("Feedback updated successfully!")
        return redirect(url_for("mentor_meetings"))

    cur.execute("""
        SELECT m.id, m.title, m.scheduled_at, me.name AS mentee_name, m.feedback
        FROM meetings m
        JOIN mentees me ON m.mentee_id = me.id
        WHERE m.id=%s AND m.mentor_id=%s
    """, (meeting_id, session["user"]["id"]))
    meeting = cur.fetchone()
    cur.close()

    return render_template("mentor_feedback.html", meeting=meeting)


# ---------- MENTEE DASHBOARD ----------
@app.route("/mentee")
@login_required(role="mentee")
def mentee_dashboard():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM mentees WHERE id=%s", (session['user']['id'],))
    mentee = cursor.fetchone()
    cursor.close()
    return render_template("mentee_dashboard.html", mentee=mentee)


@app.route("/mentee/meetings")
@login_required(role="mentee")
def mentee_meetings():
    mentee_id = session["user"]["id"]

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT m.id, m.title, m.scheduled_at, u.username AS mentor_name, m.feedback
        FROM meetings m
        JOIN users u ON m.mentor_id = u.id
        WHERE m.mentee_id = %s
        ORDER BY m.scheduled_at ASC
    """, (mentee_id,))
    meetings = cur.fetchall()
    cur.close()

    return render_template("mentee_meetings.html", meetings=meetings)


# ---------- REGISTER ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form['username'].strip()
        password = request.form['password']
        role = request.form['role']

        if not username or not password or role not in ("mentor", "mentee"):
            flash("Invalid input.")
            return render_template("register.html")

        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM users WHERE username=%s", (username,))
        if cursor.fetchone():
            cursor.close()
            flash("Username already exists.")
            return render_template("register.html")

        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
            (username, password, role)
        )

        mysql.connection.commit()
        cursor.close()

        flash("Account created successfully. Please login.")
        return redirect(url_for('login'))

    return render_template("register.html")


# ---------- MAIN ----------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")
