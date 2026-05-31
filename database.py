import sqlite3
import os
import bcrypt
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gudang.db')
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Initializes database tables and seeds default admin and staff accounts."""
    if not os.path.exists(SCHEMA_PATH):
        raise FileNotFoundError(f"Schema file not found at {SCHEMA_PATH}")

    conn = get_db_connection()
    try:
        # Read schema DDL
        with open(SCHEMA_PATH, 'r') as f:
            schema_ddl = f.read()
        
        # Execute schema script
        conn.executescript(schema_ddl)
        conn.commit()

        # Seed default users if table is empty
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM User")
        count = cursor.fetchone()[0]

        if count == 0:
            print("Seeding default users...")
            # Hash passwords
            admin_pw_hash = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            staff_pw_hash = bcrypt.hashpw("staff123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

            cursor.execute(
                "INSERT INTO User (username, password_hash, role, is_active) VALUES (?, ?, ?, ?)",
                ("admin", admin_pw_hash, "admin", 1)
            )
            cursor.execute(
                "INSERT INTO User (username, password_hash, role, is_active) VALUES (?, ?, ?, ?)",
                ("staff", staff_pw_hash, "staff", 1)
            )
            conn.commit()
            print("Database seeding completed.")
    except Exception as e:
        conn.rollback()
        print(f"Error initializing database: {e}")
        raise e
    finally:
        conn.close()

# ==========================================
# USER OPERATIONS
# ==========================================

def get_user_by_username(username):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM User WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user

def get_user_by_id(id_user):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM User WHERE id_user = ?", (id_user,)).fetchone()
    conn.close()
    return user

def create_user(username, password_hash, role, is_active=1):
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO User (username, password_hash, role, is_active) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, is_active)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def update_user(id_user, role, is_active):
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE User SET role = ?, is_active = ? WHERE id_user = ?",
            (role, is_active, id_user)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def update_user_password(id_user, password_hash):
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE User SET password_hash = ? WHERE id_user = ?",
            (password_hash, id_user)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def delete_user(id_user):
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM User WHERE id_user = ?", (id_user,))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def list_users():
    conn = get_db_connection()
    users = conn.execute("SELECT id_user, username, role, is_active, created_at, last_login FROM User ORDER BY id_user").fetchall()
    conn.close()
    return users

def update_last_login(id_user):
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE User SET last_login = ? WHERE id_user = ?",
            (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), id_user)
        )
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


# ==========================================
# KATEGORI OPERATIONS
# ==========================================

def list_kategori():
    conn = get_db_connection()
    kategori = conn.execute("SELECT * FROM Kategori ORDER BY nama_kategori").fetchall()
    conn.close()
    return kategori

def get_kategori_by_id(id_kategori):
    conn = get_db_connection()
    res = conn.execute("SELECT * FROM Kategori WHERE id_kategori = ?", (id_kategori,)).fetchone()
    conn.close()
    return res

def create_kategori(nama_kategori, deskripsi):
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO Kategori (nama_kategori, deskripsi) VALUES (?, ?)",
            (nama_kategori, deskripsi)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def update_kategori(id_kategori, nama_kategori, deskripsi):
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE Kategori SET nama_kategori = ?, deskripsi = ? WHERE id_kategori = ?",
            (nama_kategori, deskripsi, id_kategori)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_kategori(id_kategori):
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM Kategori WHERE id_kategori = ?", (id_kategori,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # Failed if linked to Barang (foreign key restrict)
    finally:
        conn.close()


# ==========================================
# BARANG OPERATIONS
# ==========================================

def list_barang(search=None, id_kategori=None, order_by=None, sort_dir='ASC'):
    conn = get_db_connection()
    
    query = """
        SELECT b.*, k.nama_kategori 
        FROM Barang b
        JOIN Kategori k ON b.id_kategori = k.id_kategori
    """
    params = []
    conditions = []
    
    if search:
        conditions.append("(b.nama_barang LIKE ? OR b.kode_barang LIKE ? OR k.nama_kategori LIKE ?)")
        search_param = f"%{search}%"
        params.extend([search_param, search_param, search_param])
        
    if id_kategori:
        conditions.append("b.id_kategori = ?")
        params.append(id_kategori)
        
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
        
    # Prevent SQL Injection on sorting columns
    allowed_cols = {
        'nama_barang': 'b.nama_barang',
        'kode_barang': 'b.kode_barang',
        'stok': 'b.stok',
        'harga': 'b.harga',
        'nama_kategori': 'k.nama_kategori',
        'created_at': 'b.created_at'
    }
    
    sort_col = allowed_cols.get(order_by, 'b.created_at')
    direction = 'DESC' if sort_dir.upper() == 'DESC' else 'ASC'
    
    query += f" ORDER BY {sort_col} {direction}"
    
    barang = conn.execute(query, params).fetchall()
    conn.close()
    return barang

def get_barang_by_id(id_barang):
    conn = get_db_connection()
    barang = conn.execute("""
        SELECT b.*, k.nama_kategori 
        FROM Barang b
        JOIN Kategori k ON b.id_kategori = k.id_kategori
        WHERE b.id_barang = ?
    """, (id_barang,)).fetchone()
    conn.close()
    return barang

def get_barang_by_kode(kode_barang):
    conn = get_db_connection()
    barang = conn.execute("SELECT * FROM Barang WHERE kode_barang = ?", (kode_barang,)).fetchone()
    conn.close()
    return barang

def create_barang(kode_barang, nama_barang, id_kategori, stok, stok_minimum, satuan, harga):
    conn = get_db_connection()
    try:
        conn.execute(
            """INSERT INTO Barang (kode_barang, nama_barang, id_kategori, stok, stok_minimum, satuan, harga)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (kode_barang, nama_barang, id_kategori, stok, stok_minimum, satuan, harga)
        )
        conn.commit()
        
        # Check stock immediately for minimum stock warning
        check_and_trigger_low_stock_notifications()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def update_barang(id_barang, kode_barang, nama_barang, id_kategori, stok, stok_minimum, satuan, harga):
    conn = get_db_connection()
    try:
        conn.execute(
            """UPDATE Barang 
               SET kode_barang = ?, nama_barang = ?, id_kategori = ?, stok = ?, stok_minimum = ?, satuan = ?, harga = ?
               WHERE id_barang = ?""",
            (kode_barang, nama_barang, id_kategori, stok, stok_minimum, satuan, harga, id_barang)
        )
        conn.commit()
        
        # Check stock immediately for minimum stock warning
        check_and_trigger_low_stock_notifications()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_barang(id_barang):
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM Barang WHERE id_barang = ?", (id_barang,))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


