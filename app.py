from flask import Flask, render_template, request, redirect, session
import sqlite3
import datetime
import speech_recognition as sr

app = Flask(__name__)
app.secret_key = "secret123"

# ---------- DATABASE ----------
def db():
    return sqlite3.connect("attendance.db")

def create_tables():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        date TEXT,
        time TEXT
    )
    """)

    conn.commit()
    conn.close()

create_tables()

# ---------- HOME ----------
@app.route('/')
def home():
    return render_template('index.html')


# ---------- REGISTER ----------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = db()
        cur = conn.cursor()
        cur.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                    (name,email,password))
        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('register.html')


# ---------- LOGIN ----------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?",
                    (email,password))
        user = cur.fetchone()
        conn.close()

        if user:
            session['user'] = user[1]
            return redirect('/dashboard')
        else:
            return "Invalid Login"

    return render_template('login.html')


# ---------- FORGOT PASSWORD ----------
@app.route('/forgot', methods=['GET','POST'])
def forgot():
    if request.method == 'POST':
        email = request.form['email']
        newpass = request.form['password']

        conn = db()
        cur = conn.cursor()
        cur.execute("UPDATE users SET password=? WHERE email=?",
                    (newpass, email))
        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('forgot.html')


# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    return render_template('dashboard.html', name=session['user'])


# ---------- MARK ATTENDANCE ----------
@app.route('/mark', methods=['POST'])
def mark():
    if 'user' not in session:
        return redirect('/login')

    name = session['user']
    now = datetime.datetime.now()

    conn = db()
    cur = conn.cursor()
    cur.execute("INSERT INTO attendance(name,date,time) VALUES(?,?,?)",
                (name, str(now.date()), str(now.time())))
    conn.commit()
    conn.close()

    return redirect('/dashboard')


# ---------- VOICE ----------
def voice_input():
    r = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("Speak...")
            r.adjust_for_ambient_noise(source)
            audio = r.listen(source)

        text = r.recognize_google(audio)
        return text.lower()

    except:
        return "error"


@app.route('/voice')
def voice():
    if 'user' not in session:
        return redirect('/login')

    command = voice_input()

    if "attendance" in command:
        return redirect('/mark')

    return f"Command: {command}"


# ---------- REPORT ----------
@app.route('/report')
def report():
    if 'user' not in session:
        return redirect('/login')

    conn = db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM attendance")
    data = cur.fetchall()
    conn.close()

    return render_template('report.html', data=data)


# ---------- DELETE ACCOUNT ----------
@app.route('/delete_account')
def delete_account():
    if 'user' not in session:
        return redirect('/login')

    name = session['user']

    conn = db()
    cur = conn.cursor()

    # delete user
    cur.execute("DELETE FROM users WHERE name=?", (name,))

    # delete attendance
    cur.execute("DELETE FROM attendance WHERE name=?", (name,))

    conn.commit()
    conn.close()

    session.clear()
    return redirect('/register')


# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ---------- RUN ----------
if __name__ == '__main__':
    app.run(debug=True)