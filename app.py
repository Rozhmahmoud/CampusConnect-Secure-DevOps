import os, re, sqlite3, logging
from functools import wraps
from collections import defaultdict
from time import time
from pathlib import Path
from dotenv import load_dotenv
from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app=Flask(__name__)
app.config.update(SECRET_KEY=os.getenv('SECRET_KEY'), DATABASE=os.getenv('DATABASE_PATH','database.db'), DEBUG=False,
 SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.getenv('SESSION_COOKIE_SECURE','false').lower()=='true')
if not app.config['SECRET_KEY']:
    raise RuntimeError('Set SECRET_KEY in your local .env file. See README.md.')
CSRFProtect(app)
logging.basicConfig(
    filename=os.environ.get("SECURITY_LOG_PATH", "security.log"),
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s'
)  
log=logging.getLogger('campusconnect')
_ATTEMPTS=defaultdict(list)
RATE_LIMIT_ENABLED=os.getenv('RATE_LIMIT_ENABLED','true').lower()=='true'

@app.after_request
def security_headers(response):
    response.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'strict-origin-when-cross-origin',
      'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'",'Cache-Control':'no-store'})
    return response

def get_db():
    db=sqlite3.connect(app.config['DATABASE']); db.row_factory=sqlite3.Row; db.execute('PRAGMA foreign_keys=ON'); return db

def _fernet():
    key=os.getenv('FERNET_KEY')
    if not key: raise RuntimeError('Set FERNET_KEY in .env. See README.md.')
    return Fernet(key.encode())
def encrypt_phone(value): return _fernet().encrypt(value.encode()).decode() if value else None
def decrypt_phone(value):
    if not value: return ''
    try: return _fernet().decrypt(value.encode()).decode()
    except (InvalidToken, ValueError): return '[unavailable]'

def init_db():
    db=get_db()
    db.executescript("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'student', phone_encrypted TEXT);
    CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, event_date TEXT NOT NULL, location TEXT NOT NULL, capacity INTEGER NOT NULL CHECK(capacity>0));
    CREATE TABLE IF NOT EXISTS registrations(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), event_id INTEGER NOT NULL REFERENCES events(id), UNIQUE(user_id,event_id));""")
    cols=[x['name'] for x in db.execute('PRAGMA table_info(users)')]
    if 'phone_encrypted' not in cols: db.execute('ALTER TABLE users ADD COLUMN phone_encrypted TEXT')
    if db.execute('SELECT COUNT(*) FROM events').fetchone()[0]==0:
        db.executemany('INSERT INTO events(title,description,event_date,location,capacity) VALUES(?,?,?,?,?)',[
        ('Technology Workshop','Learn about modern technology and programming.','2026-12-25','UKH Computer Lab',50),
        ('Student Science Fair','Explore student projects and scientific ideas.','2026-12-28','UKH University Hall',100),
        ('Sports Day','Enjoy sports activities with other students.','2026-12-30','UKH University Stadium',100),
        ('Graduation Ceremony','Celebrate the achievements of UKH graduates.','2027-01-10','UKH Main Campus',200)])
    db.commit(); db.close()

def login_required(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        if 'user_id' not in session: flash('Please log in first.'); return redirect(url_for('login'))
        return fn(*a,**kw)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*a,**kw):
        if session.get('role')!='admin': log.warning('Denied admin route for user_id=%s',session.get('user_id')); abort(403)
        return fn(*a,**kw)
    return wrapped

@app.errorhandler(403)
def err403(e): return render_template('error.html',code=403,message='You do not have permission to access this page.'),403
@app.errorhandler(404)
def err404(e): return render_template('error.html',code=404,message='The requested page was not found.'),404
@app.errorhandler(500)
def err500(e): log.exception('Unhandled application error'); return render_template('error.html',code=500,message='Something went wrong. Please try again later.'),500

@app.route('/')
def home(): return redirect(url_for('events' if 'user_id' in session else 'login'))
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password',''); phone=request.form.get('phone','').strip()
        if not re.fullmatch(r'[A-Za-z ]{2,50}',name): flash('Use 2–50 letters and spaces for your name.'); return redirect(url_for('register'))
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email): flash('Enter a valid email address.'); return redirect(url_for('register'))
        if not 8<=len(password)<=128: flash('Password must be 8–128 characters.'); return redirect(url_for('register'))
        if phone and not re.fullmatch(r'[0-9+ -]{7,20}',phone): flash('Enter a valid phone number.'); return redirect(url_for('register'))
        db=get_db()
        try:
            db.execute('INSERT INTO users(name,email,password_hash,phone_encrypted) VALUES(?,?,?,?)',(name,email,generate_password_hash(password),encrypt_phone(phone)))
            db.commit(); flash('Account created. Please log in.')
        except sqlite3.IntegrityError: flash('This email is already registered.')
        finally: db.close()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        ip=request.remote_addr or 'unknown'; now=time(); _ATTEMPTS[ip]=[t for t in _ATTEMPTS[ip] if now-t<60]
        if RATE_LIMIT_ENABLED and len(_ATTEMPTS[ip])>=5:
            log.warning('Login rate limit triggered for IP=%s',ip); flash('Too many login attempts. Wait one minute.'); return redirect(url_for('login')),429
        _ATTEMPTS[ip].append(now)
        email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        db=get_db(); user=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone(); db.close()
        if user and check_password_hash(user['password_hash'],password):
            session.clear(); session['user_id']=user['id']; session['user_name']=user['name']; session['role']=user['role']; _ATTEMPTS.pop(ip,None); return redirect(url_for('events'))
        flash('Invalid email or password.'); return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/events')
@login_required
def events():
    db=get_db(); rows=db.execute("SELECT e.*,(SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) booked FROM events e ORDER BY event_date").fetchall(); db.close()
    return render_template('events.html',events=rows)
@app.route('/book/<int:event_id>',methods=['POST'])
@login_required
def book_event(event_id):
    db=get_db()
    try:
        event=db.execute('SELECT * FROM events WHERE id=?',(event_id,)).fetchone()
        if not event: flash('Event not found.')
        elif db.execute('SELECT COUNT(*) FROM registrations WHERE event_id=?',(event_id,)).fetchone()[0]>=event['capacity']: flash('This event is full.')
        else:
            db.execute('INSERT INTO registrations(user_id,event_id) VALUES(?,?)',(session['user_id'],event_id)); db.commit(); flash('You have successfully booked this event!')
    except sqlite3.IntegrityError: flash('You have already booked this event.')
    finally: db.close()
    return redirect(url_for('events'))
@app.route('/bookings')
@login_required
def bookings():
    db=get_db(); rows=db.execute('SELECT e.* FROM events e JOIN registrations r ON r.event_id=e.id WHERE r.user_id=? ORDER BY e.event_date',(session['user_id'],)).fetchall(); db.close()
    return render_template('bookings.html',bookings=rows)
@app.route('/admin')
@admin_required
def admin():
    db=get_db(); events=db.execute('SELECT e.*,(SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) booked FROM events e').fetchall(); users=db.execute('SELECT id,name,email,role FROM users ORDER BY id').fetchall(); db.close()
    return render_template('admin.html',events=events,users=users)
@app.route('/logout',methods=['POST'])
@login_required
def logout(): session.clear(); flash('You have logged out.'); return redirect(url_for('login'))

if __name__=='__main__':
    init_db(); app.run(debug=False)
