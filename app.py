from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime, timedelta
from functools import wraps
import bcrypt
import database as db

app = Flask(__name__)
app.secret_key = 'super_secret_warehouse_key_129847192837'
app.permanent_session_lifetime = timedelta(minutes=30)

# Initialize database tables on startup
db.init_db()

# Decorators for authentication and RBAC
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Sesi Anda telah berakhir atau Anda belum login. Silakan login kembali.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Akses ditolak. Halaman ini hanya dapat diakses oleh Administrator.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.before_request
def before_request():
    session.permanent = True
    # If logged in, check if user is active
    if 'user_id' in session:
        user = db.get_user_by_id(session['user_id'])
        if not user or not user['is_active']:
            session.clear()
            flash('Akun Anda dinonaktifkan atau tidak terdaftar.', 'danger')
            return redirect(url_for('login'))

@app.context_processor
def inject_globals():
    # Inject variables accessible in all templates
    unread_notif = 0
    if 'user_id' in session:
        # Periodic notification triggers
        db.check_and_trigger_low_stock_notifications()
        unread_notif = db.get_unread_notifikasi_count()
    return dict(unread_notif_count=unread_notif)

# ==========================================
# AUTHENTICATION ROUTES
# ==========================================

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Username dan password harus diisi.', 'danger')
            return render_template('login.html')
            
        user = db.get_user_by_username(username)
        
        if user and user['is_active'] == 1:
            # Check bcrypt password
            if bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                session['user_id'] = user['id_user']
                session['username'] = user['username']
                session['role'] = user['role']
                
                db.update_last_login(user['id_user'])
                
                # Check low stock notification trigger
                db.check_and_trigger_low_stock_notifications()
                
                flash(f'Selamat datang kembali, {user["username"]}!', 'success')
                return redirect(url_for('dashboard'))
            
        flash('Username atau password salah, atau akun Anda dinonaktifkan.', 'danger')
        
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah berhasil keluar dari sistem.', 'success')
    return redirect(url_for('login'))

# ==========================================
# DASHBOARD
# ==========================================

@app.route('/dashboard')
@login_required
def dashboard():
    stats = db.get_admin_dashboard_stats()
    barang_list = [dict(row) for row in db.list_barang()]
    # Trigger checks
    db.check_and_trigger_low_stock_notifications()
    return render_template('dashboard.html', stats=stats, barang_list=barang_list)

# ==========================================
# KATEGORI CRUD (Admin Only)
# ==========================================

@app.route('/kategori')
@admin_required
def kategori():
    kategori_list = [dict(row) for row in db.list_kategori()]
    return render_template('kategori.html', kategori_list=kategori_list)

@app.route('/kategori/add', methods=['POST'])
@admin_required
def kategori_add():
    nama = request.form.get('nama_kategori', '').strip()
    deskripsi = request.form.get('deskripsi', '').strip()
    
    if not nama:
        flash('Nama kategori wajib diisi.', 'danger')
        return redirect(url_for('kategori'))
        
    success = db.create_kategori(nama, deskripsi)
    if success:
        flash('Kategori berhasil ditambahkan!', 'success')
    else:
        flash('Nama kategori sudah terdaftar.', 'danger')
        
    return redirect(url_for('kategori'))

@app.route('/kategori/edit/<int:id_kategori>', methods=['POST'])
@admin_required
def kategori_edit(id_kategori):
    nama = request.form.get('nama_kategori', '').strip()
    deskripsi = request.form.get('deskripsi', '').strip()
    
    if not nama:
        flash('Nama kategori wajib diisi.', 'danger')
        return redirect(url_for('kategori'))
        
    success = db.update_kategori(id_kategori, nama, deskripsi)
    if success:
        flash('Kategori berhasil diperbarui!', 'success')
    else:
        flash('Nama kategori sudah terdaftar pada kategori lain.', 'danger')
        
    return redirect(url_for('kategori'))

@app.route('/kategori/delete/<int:id_kategori>', methods=['POST'])
@admin_required
def kategori_delete(id_kategori):
    success = db.delete_kategori(id_kategori)
    if success:
        flash('Kategori berhasil dihapus.', 'success')
    else:
        flash('Kategori gagal dihapus. Kategori ini masih digunakan oleh data barang.', 'danger')
    return redirect(url_for('kategori'))

