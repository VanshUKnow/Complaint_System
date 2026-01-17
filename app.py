from flask import Flask, render_template, request, redirect, session, url_for
import mysql.connector

app = Flask(__name__)
app.secret_key = 'use_your_secret_key'  

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",          
        password="root1234",  
        database="complaint_system" 
    )

@app.route('/')
def home():
    if 'user_id' in session:
        if session['role'] == 'admin':
            return redirect(url_for('view_complaints'))
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM complaints WHERE user_id = %s ORDER BY created_at DESC", (session['user_id'],))
        my_complaints = cursor.fetchall()
        conn.close()
        return render_template('index.html', user=session, complaints=my_complaints)
        
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)", 
                           (name, email, password, role))
            conn.commit()
            return redirect(url_for('home')) 
        except mysql.connector.Error as err:
            return f"Error: {err}"
        finally:
            conn.close()
    return render_template('registration.html')

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, password))
    user = cursor.fetchone()
    conn.close()

    if user:
        session['user_id'] = user['id']
        session['name'] = user['name']
        session['role'] = user['role']
        if user['role'] == 'admin':
            return redirect(url_for('view_complaints'))
        return redirect(url_for('home'))
    return "Invalid credentials!"

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/submit_complaint', methods=['POST'])
def submit_complaint():
    if 'user_id' not in session:
        return redirect(url_for('home'))
    
    title = request.form['title']
    category = request.form['category']
    description = request.form['description']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO complaints (user_id, title, category, description) 
        VALUES (%s, %s, %s, %s)
    """, (session['user_id'], title, category, description))
    conn.commit()
    conn.close()
    return redirect(url_for('home'))

@app.route('/view')
def view_complaints():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('home'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.*, u.name as user_name, u.email 
        FROM complaints c 
        JOIN users u ON c.user_id = u.id
        ORDER BY c.created_at DESC
    """)
    complaints = cursor.fetchall()
    conn.close()
    return render_template('view.html', complaints=complaints)

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_complaint(id):
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('home'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        status = request.form['status']
        admin_response = request.form['admin_response']
        cursor.execute("UPDATE complaints SET status = %s, admin_response = %s WHERE id = %s", (status, admin_response, id))
        conn.commit()
        conn.close()
        return redirect(url_for('view_complaints'))
    
    cursor.execute("SELECT * FROM complaints WHERE id = %s", (id,))
    complaint = cursor.fetchone()
    conn.close()
    return render_template('edit.html', complaint=complaint)

if __name__ == '__main__':
    app.run(debug=True)