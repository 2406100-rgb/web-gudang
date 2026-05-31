# Aplikasi Inventaris Gudang (Gudangku)

Aplikasi Web Inventaris Gudang lengkap dan siap pakai, dibangun menggunakan **Python Flask** untuk backend, **SQLite** untuk database, dan **Bootstrap 5** untuk antarmuka pengguna yang bersih, responsif, dan premium.

Sistem ini mendukung dua aktor utama:
1. **Admin Gudang**: Memiliki akses penuh ke seluruh sistem (Kelola Barang, Kategori, Transaksi Masuk/Keluar, Laporan, Kelola Pengguna).
2. **Staff Gudang**: Memiliki akses terbatas hanya untuk melakukan pencatatan transaksi masuk, transaksi keluar, pencarian barang, filter/sorting, dan memantau notifikasi stok minimum.

---

## Struktur Folder Proyek

```text
Gudang/
├── static/
│   ├── css/
│   │   └── style.css       # Styling kustom (Tema modern, glassmorphism, responsive sidebar)
│   └── js/
│       └── main.js        # Polling notifikasi, searching, sorting, input validation & Excel export
├── templates/
│   ├── base.html          # Layout dasar & sidebar dinamis (Role-based UI)
│   ├── login.html         # Form login premium dengan visual validation
│   ├── dashboard.html     # Statistik ringkasan, riwayat aktivitas, daftar restok
│   ├── barang.html        # CRUD barang dengan modal dialog
│   ├── kategori.html      # CRUD kategori barang
│   ├── transaksi_masuk.html  # Form barang masuk & riwayat log masuk
│   ├── transaksi_keluar.html # Form barang keluar (dengan validasi real-time stok) & log keluar
│   ├── laporan.html       # Laporan inventaris, period filter & export Excel/PDF
│   └── pengguna.html      # CRUD pengguna & reset password
├── app.py                 # Backend Flask utama, routing, server-side validation & session management
├── database.py            # SQLite database manager, SQL queries & data seeding
├── schema.sql             # SQL Migration script untuk inisialisasi tabel
├── requirements.txt       # Daftar package dependensi Python
└── README.md              # Petunjuk penggunaan (Dokumen ini)
```

---

## Fitur Unggulan & Keamanan

1. **Role-Based Access Control (RBAC)**: Endpoint backend dan elemen UI dilindungi berdasarkan peran pengguna. Staff diblokir dari URL admin menggunakan decorator Flask dan mendapat respon `403 Forbidden`.
2. **Keamanan Kredensial**: Password di-hash di database menggunakan algoritma **Bcrypt**.
3. **Proteksi SQL Injection**: Seluruh interaksi database menggunakan query terparameter (*parameterized queries*) dari modul standard Python `sqlite3`.
4. **Session Timeout**: Session pengguna dikonfigurasi dengan durasi **30 menit**. Jika tidak ada aktivitas, session akan otomatis kedaluwarsa dan pengguna diarahkan ke login.
5. **Notifikasi Stok Minimum**: Sistem memeriksa stok secara otomatis. Jika stok berada di bawah/sama dengan stok minimum, notifikasi pop-up (Toast) dan daftar restok akan langsung muncul di dashboard.
6. **Ekspor Cepat**:
   - **Excel**: Diekspor menggunakan library client-side **SheetJS** secara instan.
   - **PDF**: Menggunakan print stylesheet khusus yang menyembunyikan sidebar/navbar dan memformat laporan dalam bentuk dokumen siap cetak/simpan ke PDF.

---

## Petunjuk Instalasi & Menjalankan Aplikasi

Pastikan komputer Anda telah terinstal **Python 3** (diuji menggunakan Python 3.13.0).

### Langkah 1: Clone / Masuk ke Direktori Proyek
Buka terminal/PowerShell di folder proyek:
```bash
cd c:\Users\Lenovo\Music\Gudang
```

### Langkah 2: Instal Dependensi
Jalankan perintah berikut untuk menginstal package yang dibutuhkan (Flask & bcrypt):
```bash
py -m pip install -r requirements.txt
```

### Langkah 3: Inisialisasi Database
Jalankan file database untuk membuat file database `gudang.db` dan mengimpor struktur tabel dari `schema.sql`:
```bash
py database.py
```
*Catatan: Akun default Admin dan Staff akan otomatis di-seed jika database masih kosong.*

### Langkah 4: Jalankan Server Aplikasi
Jalankan server Flask:
```bash
py app.py
```

### Langkah 5: Akses Aplikasi
Buka web browser dan akses alamat berikut:
[http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## Kredensial Akun untuk Pengujian

Gunakan akun default berikut untuk menguji sistem:

| Peran (Role) | Username | Password | Fitur Utama |
|---|---|---|---|
| **Admin Gudang** | `admin` | `admin123` | Semua fitur, Laporan, Kelola Akun, CRUD Barang/Kategori |
| **Staff Gudang** | `staff` | `staff123` | Transaksi Masuk, Transaksi Keluar, Pencarian & Filter, Notifikasi |
