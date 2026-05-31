import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gudang.db')

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

# ---- Tambah Kategori ----
kategori_data = [
    ('Elektronik',      'Perangkat elektronik dan komputer'),
    ('Perabot Kantor',  'Furnitur dan perlengkapan kantor'),
    ('ATK',             'Alat tulis dan perlengkapan kantor'),
    ('Jaringan',        'Perangkat jaringan dan kabel'),
]

for nama, desk in kategori_data:
    try:
        conn.execute("INSERT OR IGNORE INTO Kategori (nama_kategori, deskripsi) VALUES (?, ?)", (nama, desk))
    except Exception as e:
        print(f"Kategori {nama}: {e}")
conn.commit()

# Ambil mapping nama -> id
kat = {row[1]: row[0] for row in conn.execute("SELECT id_kategori, nama_kategori FROM Kategori").fetchall()}
print("Kategori:", kat)

# ---- Tambah Barang ----
barang_list = [
    # kode,        nama,                            id_kat,            stok, stok_min, satuan,  harga
    ('MNT-001', 'Monitor LED 24 Inch',   kat['Elektronik'],    15, 5,  'Unit',  2850000),
    ('MNT-002', 'Monitor LED 27 Inch',   kat['Elektronik'],     8, 3,  'Unit',  4200000),
    ('MNT-003', 'Monitor Curved 32 Inch',kat['Elektronik'],     4, 2,  'Unit',  6750000),
    ('CPU-001', 'CPU Desktop Core i5',   kat['Elektronik'],    10, 3,  'Unit',  6500000),
    ('CPU-002', 'CPU Desktop Core i7',   kat['Elektronik'],     5, 2,  'Unit',  9200000),
    ('KBD-001', 'Keyboard Wireless',     kat['Elektronik'],    30, 10, 'Unit',   350000),
    ('MSE-001', 'Mouse Optical USB',     kat['Elektronik'],    40, 10, 'Unit',   125000),
    ('LPT-001', 'Laptop Core i7 16GB',   kat['Elektronik'],     5, 2,  'Unit', 14500000),
    ('PRJ-001', 'Proyektor Full HD',     kat['Elektronik'],     3, 1,  'Unit',  8500000),
    ('UPS-001', 'UPS 650VA',             kat['Elektronik'],     4, 2,  'Unit',   650000),
    ('KRS-001', 'Kursi Ergonomis',       kat['Perabot Kantor'], 12, 4, 'Unit',  1800000),
    ('MJA-001', 'Meja Kerja Standar',    kat['Perabot Kantor'],  7, 2, 'Unit',  2200000),
    ('ATK-001', 'Kertas HVS A4 (Rim)',   kat['ATK'],            50, 20, 'Rim',    55000),
    ('ATK-002', 'Pulpen Ballpoint Box',  kat['ATK'],            60, 15, 'Kotak',  35000),
    ('ATK-003', 'Toner Printer HP',      kat['ATK'],            10, 4,  'Buah',  450000),
    ('NET-001', 'Switch 8-Port',         kat['Jaringan'],        6, 2,  'Unit',  380000),
    ('NET-002', 'Kabel UTP Cat6 50m',    kat['Jaringan'],       20, 5,  'Rol',   175000),
    ('NET-003', 'Router WiFi AC1200',    kat['Jaringan'],        8, 3,  'Unit',  450000),
]

ok = 0
for b in barang_list:
    try:
        conn.execute(
            "INSERT OR IGNORE INTO Barang (kode_barang, nama_barang, id_kategori, stok, stok_minimum, satuan, harga) VALUES (?, ?, ?, ?, ?, ?, ?)",
            b
        )
        ok += 1
        print(f"  + {b[1]}")
    except Exception as e:
        print(f"  ! {b[1]}: {e}")

conn.commit()
conn.close()
print(f"\nSelesai! {ok} barang berhasil ditambahkan.")