# ==========================================
# BARANG CRUD (Admin Only)
# ==========================================

@app.route('/barang')
@login_required
def barang():
    kategori_list = [dict(row) for row in db.list_kategori()]
    barang_list = [dict(row) for row in db.list_barang()]
    return render_template('barang.html', barang_list=barang_list, kategori_list=kategori_list)

@app.route('/barang/add', methods=['POST'])
@admin_required
def barang_add():
    kode = request.form.get('kode_barang', '').strip().upper()
    nama = request.form.get('nama_barang', '').strip()
    id_kategori = request.form.get('id_kategori')
    stok = request.form.get('stok')
    stok_minimum = request.form.get('stok_minimum')
    satuan = request.form.get('satuan', '').strip()
    harga = request.form.get('harga')
    
    # Server-side validation
    if not (kode and nama and id_kategori and stok and stok_minimum and satuan and harga):
        flash('Seluruh kolom wajib diisi.', 'danger')
        return redirect(url_for('barang'))
        
    try:
        id_kategori = int(id_kategori)
        stok = int(stok)
        stok_minimum = int(stok_minimum)
        harga = float(harga)
        
        if stok < 0 or stok_minimum < 0 or harga < 0:
            raise ValueError()
    except ValueError:
        flash('Stok, stok minimum, dan harga harus berupa angka positif.', 'danger')
        return redirect(url_for('barang'))
        
    success = db.create_barang(kode, nama, id_kategori, stok, stok_minimum, satuan, harga)
    if success:
        flash('Barang berhasil ditambahkan!', 'success')
    else:
        flash('Kode barang sudah terdaftar.', 'danger')
        
    return redirect(url_for('barang'))

@app.route('/barang/edit/<int:id_barang>', methods=['POST'])
@admin_required
def barang_edit(id_barang):
    kode = request.form.get('kode_barang', '').strip().upper()
    nama = request.form.get('nama_barang', '').strip()
    id_kategori = request.form.get('id_kategori')
    stok = request.form.get('stok')
    stok_minimum = request.form.get('stok_minimum')
    satuan = request.form.get('satuan', '').strip()
    harga = request.form.get('harga')
    
    if not (kode and nama and id_kategori and stok and stok_minimum and satuan and harga):
        flash('Seluruh kolom wajib diisi.', 'danger')
        return redirect(url_for('barang'))
        
    try:
        id_kategori = int(id_kategori)
        stok = int(stok)
        stok_minimum = int(stok_minimum)
        harga = float(harga)
        
        if stok < 0 or stok_minimum < 0 or harga < 0:
            raise ValueError()
    except ValueError:
        flash('Stok, stok minimum, dan harga harus berupa angka positif.', 'danger')
        return redirect(url_for('barang'))
        
    success = db.update_barang(id_barang, kode, nama, id_kategori, stok, stok_minimum, satuan, harga)
    if success:
        flash('Barang berhasil diperbarui!', 'success')
    else:
        flash('Kode barang sudah terdaftar pada barang lain.', 'danger')
        
    return redirect(url_for('barang'))

@app.route('/barang/delete/<int:id_barang>', methods=['POST'])
@admin_required
def barang_delete(id_barang):
    success = db.delete_barang(id_barang)
    if success:
        flash('Barang berhasil dihapus.', 'success')
    else:
        flash('Barang gagal dihapus.', 'danger')
    return redirect(url_for('barang'))

# ==========================================
# TRANSAKSI MASUK (Admin & Staff)
# ==========================================

@app.route('/transaksi/masuk')
@login_required
def transaksi_masuk():
    # Admin and Staff can access
    barang_list = [dict(row) for row in db.list_barang()]
    transaksi_list = [dict(row) for row in db.list_transaksi_masuk()]
    return render_template('transaksi_masuk.html', barang_list=barang_list, transaksi_list=transaksi_list)