# ==========================================
# TRANSAKSI OPERATIONS
# ==========================================

def create_transaksi_masuk(id_barang, jumlah, tanggal_masuk, supplier, no_referensi, created_by):
    conn = get_db_connection()
    try:
        # Check if barang exists
        barang = conn.execute("SELECT * FROM Barang WHERE id_barang = ?", (id_barang,)).fetchone()
        if not barang:
            return False, "Barang tidak ditemukan."
            
        # Insert transaction
        conn.execute(
            """INSERT INTO Transaksi_Masuk (id_barang, jumlah, tanggal_masuk, supplier, no_referensi, created_by)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (id_barang, jumlah, tanggal_masuk, supplier, no_referensi, created_by)
        )
        # Update stock
        conn.execute(
            "UPDATE Barang SET stok = stok + ? WHERE id_barang = ?",
            (jumlah, id_barang)
        )
        conn.commit()
        
        # Check notifications
        check_and_trigger_low_stock_notifications()
        return True, "Transaksi masuk berhasil dicatat."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def create_transaksi_keluar(id_barang, jumlah, tanggal_keluar, tujuan, no_referensi, created_by):
    conn = get_db_connection()
    try:
        # Check if barang exists and check stock
        barang = conn.execute("SELECT * FROM Barang WHERE id_barang = ?", (id_barang,)).fetchone()
        if not barang:
            return False, "Barang tidak ditemukan."
            
        if barang['stok'] < jumlah:
            return False, "Stok tidak mencukupi."
            
        # Insert transaction
        conn.execute(
            """INSERT INTO Transaksi_Keluar (id_barang, jumlah, tanggal_keluar, tujuan, no_referensi, created_by)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (id_barang, jumlah, tanggal_keluar, tujuan, no_referensi, created_by)
        )
        # Update stock
        conn.execute(
            "UPDATE Barang SET stok = stok - ? WHERE id_barang = ?",
            (jumlah, id_barang)
        )
        conn.commit()
        
        # Check notifications
        check_and_trigger_low_stock_notifications()
        return True, "Transaksi keluar berhasil dicatat."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def list_transaksi_masuk(start_date=None, end_date=None):
    conn = get_db_connection()
    query = """
        SELECT tm.*, b.nama_barang, b.kode_barang, u.username
        FROM Transaksi_Masuk tm
        JOIN Barang b ON tm.id_barang = b.id_barang
        JOIN User u ON tm.created_by = u.id_user
    """
    params = []
    if start_date and end_date:
        query += " WHERE tm.tanggal_masuk BETWEEN ? AND ?"
        params.extend([start_date, end_date])
    elif start_date:
        query += " WHERE tm.tanggal_masuk >= ?"
        params.append(start_date)
    elif end_date:
        query += " WHERE tm.tanggal_masuk <= ?"
        params.append(end_date)
        
    query += " ORDER BY tm.tanggal_masuk DESC, tm.id_transaksi_masuk DESC"
    res = conn.execute(query, params).fetchall()
    conn.close()
    return res

