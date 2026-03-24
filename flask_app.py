import threading
import time
from flask import Flask, jsonify, render_template, redirect, url_for, request, session, flash
from app.database import get_connection, hash_password, verify_password

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = 'your_secret_key_here'  # Change to a secure key

def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

def rowlist_to_dicts(cursor, rows):
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, r)) for r in rows]

def sensor_worker():
    from app.serial_reader import read_serial_data
    read_serial_data()

def scheduler_worker():
    from app.scheduler import check_and_dispense
    while True:
        check_and_dispense()
        time.sleep(60)

_sensor_thread = None
_scheduler_thread = None

def start_sensor_thread():
    global _sensor_thread
    if _sensor_thread is None or not _sensor_thread.is_alive():
        _sensor_thread = threading.Thread(target=sensor_worker, daemon=True)
        _sensor_thread.start()

def start_scheduler_thread():
    global _scheduler_thread
    if _scheduler_thread is None or not _scheduler_thread.is_alive():
        _scheduler_thread = threading.Thread(target=scheduler_worker, daemon=True)
        _scheduler_thread.start()

@app.route("/")
def index():
    if 'user' in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT password_hash, role FROM users WHERE username=?", (username,))
        result = cur.fetchone()
        conn.close()
        if result and verify_password(password, result[0]):
            session['user'] = username
            session['role'] = result[1]
            return redirect(url_for("dashboard"))
        flash("Invalid credentials")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop('user', None)
    session.pop('role', None)
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    start_sensor_thread()
    start_scheduler_thread()
    return render_template("dashboard.html", user=session.get('user'), role=session.get('role'))

@app.route("/vitals")
@login_required
def vitals():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM sensor_logs")
    total_logs = cur.fetchone()[0]
    cur.execute("SELECT AVG(temperature), AVG(heart_rate), AVG(spo2) FROM sensor_logs")
    avg_temp, avg_hr, avg_spo2 = cur.fetchone()
    conn.close()
    return render_template(
        "vitals.html",
        total_logs=total_logs,
        avg_temp=round(avg_temp or 0, 1),
        avg_hr=round(avg_hr or 0, 1),
        avg_spo2=round(avg_spo2 or 0, 1),
    )

@app.route("/register_patient", methods=["GET", "POST"])
@login_required
def register_patient():
    if request.method == "POST":
        data = request.form
        from app.patient import register_patient
        register_patient(
            data["name"], data["room"], int(data["age"]), data["gender"], data["contact"],
            data["medicine"], data["dosage"], data["schedule"]
        )
        return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/request_password_change", methods=["GET", "POST"])
@login_required
def request_password_change():
    if session.get('role') == 'admin':
        flash("Admins cannot request password changes here.")
        return redirect(url_for('dashboard'))
    if request.method == "POST":
        new_password = request.form['new_password']
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO password_requests (username, new_password_hash) VALUES (?, ?)", (session['user'], hash_password(new_password)))
        conn.commit()
        conn.close()
        flash("Password change request submitted to admin.")
        return redirect(url_for('dashboard'))
    return render_template("request_password.html")

@app.route("/admin_password_requests")
@login_required
def admin_password_requests():
    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT request_id, username, requested_at FROM password_requests WHERE status='pending'")
    requests = cur.fetchall()
    conn.close()
    return render_template("admin_requests.html", requests=requests)

@app.route("/approve_request/<int:request_id>", methods=["POST"])
@login_required
def approve_request(request_id):
    if session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT username, new_password_hash FROM password_requests WHERE request_id=? AND status='pending'", (request_id,))
    result = cur.fetchone()
    if result:
        username, new_hash = result
        cur.execute("UPDATE users SET password_hash=? WHERE username=?", (new_hash, username))
        cur.execute("UPDATE password_requests SET status='approved' WHERE request_id=?", (request_id,))
        conn.commit()
        flash(f"Password changed for {username}.")
    conn.close()
    return redirect(url_for('admin_password_requests'))

@app.route("/patients")
@login_required
def list_patients():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients ORDER BY patient_id")
    rows = cur.fetchall()
    conn.close()
    return jsonify(rowlist_to_dicts(cur, rows))

@app.route("/sensor_logs")
@login_required
def list_sensor_logs():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_logs ORDER BY recorded_at DESC LIMIT 100")
    rows = cur.fetchall()
    conn.close()
    return jsonify(rowlist_to_dicts(cur, rows))
