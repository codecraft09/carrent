from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import mysql.connector
import bcrypt
import jwt
import datetime as dt
from functools import wraps
import os, uuid

app = Flask(__name__, template_folder='../templates', static_folder='../static')

CORS(app,
     resources={r"/api/*": {"origins": "*"}},
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

app.config['SECRET_KEY'] = 'driveease_secret_2024'

DB = {
    'host':     'localhost',
    'user':     'root',
    'password': 'root22',        # ← your password is already set
    'database': 'car_rental_db'
}

def db(): return mysql.connector.connect(**DB)

def rows(cursor):
    data = cursor.fetchall(); result = []
    for row in data:
        clean = {}
        for k, v in row.items():
            if isinstance(v, (dt.date, dt.datetime)): clean[k] = v.isoformat()
            elif hasattr(v, '__float__'): clean[k] = float(v)
            else: clean[k] = v
        result.append(clean)
    return result

@app.before_request
def preflight():
    if request.method == 'OPTIONS':
        r = jsonify({'ok': True})
        r.headers['Access-Control-Allow-Origin']  = '*'
        r.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        r.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
        return r, 200

def auth(f):
    @wraps(f)
    def wrap(*a, **kw):
        token = request.headers.get('Authorization','').replace('Bearer ','').strip()
        if not token: return jsonify({'error': 'Login required'}), 401
        try: request.user = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        except jwt.ExpiredSignatureError: return jsonify({'error': 'Session expired'}), 401
        except Exception as e: return jsonify({'error': f'Invalid token: {e}'}), 401
        return f(*a, **kw)
    return wrap

def admin(f):
    @wraps(f)
    def wrap(*a, **kw):
        token = request.headers.get('Authorization','').replace('Bearer ','').strip()
        if not token: return jsonify({'error': 'Login required'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            if data.get('role') != 'admin': return jsonify({'error': f'Admin only. Your role: {data.get("role")}'}), 403
            request.user = data
        except jwt.ExpiredSignatureError: return jsonify({'error': 'Session expired'}), 401
        except Exception as e: return jsonify({'error': f'Invalid token: {e}'}), 401
        return f(*a, **kw)
    return wrap

@app.route('/api/health')
def health():
    try: c = db(); c.close(); return jsonify({'status': 'ok', 'db': 'connected'})
    except Exception as e: return jsonify({'status': 'error', 'db': str(e)}), 500

@app.route('/api/register', methods=['POST'])
def register():
    d = request.json or {}
    name = d.get('name','').strip(); email = d.get('email','').strip().lower()
    password = d.get('password',''); role = d.get('role','user')
    if role not in ('user','admin'): role = 'user'
    if not all([name,email,password]): return jsonify({'error': 'Name, email and password are required'}), 400
    if len(password) < 6: return jsonify({'error': 'Password must be at least 6 characters'}), 400
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        con = db(); cur = con.cursor()
        cur.execute('INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,%s)', (name,email,hashed,role))
        con.commit(); con.close()
        return jsonify({'message': 'Account created successfully'}), 201
    except mysql.connector.IntegrityError: return jsonify({'error': 'Email already registered'}), 409
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    d = request.json or {}
    email = d.get('email','').strip().lower(); password = d.get('password','')
    if not email or not password: return jsonify({'error': 'Email and password required'}), 400
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('SELECT * FROM users WHERE email=%s', (email,))
        user = cur.fetchone(); con.close()
    except Exception as e: return jsonify({'error': str(e)}), 500
    if not user or not bcrypt.checkpw(password.encode(), user['password'].encode()):
        return jsonify({'error': 'Invalid email or password'}), 401
    token = jwt.encode({
        'id': user['id'], 'name': user['name'], 'email': user['email'], 'role': user['role'],
        'exp': dt.datetime.utcnow() + dt.timedelta(hours=24)
    }, app.config['SECRET_KEY'], algorithm='HS256')
    return jsonify({'token': token, 'role': user['role'], 'name': user['name'], 'id': user['id']})

@app.route('/api/cars', methods=['GET'])
def get_cars():
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('SELECT * FROM cars ORDER BY id DESC')
        data = rows(cur); con.close(); return jsonify(data)
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/admin/cars', methods=['GET'])
@admin
def admin_get_cars():
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('''SELECT c.*,
            (SELECT COUNT(*) FROM rentals r WHERE r.car_id=c.id) as total_rentals,
            (SELECT COUNT(*) FROM rentals r WHERE r.car_id=c.id AND r.status='active') as active_rentals
            FROM cars c ORDER BY c.id DESC''')
        data = rows(cur); con.close(); return jsonify(data)
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/admin/cars', methods=['POST'])
@admin
def add_car():
    d = request.json or {}
    print(f'[ADD CAR] {d}')
    req = ['brand','model','year','price_per_day','pickup_location','fuel_type','seats']
    miss = [f for f in req if not str(d.get(f,'')).strip()]
    if miss: return jsonify({'error': f'Missing required fields: {", ".join(miss)}'}), 400
    try:
        con = db(); cur = con.cursor()
        cur.execute('''INSERT INTO cars (brand,model,year,price_per_day,pickup_location,lat,lng,fuel_type,seats,image_url,description)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
            (d['brand'].strip(), d['model'].strip(), int(d['year']), float(d['price_per_day']),
             d['pickup_location'].strip(), d.get('lat') or None, d.get('lng') or None,
             d['fuel_type'], int(d['seats']), d.get('image_url',''), d.get('description','').strip()))
        con.commit(); new_id = cur.lastrowid; con.close()
        return jsonify({'message': 'Car added successfully', 'id': new_id}), 201
    except Exception as e: print(f'[ADD CAR ERROR] {e}'); return jsonify({'error': str(e)}), 500

@app.route('/api/admin/cars/<int:car_id>', methods=['DELETE'])
@admin
def delete_car(car_id):
    try:
        con = db(); cur = con.cursor()
        cur.execute('DELETE FROM cars WHERE id=%s', (car_id,))
        con.commit(); con.close(); return jsonify({'message': 'Car deleted'})
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/admin/cars/<int:car_id>', methods=['PUT'])
@admin
def edit_car(car_id):
    d = request.json or {}
    # Simple availability toggle (existing behaviour)
    if list(d.keys()) == ['available']:
        try:
            con = db(); cur = con.cursor()
            cur.execute('UPDATE cars SET available=%s WHERE id=%s', (d['available'], car_id))
            con.commit(); con.close(); return jsonify({'message': 'Updated'})
        except Exception as e: return jsonify({'error': str(e)}), 500
    # Full car edit
    req = ['brand','model','year','price_per_day','pickup_location','fuel_type','seats']
    miss = [f for f in req if not str(d.get(f,'')).strip()]
    if miss: return jsonify({'error': f'Missing fields: {", ".join(miss)}'}), 400
    try:
        con = db(); cur = con.cursor()
        cur.execute('''UPDATE cars SET
            brand=%s, model=%s, year=%s, price_per_day=%s,
            pickup_location=%s, lat=%s, lng=%s,
            fuel_type=%s, seats=%s, image_url=%s, description=%s
            WHERE id=%s''',
            (d['brand'].strip(), d['model'].strip(), int(d['year']),
             float(d['price_per_day']), d['pickup_location'].strip(),
             d.get('lat') or None, d.get('lng') or None,
             d['fuel_type'], int(d['seats']),
             d.get('image_url',''), d.get('description','').strip(),
             car_id))
        con.commit(); con.close()
        print(f'[EDIT CAR] id={car_id} updated')
        return jsonify({'message': 'Car updated successfully'})
    except Exception as e:
        print(f'[EDIT CAR ERROR] {e}')
        return jsonify({'error': str(e)}), 500

# ══════════════════════════════════════════════════════════════════════════════
#  PAYMENT ROUTES  (NEW)
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/payment/initiate', methods=['POST'])
@auth
def initiate_payment():
    """Step 1 — validate booking details and return a payment_id + amount."""
    d = request.json or {}
    car_id     = d.get('car_id')
    start_date = str(d.get('start_date','')).strip()
    end_date   = str(d.get('end_date','')).strip()
    if not all([car_id, start_date, end_date]):
        return jsonify({'error': 'car_id, start_date, end_date required'}), 400
    try:
        s = dt.datetime.strptime(start_date, '%Y-%m-%d').date()
        e = dt.datetime.strptime(end_date,   '%Y-%m-%d').date()
        ndays = (e - s).days
        if ndays <= 0: return jsonify({'error': 'Return date must be after pickup date'}), 400
    except ValueError: return jsonify({'error': 'Invalid date format'}), 400
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('SELECT * FROM cars WHERE id=%s AND available=TRUE', (car_id,))
        car = cur.fetchone(); con.close()
        if not car: return jsonify({'error': 'Car not available for booking'}), 400
        total      = round(ndays * float(car['price_per_day']), 2)
        payment_id = 'PAY_' + uuid.uuid4().hex[:14].upper()
        return jsonify({
            'payment_id': payment_id,
            'amount':     total,
            'days':       ndays,
            'currency':   'INR',
            'car_name':   f"{car['brand']} {car['model']}"
        })
    except Exception as e: return jsonify({'error': str(e)}), 500


@app.route('/api/payment/confirm', methods=['POST'])
@auth
def confirm_payment():
    """Step 2 — payment verified on frontend, now create the rental record."""
    d              = request.json or {}
    user_id        = request.user['id']
    car_id         = d.get('car_id')
    start_date     = str(d.get('start_date','')).strip()
    end_date       = str(d.get('end_date','')).strip()
    payment_id     = d.get('payment_id','')
    payment_status = d.get('payment_status','')
    payment_method = d.get('payment_method', 'card')
    if payment_status != 'success': return jsonify({'error': 'Payment was not successful'}), 400
    if not all([car_id, start_date, end_date, payment_id]): return jsonify({'error': 'Missing fields'}), 400
    try:
        s = dt.datetime.strptime(start_date, '%Y-%m-%d').date()
        e = dt.datetime.strptime(end_date,   '%Y-%m-%d').date()
        ndays = (e - s).days
        if ndays <= 0: return jsonify({'error': 'Invalid dates'}), 400
    except ValueError: return jsonify({'error': 'Invalid date format'}), 400
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('SELECT * FROM cars WHERE id=%s AND available=TRUE', (car_id,))
        car = cur.fetchone()
        if not car: con.close(); return jsonify({'error': 'Car no longer available'}), 400
        total = round(ndays * float(car['price_per_day']), 2)
        cur2  = con.cursor()
        cur2.execute('''INSERT INTO rentals
            (user_id,car_id,start_date,end_date,total_price,payment_id,payment_method,status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,'active')''',
            (user_id, int(car_id), start_date, end_date, total, payment_id, payment_method))
        cur2.execute('UPDATE cars SET available=FALSE WHERE id=%s', (int(car_id),))
        con.commit(); rid = cur2.lastrowid; con.close()
        return jsonify({'message': 'Booking confirmed!', 'rental_id': rid,
                        'total_price': total, 'days': ndays, 'payment_id': payment_id}), 201
    except Exception as e: print(f'[CONFIRM]{e}'); return jsonify({'error': str(e)}), 500


# ══════════════════════════════════════════════════════════════════════════════
#  EXISTING ROUTES (unchanged logic, kept for compatibility)
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/rent', methods=['POST'])
@auth
def rent_car():
    """Legacy direct-book route — kept for backward compat."""
    d = request.json or {}
    user_id    = request.user['id']
    car_id     = d.get('car_id')
    start_date = str(d.get('start_date','')).strip()
    end_date   = str(d.get('end_date','')).strip()
    if not all([car_id, start_date, end_date]):
        return jsonify({'error': 'car_id, start_date, end_date are required'}), 400
    try:
        s = dt.datetime.strptime(start_date,'%Y-%m-%d').date()
        e = dt.datetime.strptime(end_date,  '%Y-%m-%d').date()
        ndays = (e - s).days
        if ndays <= 0: return jsonify({'error': 'Return date must be after pickup date'}), 400
    except ValueError: return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('SELECT * FROM cars WHERE id=%s AND available=TRUE', (car_id,))
        car = cur.fetchone()
        if not car: con.close(); return jsonify({'error': 'Car not available for booking'}), 400
        total = ndays * float(car['price_per_day'])
        cur2  = con.cursor()
        cur2.execute('INSERT INTO rentals (user_id,car_id,start_date,end_date,total_price) VALUES (%s,%s,%s,%s,%s)',
            (user_id, int(car_id), start_date, end_date, total))
        cur2.execute('UPDATE cars SET available=FALSE WHERE id=%s', (int(car_id),))
        con.commit(); rid = cur2.lastrowid; con.close()
        return jsonify({'message': 'Car booked successfully!', 'rental_id': rid, 'total_price': total, 'days': ndays}), 201
    except Exception as e: print(f'[RENT ERROR] {e}'); return jsonify({'error': str(e)}), 500

@app.route('/api/my-rentals', methods=['GET'])
@auth
def my_rentals():
    uid = request.user['id']
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('''SELECT r.id, r.start_date, r.end_date, r.total_price, r.status, r.created_at,
                   c.id AS car_id, c.brand, c.model, c.year, c.fuel_type, c.seats,
                   c.pickup_location, c.lat, c.lng, c.image_url, c.price_per_day,
                   (SELECT COUNT(*) FROM feedback f WHERE f.rental_id=r.id AND f.user_id=%s) AS has_feedback
            FROM rentals r JOIN cars c ON r.car_id=c.id
            WHERE r.user_id=%s ORDER BY r.created_at DESC''', (uid, uid))
        data = rows(cur); con.close(); return jsonify(data)
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/admin/rentals', methods=['GET'])
@admin
def admin_rentals():
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('''SELECT r.id, r.start_date, r.end_date, r.total_price, r.status, r.created_at,
                   u.name AS user_name, u.email AS user_email,
                   c.brand, c.model, c.year, c.pickup_location, c.lat, c.lng, c.image_url, c.price_per_day
            FROM rentals r JOIN users u ON r.user_id=u.id JOIN cars c ON r.car_id=c.id
            ORDER BY r.created_at DESC''')
        data = rows(cur); con.close(); return jsonify(data)
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/feedback', methods=['POST'])
@auth
def add_feedback():
    d = request.json or {}; uid = request.user['id']
    rental_id = d.get('rental_id'); rating = d.get('rating'); comment = d.get('comment','').strip()
    if not rental_id or not rating: return jsonify({'error': 'rental_id and rating are required'}), 400
    if not (1 <= int(rating) <= 5): return jsonify({'error': 'Rating must be 1 to 5'}), 400
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('SELECT id FROM rentals WHERE id=%s AND user_id=%s', (rental_id, uid))
        if not cur.fetchone(): con.close(); return jsonify({'error': 'Rental not found or not yours'}), 404
        cur.execute('SELECT id FROM feedback WHERE rental_id=%s AND user_id=%s', (rental_id, uid))
        if cur.fetchone(): con.close(); return jsonify({'error': 'You already reviewed this rental'}), 409
        cur2 = con.cursor()
        cur2.execute('INSERT INTO feedback (user_id,rental_id,rating,comment) VALUES (%s,%s,%s,%s)',
            (uid, int(rental_id), int(rating), comment))
        con.commit(); con.close(); return jsonify({'message': 'Review submitted!'}), 201
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/feedback', methods=['GET'])
def get_feedback():
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('''SELECT f.id, f.rating, f.comment, f.created_at, u.name AS user_name, c.brand, c.model
            FROM feedback f JOIN users u ON f.user_id=u.id JOIN rentals r ON f.rental_id=r.id
            JOIN cars c ON r.car_id=c.id ORDER BY f.created_at DESC LIMIT 50''')
        data = rows(cur); con.close(); return jsonify(data)
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/admin/feedback', methods=['GET'])
@admin
def admin_feedback():
    try:
        con = db(); cur = con.cursor(dictionary=True)
        cur.execute('''SELECT f.id, f.rating, f.comment, f.created_at,
                   u.name AS user_name, u.email AS user_email,
                   c.brand, c.model, r.start_date, r.end_date, r.total_price
            FROM feedback f JOIN users u ON f.user_id=u.id JOIN rentals r ON f.rental_id=r.id
            JOIN cars c ON r.car_id=c.id ORDER BY f.created_at DESC''')
        data = rows(cur); con.close(); return jsonify(data)
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/')
def index(): return send_from_directory('../templates', 'index.html')

@app.route('/favicon.ico')
def favicon(): return '', 204

def run_migrations():
    try:
        con = mysql.connector.connect(**DB); cur = con.cursor()
        for sql in [
            "ALTER TABLE cars MODIFY COLUMN image_url LONGTEXT DEFAULT NULL",
            "ALTER TABLE cars ADD COLUMN lat DECIMAL(10,7) DEFAULT NULL",
            "ALTER TABLE cars ADD COLUMN lng DECIMAL(10,7) DEFAULT NULL",
            "ALTER TABLE rentals ADD COLUMN payment_id VARCHAR(100) DEFAULT NULL",
            "ALTER TABLE rentals ADD COLUMN payment_method VARCHAR(50) DEFAULT 'card'",
        ]:
            try: cur.execute(sql); con.commit()
            except: pass   # column already exists — that is fine
        con.close(); print('  [DB] Migrations OK ✓')
    except Exception as e: print(f'  [DB] Migration error: {e}')

if __name__ == '__main__':
    print('='*55)
    print('  DriveEase  -  http://localhost:5000')
    print('  Health:   http://localhost:5000/api/health')
    print('='*55)
    run_migrations()
    app.run(debug=True, port=5000)