def list_transaksi_keluar(start_date=None, end_date=None):
    conn = get_db_connection()
    query = """
        SELECT tk.*, b.nama_barang, b.kode_barang, u.username
        FROM Transaksi_Keluar tk
        JOIN Barang b ON tk.id_barang = b.id_barang
        JOIN User u ON tk.created_by = u.id_user
    """
    params = []
    if start_date and end_date:
        query += " WHERE tk.tanggal_keluar BETWEEN ? AND ?"
        params.extend([start_date, end_date])
    elif start_date:
        query += " WHERE tk.tanggal_keluar >= ?"
        params.append(start_date)
    elif end_date:
        query += " WHERE tk.tanggal_keluar <= ?"
        params.append(end_date)
        
    query += " ORDER BY tk.tanggal_keluar DESC, tk.id_transaksi_keluar DESC"
    res = conn.execute(query, params).fetchall()
    conn.close()
    return res


# ==========================================
# NOTIFIKASI OPERATIONS
# ==========================================

def list_notifikasi(status=None):
    conn = get_db_connection()
    query = """
        SELECT n.*, b.nama_barang, b.kode_barang, b.stok, b.stok_minimum, b.satuan
        FROM Notifikasi n
        JOIN Barang b ON n.id_barang = b.id_barang
    """
    params = []
    if status:
        query += " WHERE n.status = ?"
        params.append(status)
    query += " ORDER BY n.waktu_notif DESC"
    res = conn.execute(query, params).fetchall()
    conn.close()
    return res

def get_unread_notifikasi_count():
    conn = get_db_connection()
    count = conn.execute("SELECT COUNT(*) FROM Notifikasi WHERE status = 'belum_dibaca'").fetchone()[0]
    conn.close()
    return count

