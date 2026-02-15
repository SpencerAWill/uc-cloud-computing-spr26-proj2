from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this to a random secret key

# File upload configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
DATABASE_PATH = os.path.join(BASE_DIR, 'app.db')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create uploads folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def count_words(filepath):
    try:
        with open(filepath, 'r') as f:
            content = f.read()
            words = content.split()
            return len(words)
    except:
        return 0

# Database setup
def init_db():
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT PRIMARY KEY,
                  password TEXT,
                  firstname TEXT,
                  lastname TEXT,
                  email TEXT,
                  address TEXT,
                  filename TEXT,
                  wordcount INTEGER)''')
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('register.html')

@app.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']
    firstname = request.form['firstname']
    lastname = request.form['lastname']
    email = request.form['email']
    address = request.form['address']

    conn = get_db_connection()
    c = conn.cursor()

    # Check if username already exists
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    if c.fetchone():
        conn.close()
        flash('Username already exists. Please choose a different username.')
        return redirect(url_for('index'))

    # Handle file upload
    filename = None
    wordcount = 0
    if 'file' in request.files:
        file = request.files['file']
        if file and file.filename:
            # Save file with username prefix to avoid conflicts
            filename = f"{username}_{file.filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            # Count words in the file
            wordcount = count_words(filepath)

    # Insert new user
    c.execute("INSERT INTO users (username, password, firstname, lastname, email, address, filename, wordcount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
              (username, password, firstname, lastname, email, address, filename, wordcount))
    conn.commit()
    conn.close()

    return redirect(url_for('profile', username=username))

@app.route('/profile/<username>')
def profile(username):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()

    if user is None:
        flash('User not found.')
        return redirect(url_for('login_page'))

    return render_template('profile.html', user=user)

@app.route('/download/<username>')
def download(username):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT filename FROM users WHERE username=?", (username,))
    result = c.fetchone()
    conn.close()

    if result and result['filename']:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], result['filename'])
        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True)

    flash('File not found.')
    return redirect(url_for('profile', username=username))

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()

    if user:
        session['username'] = username
        return redirect(url_for('profile', username=username))
    else:
        flash('Invalid username or password. Please try again.')
        return redirect(url_for('login_page'))

if __name__ == '__main__':
    app.run(debug=True)