@app.route('/transaksi/masuk/add', methods=['POST'])
@login_required
def transaksi_masuk_add():
    id_barang = request.form.get('id_barang')
    jumlah = request.form.get('jumlah')
    tanggal = request.form.get('tanggal_masuk')
    supplier = request.form.get('supplier', '').strip()
    no_referensi = request.form.get('no_referensi', '').strip()
    created_by = session['user_id']
    
    if not (id_barang and jumlah and tanggal and supplier and no_referensi):
        flash('Seluruh kolom wajib diisi.', 'danger')
        return redirect(url_for('transaksi_masuk'))
        
    try:
        id_barang = int(id_barang)
        jumlah = int(jumlah)
        if jumlah <= 0:
            raise ValueError()
    except ValueError:
        flash('Jumlah barang masuk harus berupa angka positif lebih dari nol.', 'danger')
        return redirect(url_for('transaksi_masuk'))
        
    success, msg = db.create_transaksi_masuk(id_barang, jumlah, tanggal, supplier, no_referensi, created_by)
    if success:
        flash(msg, 'success')
    else:
        flash(msg, 'danger')
        
    redirect_to = request.form.get('redirect_to') or url_for('transaksi_masuk')
    return redirect(redirect_to)

# ==========================================
# TRANSAKSI KELUAR (Admin & Staff)
# ==========================================

@app.route('/transaksi/keluar')
@login_required
def transaksi_keluar():
    barang_list = [dict(row) for row in db.list_barang()]
    transaksi_list = [dict(row) for row in db.list_transaksi_keluar()]
    return render_template('transaksi_keluar.html', barang_list=barang_list, transaksi_list=transaksi_list)

@app.route('/transaksi/keluar/add', methods=['POST'])
@login_required
def transaksi_keluar_add():
    id_barang = request.form.get('id_barang')
    jumlah = request.form.get('jumlah')
    tanggal = request.form.get('tanggal_keluar')
    tujuan = request.form.get('tujuan', '').strip()
    no_referensi = request.form.get('no_referensi', '').strip()
    created_by = session['user_id']
    
    if not (id_barang and jumlah and tanggal and tujuan and no_referensi):
        flash('Seluruh kolom wajib diisi.', 'danger')
        return redirect(url_for('transaksi_keluar'))
        
    try:
        id_barang = int(id_barang)
        jumlah = int(jumlah)
        if jumlah <= 0:
            raise ValueError()
    except ValueError:
        flash('Jumlah barang keluar harus berupa angka positif lebih dari nol.', 'danger')
        return redirect(url_for('transaksi_keluar'))
        
    success, msg = db.create_transaksi_keluar(id_barang, jumlah, tanggal, tujuan, no_referensi, created_by)
    if success:
        flash(msg, 'success')
    else:
        flash(msg, 'danger')
        
    redirect_to = request.form.get('redirect_to') or url_for('transaksi_keluar')
    return redirect(redirect_to)

# ==========================================
# LAPORAN (Admin Only)
# ==========================================

@app.route('/laporan')
@admin_required
def laporan():
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    kategori_id = request.args.get('kategori_id', '')
    
    # List barang status
    barang_list = db.list_barang(id_kategori=kategori_id if kategori_id else None)
    
    # List transactions for period
    masuk_list = db.list_transaksi_masuk(start_date if start_date else None, end_date if end_date else None)
    keluar_list = db.list_transaksi_keluar(start_date if start_date else None, end_date if end_date else None)
    
    kategori_list = db.list_kategori()
    
    return render_template(
        'laporan.html', 
        barang_list=barang_list,
        masuk_list=masuk_list,
        keluar_list=keluar_list,
        kategori_list=kategori_list,
        start_date=start_date,
        end_date=end_date,
        kategori_id=kategori_id
    )

# ==========================================
# PENGGUNA CRUD (Admin Only)
# ==========================================

@app.route('/pengguna')
@admin_required
def pengguna():
    users_list = [dict(row) for row in db.list_users()]
    return render_template('pengguna.html', users_list=users_list)

@app.route('/pengguna/add', methods=['POST'])
@admin_required
def pengguna_add():
    username = request.form.get('username', '').strip().lower()
    password = request.form.get('password', '')
    role = request.form.get('role')
    is_active = int(request.form.get('is_active', 1))
    
    if not (username and password and role):
        flash('Seluruh kolom wajib diisi.', 'danger')
        return redirect(url_for('pengguna'))
        
    if len(password) < 6:
        flash('Password harus minimal 6 karakter.', 'danger')
        return redirect(url_for('pengguna'))
        
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    success = db.create_user(username, password_hash, role, is_active)
    if success:
        flash('Akun pengguna berhasil dibuat!', 'success')
    else:
        flash('Username sudah digunakan.', 'danger')
        
    return redirect(url_for('pengguna'))

