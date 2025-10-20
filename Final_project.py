pip install flask flask-mysqldb
sql
CREATE DATABASE education_db;
USE education_db;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    role ENUM('student', 'teacher') NOT NULL
);

CREATE TABLE courses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    teacher_id INT,
    FOREIGN KEY (teacher_id) REFERENCES users(id)
);

CREATE TABLE lessons (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT,
    title VARCHAR(100),
    content TEXT,
    FOREIGN KEY (course_id) REFERENCES courses(id)
);

CREATE TABLE progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    lesson_id INT,
    completed BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (lesson_id) REFERENCES lessons(id)
);

python
from flask import Flask, render_template, request, redirect, session, url_for
from flask_mysqldb import MySQL
import MySQLdb.cursors
import re

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# MySQL configurations
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'your_password'
app.config['MYSQL_DB'] = 'education_db'

mysql = MySQL(app)

@app.route('/')
def home():
    return render_template('home.html')

# Register user
@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form and 'role' in request.form:
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
        account = cursor.fetchone()
        if account:
            msg = 'Account already exists!'
        elif not re.match(r'^[A-Za-z0-9]+$', username):
            msg = 'Username must contain only characters and numbers!'
        elif not username or not password or role not in ['student', 'teacher']:
            msg = 'Please fill out the form correctly!'
        else:
            cursor.execute('INSERT INTO users (username, password, role) VALUES (%s, %s, %s)', 
                           (username, password, role))
            mysql.connection.commit()
            msg = 'You have successfully registered!'
        cursor.close()
    return render_template('register.html', msg=msg)

# Login user
@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form:
        username = request.form['username']
        password = request.form['password']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s AND password = %s', (username, password))
        account = cursor.fetchone()
        if account:
            session['loggedin'] = True
            session['id'] = account['id']
            session['username'] = account['username']
            session['role'] = account['role']
            return redirect(url_for('dashboard'))
        else:
            msg = 'Incorrect username/password!'
    return render_template('login.html', msg=msg)

# Dashboard
@app.route('/dashboard')
def dashboard():
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        if session['role'] == 'teacher':
            cursor.execute('SELECT * FROM courses WHERE teacher_id = %s', (session['id'],))
            courses = cursor.fetchall()
            return render_template('teacher_dashboard.html', username=session['username'], courses=courses)
        else:
            cursor.execute('SELECT * FROM courses')
            courses = cursor.fetchall()
            return render_template('student_dashboard.html', username=session['username'], courses=courses)
    return redirect(url_for('login'))

# Create Course (teacher only)
@app.route('/create_course', methods=['GET', 'POST'])
def create_course():
    if 'loggedin' in session and session['role'] == 'teacher':
        msg = ''
        if request.method == 'POST' and 'title' in request.form and 'description' in request.form:
            title = request.form['title']
            description = request.form['description']
            cursor = mysql.connection.cursor()
            cursor.execute('INSERT INTO courses (title, description, teacher_id) VALUES (%s,%s,%s)', 
                           (title, description, session['id']))
            mysql.connection.commit()
            msg = 'Course created successfully!'
        return render_template('create_course.html', msg=msg)
    return redirect(url_for('login'))

# View Course and lessons
@app.route('/course/<int:course_id>')
def course(course_id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM courses WHERE id = %s', (course_id,))
    course = cursor.fetchone()
    cursor.execute('SELECT * FROM lessons WHERE course_id = %s', (course_id,))
    lessons = cursor.fetchall()
    return render_template('course.html', course=course, lessons=lessons)

# View lesson
@app.route('/lesson/<int:lesson_id>')
def lesson(lesson_id):
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM lessons WHERE id = %s', (lesson_id,))
    lesson = cursor.fetchone()
    # Mark lesson as completed for student
    if 'loggedin' in session and session['role'] == 'student':
        cursor.execute('SELECT * FROM progress WHERE user_id = %s AND lesson_id = %s', (session['id'], lesson_id))
        progress = cursor.fetchone()
        if not progress:
            cursor.execute('INSERT INTO progress (user_id, lesson_id, completed) VALUES (%s,%s,%s)', 
                           (session['id'], lesson_id, True))
            mysql.connection.commit()
    return render_template('lesson.html', lesson=lesson)

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
  