def mark_notifikasi_as_read(id_notifikasi):
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE Notifikasi SET status = 'sudah_dibaca' WHERE id_notifikasi = ?",
            (id_notifikasi,)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def mark_all_notifikasi_as_read():
    conn = get_db_connection()
    try:
        conn.execute("UPDATE Notifikasi SET status = 'sudah_dibaca' WHERE status = 'belum_dibaca'")
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def check_and_trigger_low_stock_notifications():
    """Checks all items with low stock and registers a new notification if there isn't an unread one."""
    conn = get_db_connection()
    try:
        # Find all items where stock <= stock_minimum
        low_stock_items = conn.execute(
            "SELECT id_barang, nama_barang, kode_barang, stok, stok_minimum, satuan FROM Barang WHERE stok <= stok_minimum"
        ).fetchall()
        
        for item in low_stock_items:
            # Check if there is already an active (unread) notification for this item
            existing = conn.execute(
                "SELECT id_notifikasi FROM Notifikasi WHERE id_barang = ? AND status = 'belum_dibaca'",
                (item['id_barang'],)
            ).fetchone()
            
            if not existing:
                pesan = f"Stok barang '{item['nama_barang']}' ({item['kode_barang']}) menipis. Sisa stok: {item['stok']} {item['satuan']} (Batas minimum: {item['stok_minimum']} {item['satuan']})."
                conn.execute(
                    "INSERT INTO Notifikasi (id_barang, pesan) VALUES (?, ?)",
                    (item['id_barang'], pesan)
                )
        
        # Also clean up unread notifications for items that are no longer low on stock
        # (e.g. they got restocked, so we can auto-read or mark read)
        conn.execute("""
            UPDATE Notifikasi 
            SET status = 'sudah_dibaca'
            WHERE status = 'belum_dibaca' AND id_barang NOT IN (
                SELECT id_barang FROM Barang WHERE stok <= stok_minimum
            )
        """)
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error triggering notifications: {e}")
    finally:
        conn.close()


# ==========================================
# STATISTIK / DASHBOARD OPERATIONS
# ==========================================

def get_admin_dashboard_stats():
    conn = get_db_connection()
    
    total_barang = conn.execute("SELECT COUNT(*) FROM Barang").fetchone()[0]
    total_kategori = conn.execute("SELECT COUNT(*) FROM Kategori").fetchone()[0]
    
    today = datetime.now().strftime('%Y-%m-%d')
    transaksi_masuk_hari_ini = conn.execute("SELECT COUNT(*) FROM Transaksi_Masuk WHERE tanggal_masuk = ?", (today,)).fetchone()[0]
    transaksi_keluar_hari_ini = conn.execute("SELECT COUNT(*) FROM Transaksi_Keluar WHERE tanggal_keluar = ?", (today,)).fetchone()[0]
    
    low_stock_count = conn.execute("SELECT COUNT(*) FROM Barang WHERE stok <= stok_minimum").fetchone()[0]
    
    # Get recent activities (union of both transactions)
    recent_transactions = conn.execute("""
        SELECT 'masuk' as tipe, tm.tanggal_masuk as tanggal, tm.jumlah, b.nama_barang, tm.supplier as pihak, u.username
        FROM Transaksi_Masuk tm
        JOIN Barang b ON tm.id_barang = b.id_barang
        JOIN User u ON tm.created_by = u.id_user
        
        UNION ALL
        
        SELECT 'keluar' as tipe, tk.tanggal_keluar as tanggal, tk.jumlah, b.nama_barang, tk.tujuan as pihak, u.username
        FROM Transaksi_Keluar tk
        JOIN Barang b ON tk.id_barang = b.id_barang
        JOIN User u ON tk.created_by = u.id_user
        
        ORDER BY tanggal DESC
        LIMIT 5
    """).fetchall()
    
    # Low stock list
    low_stock_list = conn.execute("""
        SELECT b.*, k.nama_kategori 
        FROM Barang b
        JOIN Kategori k ON b.id_kategori = k.id_kategori
        WHERE b.stok <= b.stok_minimum
        ORDER BY b.stok ASC
    """).fetchall()
    
    conn.close()
    
    return {
        'total_barang': total_barang,
        'total_kategori': total_kategori,
        'transaksi_hari_ini': transaksi_masuk_hari_ini + transaksi_keluar_hari_ini,
        'low_stock_count': low_stock_count,
        'recent_transactions': [dict(row) for row in recent_transactions],
        'low_stock_list': [dict(row) for row in low_stock_list]
    }

if __name__ == '__main__':
    # Test initialization
    init_db()
    print("Database check complete.")