@app.route('/pengguna/edit/<int:id_user>', methods=['POST'])
@admin_required
def pengguna_edit(id_user):
    role = request.form.get('role')
    is_active = int(request.form.get('is_active', 1))
    
    if not role:
        flash('Kolom Role harus diisi.', 'danger')
        return redirect(url_for('pengguna'))
        
    # Prevent self-deactivation or self-demotion
    if id_user == session['user_id']:
        if role != 'admin' or is_active == 0:
            flash('Anda tidak dapat menonaktifkan atau mengubah role akun Anda sendiri.', 'danger')
            return redirect(url_for('pengguna'))
            
    success = db.update_user(id_user, role, is_active)
    if success:
        flash('Informasi pengguna berhasil diperbarui!', 'success')
    else:
        flash('Gagal memperbarui informasi pengguna.', 'danger')
        
    return redirect(url_for('pengguna'))

@app.route('/pengguna/reset-password/<int:id_user>', methods=['POST'])
@admin_required
def pengguna_reset_password(id_user):
    password = request.form.get('password', '')
    
    if not password or len(password) < 6:
        flash('Password baru minimal 6 karakter.', 'danger')
        return redirect(url_for('pengguna'))
        
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    success = db.update_user_password(id_user, password_hash)
    if success:
        flash('Password berhasil direset!', 'success')
    else:
        flash('Gagal mereset password.', 'danger')
        
    return redirect(url_for('pengguna'))

@app.route('/pengguna/delete/<int:id_user>', methods=['POST'])
@admin_required
def pengguna_delete(id_user):
    if id_user == session['user_id']:
        flash('Anda tidak dapat menghapus akun Anda sendiri.', 'danger')
        return redirect(url_for('pengguna'))
        
    success = db.delete_user(id_user)
    if success:
        flash('Pengguna berhasil dihapus.', 'success')
    else:
        flash('Pengguna gagal dihapus. Kemungkinan user memiliki data transaksi terkait.', 'danger')
        
    return redirect(url_for('pengguna'))

# ==========================================
# REST API FOR FRONTEND AJAX / POLL
# ==========================================

@app.route('/api/notifikasi')
@login_required
def api_notifikasi():
    # Run trigger check
    db.check_and_trigger_low_stock_notifications()
    notifs = db.list_notifikasi()
    unread_count = db.get_unread_notifikasi_count()
    return jsonify({
        'status': 'success',
        'unread_count': unread_count,
        'notifications': [dict(n) for n in notifs]
    })

@app.route('/api/notifikasi/read/<int:id_notifikasi>', methods=['POST'])
@login_required
def api_notifikasi_read(id_notifikasi):
    success = db.mark_notifikasi_as_read(id_notifikasi)
    return jsonify({
        'status': 'success' if success else 'error',
        'unread_count': db.get_unread_notifikasi_count()
    })

@app.route('/api/notifikasi/read-all', methods=['POST'])
@login_required
def api_notifikasi_read_all():
    success = db.mark_all_notifikasi_as_read()
    return jsonify({
        'status': 'success' if success else 'error',
        'unread_count': db.get_unread_notifikasi_count()
    })

@app.route('/api/barang/<int:id_barang>')
@login_required
def api_barang_details(id_barang):
    barang = db.get_barang_by_id(id_barang)
    if barang:
        return jsonify({
            'status': 'success',
            'barang': dict(barang)
        })
    return jsonify({
        'status': 'error',
        'message': 'Barang tidak ditemukan'
    }), 404

@app.route('/api/barang')
@login_required
def api_list_barang():
    search = request.args.get('search', '')
    id_kategori = request.args.get('id_kategori', '')
    order_by = request.args.get('order_by', '')
    sort_dir = request.args.get('sort_dir', 'ASC')
    
    barang_list = db.list_barang(
        search=search if search else None,
        id_kategori=id_kategori if id_kategori else None,
        order_by=order_by if order_by else None,
        sort_dir=sort_dir
    )
    
    return jsonify({
        'status': 'success',
        'barang': [dict(b) for b in barang_list]
    })

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
