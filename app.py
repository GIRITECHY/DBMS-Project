from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from config import Config
from utils.db import get_db_connection
import os

app = Flask(__name__)
app.config.from_object(Config)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

@app.context_processor
def inject_now():
    from datetime import datetime
    return {'now': datetime.utcnow()}

# ---- PUBLIC ROUTES ----

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/all_events')
def all_events():
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = "SELECT * FROM events WHERE status != 'Cancelled'"
    params = []
    
    if search:
        query += " AND event_name LIKE %s"
        params.append(f"%{search}%")
        
    if category:
        query += " AND category = %s"
        params.append(category)
        
    query += " ORDER BY event_date ASC"
    
    cursor.execute(query, tuple(params))
    events = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('all_events.html', events=events, search=search, category=category)

@app.route('/event/<int:event_id>')
def event_details(event_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT e.*, u.name as organizer_name, o.phone as organizer_phone
        FROM events e
        LEFT JOIN organizers o ON e.created_by = o.id
        LEFT JOIN users u ON o.user_id = u.id
        WHERE e.id = %s
    """, (event_id,))
    event = cursor.fetchone()
    
    if not event:
        flash('Event not found.', 'danger')
        cursor.close()
        conn.close()
        return redirect(url_for('all_events'))
        
    cursor.execute("SELECT COUNT(*) as count FROM registrations WHERE event_id = %s", (event_id,))
    registered_count = cursor.fetchone()['count']
    
    registrations = []
    if session.get('role') in ['admin', 'organizer']:
        # Fetch detailed registration info for these roles
        cursor.execute("SELECT * FROM registrations WHERE event_id = %s ORDER BY reg_date DESC", (event_id,))
        registrations = cursor.fetchall()

    cursor.close()
    conn.close()
    
    return render_template('event_details.html', 
                          event=event, 
                          registered_count=registered_count,
                          registrations=registrations)

@app.route('/event/<int:event_id>/register', methods=['GET', 'POST'])
def register_event(event_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM events WHERE id = %s", (event_id,))
    event = cursor.fetchone()
    if not event or event['status'] != 'Upcoming':
        flash('Event is not available for registration.', 'danger')
        cursor.close()
        conn.close()
        return redirect(url_for('all_events'))
        
    if request.method == 'POST':
        student_name = request.form.get('student_name')
        email = request.form.get('email')
        department = request.form.get('department')
        college = request.form.get('college')
        college_code = request.form.get('college_code')
        
        id_proof = request.files.get('id_proof')
        transaction_proof = request.files.get('transaction_proof')
        
        if not id_proof or id_proof.filename == '':
            flash('ID Proof is required.', 'danger')
            return redirect(request.url)
            
        import decimal
        fee = event.get('fee', 0.0)
        if fee is None: fee = 0.0
        
        if float(fee) > 0 and (not transaction_proof or transaction_proof.filename == ''):
            flash('Transaction Proof is required for paid events.', 'danger')
            return redirect(request.url)
            
        id_proof_filename = secure_filename(f"{event_id}_{email}_{id_proof.filename}")
        id_proof_path = os.path.join(app.config['UPLOAD_FOLDER'], 'id_proofs', id_proof_filename)
        id_proof.save(id_proof_path)
        
        tx_proof_filename = None
        if transaction_proof and transaction_proof.filename != '':
            tx_proof_filename = secure_filename(f"{event_id}_{email}_{transaction_proof.filename}")
            tx_proof_path = os.path.join(app.config['UPLOAD_FOLDER'], 'transaction_proofs', tx_proof_filename)
            transaction_proof.save(tx_proof_path)
            
        try:
            import mysql.connector
            cursor.execute("""
                INSERT INTO registrations 
                (event_id, student_name, email, department, college, college_code, id_proof_path, transaction_proof_path, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Registered')
            """, (event_id, student_name, email, department, college, college_code, f"uploads/id_proofs/{id_proof_filename}", 
                  f"uploads/transaction_proofs/{tx_proof_filename}" if tx_proof_filename else None))
            conn.commit()
            flash('Successfully registered for the event!', 'success')
            return redirect(url_for('event_details', event_id=event_id))
        except mysql.connector.IntegrityError:
            conn.rollback()
            flash('You have already registered for this event with this email.', 'warning')
        except Exception as e:
            conn.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
            
    cursor.close()
    conn.close()
    
    return render_template('register_event.html', event=event)

@app.route('/feature/<feature_key>')
def feature_placeholder(feature_key):
    feature_messages = {
        'event_details': 'Event details are not implemented yet.',
        'event_interest': 'Event registration is not implemented yet.',
        'admin_event_create': 'Event creation is not implemented yet.',
        'admin_event_edit': 'Event editing is not implemented yet.',
        'admin_event_delete': 'Event deletion is not implemented yet.',
        'admin_student_view': 'Student detail view is not implemented yet.',
        'admin_student_remove': 'Student removal is not implemented yet.',
        'organizer_manage': 'Participant management is not implemented yet.',
        'certificate_download': 'Certificate download is not implemented yet.',
        'organizer_management': 'Organizer management is not implemented yet.',
    }
    flash(feature_messages.get(feature_key, 'This feature is not implemented yet.'), 'info')
    return redirect(request.referrer or url_for('index'))

# ---- AUTH ROUTES ----

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection failed. Check your config!', 'danger')
            return redirect(url_for('login'))
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s AND role = %s", (email, role))
        user = cursor.fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']
            
            flash('Logged in successfully!', 'success')
            
            if role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif role == 'organizer':
                return redirect(url_for('organizer_dashboard'))
        else:
            flash('Invalid credentials or role.', 'danger')
            
        cursor.close()
        conn.close()
            
    return render_template('login.html')


@app.route('/register_organizer', methods=['GET', 'POST'])
def register_organizer():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        department = request.form.get('department')
        designation = request.form.get('designation')
        password = request.form.get('password')
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if email exists
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash('Email already registered!', 'warning')
            return redirect(url_for('register_organizer'))
            
        hashed_password = generate_password_hash(password)
        try:
            cursor.execute("""
                INSERT INTO users (name, email, password, role) 
                VALUES (%s, %s, %s, 'organizer')
            """, (name, email, hashed_password))
            
            user_id = cursor.lastrowid
            
            cursor.execute("""
                INSERT INTO organizers (user_id, department, designation, phone)
                VALUES (%s, %s, %s, %s)
            """, (user_id, department, designation, phone))
            
            conn.commit()
            flash('Organizer registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            conn.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        finally:
            cursor.close()
            conn.close()
            
    return render_template('register_organizer.html')


@app.route('/register_admin', methods=['GET', 'POST'])
def register_admin():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if email exists
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash('Email already registered!', 'warning')
            return redirect(url_for('register_admin'))
            
        hashed_password = generate_password_hash(password)
        try:
            cursor.execute("""
                INSERT INTO users (name, email, password, role) 
                VALUES (%s, %s, %s, 'admin')
            """, (name, email, hashed_password))
            
            conn.commit()
            flash('Admin registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            conn.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
        finally:
            cursor.close()
            conn.close()
            
    return render_template('register_admin.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ---- ADMIN ROUTES ----

@app.route('/admin/events/new', methods=['GET', 'POST'])
def admin_events_new():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        event_name = request.form.get('event_name')
        category = request.form.get('category')
        description = request.form.get('description')
        event_date = request.form.get('event_date')
        venue = request.form.get('venue')
        max_participants = request.form.get('max_participants')
        if not max_participants:
            max_participants = None
        status = request.form.get('status')
        created_by = request.form.get('created_by') or None
        fee = request.form.get('fee', 0.0)
        if not fee: fee = 0.0
        
        try:
            cursor.execute("""
                INSERT INTO events (event_name, category, description, event_date, venue, fee, max_participants, status, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (event_name, category, description, event_date, venue, fee, max_participants, status, created_by))
            conn.commit()
            flash('Event created successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            conn.rollback()
            flash(f'Error creating event: {str(e)}', 'danger')
            
    cursor.execute("""
        SELECT o.id, u.name, o.department
        FROM organizers o 
        JOIN users u ON o.user_id = u.id
    """)
    organizers = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/new_event.html', organizers=organizers)

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Statistics
    cursor.execute("SELECT COUNT(*) as c FROM events")
    total_events = cursor.fetchone()['c']
    cursor.execute("SELECT COUNT(*) as c FROM students")
    total_students = cursor.fetchone()['c']
    cursor.execute("SELECT COUNT(*) as c FROM registrations")
    total_registrations = cursor.fetchone()['c']
    cursor.execute("SELECT COUNT(*) as c FROM organizers")
    total_organizers = cursor.fetchone()['c']
    
    cursor.execute("SELECT * FROM events ORDER BY created_at DESC LIMIT 5")
    recent_events = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/dashboard.html',
        total_events=total_events,
        total_students=total_students,
        total_registrations=total_registrations,
        total_organizers=total_organizers,
        recent_events=recent_events)

@app.route('/organizer/dashboard')
def organizer_dashboard():
    if session.get('role') != 'organizer':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Needs organizer ID, but we only have user_id in session. Let's look up organizer ID.
    cursor.execute("SELECT id FROM organizers WHERE user_id = %s", (session['user_id'],))
    org = cursor.fetchone()
    
    events = []
    if org:
        cursor.execute("SELECT * FROM events WHERE created_by = %s", (org['id'],))
        events = cursor.fetchall()
        
    cursor.close()
    conn.close()
    
    return render_template('organizer/dashboard.html', events=events)

if __name__ == '__main__':
    app.run(debug=True)
