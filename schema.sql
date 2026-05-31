-- DDL SQL Migration for Warehouse Inventory System (SQLite)

-- 1. Table User
CREATE TABLE IF NOT EXISTS User (
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'staff')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_login DATETIME
);

-- 2. Table Kategori
CREATE TABLE IF NOT EXISTS Kategori (
    id_kategori INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_kategori TEXT UNIQUE NOT NULL,
    deskripsi TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. Table Barang
CREATE TABLE IF NOT EXISTS Barang (
    id_barang INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_barang TEXT UNIQUE NOT NULL,
    nama_barang TEXT NOT NULL,
    id_kategori INTEGER NOT NULL,
    stok INTEGER NOT NULL DEFAULT 0 CHECK (stok >= 0),
    stok_minimum INTEGER NOT NULL DEFAULT 0 CHECK (stok_minimum >= 0),
    satuan TEXT NOT NULL,
    harga REAL NOT NULL DEFAULT 0.0 CHECK (harga >= 0.0),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_kategori) REFERENCES Kategori (id_kategori) ON DELETE RESTRICT
);

-- 4. Table Transaksi_Masuk
CREATE TABLE IF NOT EXISTS Transaksi_Masuk (
    id_transaksi_masuk INTEGER PRIMARY KEY AUTOINCREMENT,
    id_barang INTEGER NOT NULL,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    tanggal_masuk DATE NOT NULL,
    supplier TEXT NOT NULL,
    no_referensi TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_barang) REFERENCES Barang (id_barang) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES User (id_user) ON DELETE RESTRICT
);

-- 5. Table Transaksi_Keluar
CREATE TABLE IF NOT EXISTS Transaksi_Keluar (
    id_transaksi_keluar INTEGER PRIMARY KEY AUTOINCREMENT,
    id_barang INTEGER NOT NULL,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    tanggal_keluar DATE NOT NULL,
    tujuan TEXT NOT NULL,
    no_referensi TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_barang) REFERENCES Barang (id_barang) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES User (id_user) ON DELETE RESTRICT
);

-- 6. Table Notifikasi
CREATE TABLE IF NOT EXISTS Notifikasi (
    id_notifikasi INTEGER PRIMARY KEY AUTOINCREMENT,
    id_barang INTEGER NOT NULL,
    pesan TEXT NOT NULL,
    waktu_notif DATETIME DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'belum_dibaca' CHECK (status IN ('belum_dibaca', 'sudah_dibaca')),
    FOREIGN KEY (id_barang) REFERENCES Barang (id_barang) ON DELETE CASCADE
);
