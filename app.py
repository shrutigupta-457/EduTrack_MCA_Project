import json
import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'nexus_app_super_secret_key'  # Required for sessions
DATA_FILE = 'data.json'
USERS_FILE = 'users.json'

# --- Data Helpers ---
def load_data():
    if not os.path.exists(DATA_FILE): return []
    with open(DATA_FILE, 'r') as f: return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w') as f: json.dump(data, f, indent=4)

def load_users():
    if not os.path.exists(USERS_FILE): return []
    with open(USERS_FILE, 'r') as f: return json.load(f)

def save_users(users):
    with open(USERS_FILE, 'w') as f: json.dump(users, f, indent=4)

# --- Authentication Decorator ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Public Routes ---
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

# --- Authentication Routes ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        users = load_users()
        login_identifier = request.form.get('login_username', '').strip().lower()
        password = request.form.get('login_password', '')
        
        # Allow login by either username or email
        user = next((u for u in users if u['username'].lower() == login_identifier or u.get('email', '').lower() == login_identifier), None)
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        users = load_users()
        username = request.form.get('reg_username', '').strip()
        email = request.form.get('reg_email', '').strip()
        password = request.form.get('reg_password', '')
        
        if any(u['username'].lower() == username.lower() for u in users):
            flash('Username already exists', 'error')
        else:
            new_id = 1 if not users else max(u['id'] for u in users) + 1
            new_user = {
                'id': new_id,
                'username': username,
                'email': email,
                'password': generate_password_hash(password)
            }
            users.append(new_user)
            save_users(users)
            session['user_id'] = new_user['id']
            session['username'] = new_user['username']
            return redirect(url_for('dashboard'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# --- Protected Routes ---
@app.route('/dashboard')
@login_required
def dashboard():
    items = load_data()
    total_students = len(items)
    
    avg_marks = 0
    avg_attendance = 0
    top_performers = 0
    
    if total_students > 0:
        avg_marks = sum(int(s.get('marks', 0)) for s in items) // total_students
        avg_attendance = sum(int(s.get('attendance', 0)) for s in items) // total_students
        top_performers = sum(1 for s in items if int(s.get('marks', 0)) >= 90)
    
    return render_template('index.html', 
                           items=items, 
                           total=total_students, 
                           avg_marks=avg_marks, 
                           avg_attendance=avg_attendance,
                           top_performers=top_performers)

@app.route('/list')
@login_required
def list_view():
    items = load_data()
    return render_template('list.html', items=items)

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_item():
    if request.method == 'POST':
        name = request.form.get('name')
        course = request.form.get('course')
        marks = request.form.get('marks', 0)
        attendance = request.form.get('attendance', 0)

        if name and course:
            data = load_data()
            new_id = 1 if not data else max(item.get('id', 0) for item in data) + 1
            new_item = {
                'id': new_id,
                'name': name,
                'course': course,
                'marks': int(marks),
                'attendance': int(attendance)
            }
            data.append(new_item)
            save_data(data)
            return redirect(url_for('dashboard'))
    return render_template('add.html')

@app.route('/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    data = load_data()
    item = next((item for item in data if item.get('id') == item_id), None)
    
    if not item:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name')
        course = request.form.get('course')
        marks = request.form.get('marks', 0)
        attendance = request.form.get('attendance', 0)

        if name and course:
            item['name'] = name
            item['course'] = course
            item['marks'] = int(marks)
            item['attendance'] = int(attendance)
            save_data(data)
            return redirect(url_for('dashboard'))
            
    return render_template('edit.html', item=item)

@app.route('/delete/<int:item_id>', methods=['POST'])
@login_required
def delete_item(item_id):
    data = load_data()
    data = [item for item in data if item.get('id') != item_id]
    save_data(data)
    return redirect(url_for('dashboard'))

@app.route('/search', methods=['GET'])
@login_required
def search():
    query = request.args.get('q', '').lower()
    items = load_data()
    results = []
    
    if query:
        for item in items:
            if query in item.get('name', '').lower() or query in item.get('course', '').lower():
                results.append(item)
        
    return render_template('search.html', results=results, query=query)

@app.route('/profile')
@login_required
def profile():
    users = load_users()
    user = next((u for u in users if u['id'] == session.get('user_id')), None)
    
    if not user:
        return redirect(url_for('logout'))
        
    return render_template('profile.html', user=user)



@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_password':
            current_pass = request.form.get('current_password')
            new_pass = request.form.get('new_password')
            users = load_users()
            user = next((u for u in users if u['id'] == session.get('user_id')), None)
            
            if user and check_password_hash(user['password'], current_pass):
                user['password'] = generate_password_hash(new_pass)
                save_users(users)
                flash('Password updated successfully!', 'success')
            else:
                flash('Incorrect current password.', 'error')
                
        return redirect(url_for('settings'))
        
    return render_template('settings.html')

if __name__ == '__main__':
    app.run(debug=True)
