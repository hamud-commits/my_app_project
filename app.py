from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'rahasia123'
DB = 'data.db'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL)''')

    cur.execute('''CREATE TABLE IF NOT EXISTS kategori (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode TEXT NOT NULL UNIQUE,
        nama TEXT NOT NULL,
        keterangan TEXT)''')

    cur.execute('''CREATE TABLE IF NOT EXISTS satuan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode TEXT NOT NULL UNIQUE,
        nama TEXT NOT NULL,
        singkatan TEXT)''')

    cur.execute('''CREATE TABLE IF NOT EXISTS barang (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        nama_barang TEXT NOT NULL,
        kategori_id INTEGER,
        satuan_id   INTEGER,
        jumlah      REAL DEFAULT 0,
        harga       REAL DEFAULT 0,
        keterangan  TEXT,
        FOREIGN KEY (kategori_id) REFERENCES kategori(id),
        FOREIGN KEY (satuan_id)   REFERENCES satuan(id))''')

    cur.execute('''CREATE TABLE IF NOT EXISTS pembelian (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        no_faktur   TEXT NOT NULL UNIQUE,
        supplier    TEXT NOT NULL,
        tanggal     TEXT NOT NULL,
        ppn         REAL DEFAULT 0,
        total       REAL DEFAULT 0,
        created_by  TEXT)''')

    cur.execute('''CREATE TABLE IF NOT EXISTS detail_pembelian (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        pembelian_id  INTEGER NOT NULL,
        barang_id     INTEGER NOT NULL,
        jumlah        REAL DEFAULT 0,
        harga         REAL DEFAULT 0,
        diskon        REAL DEFAULT 0,
        subtotal      REAL DEFAULT 0,
        FOREIGN KEY (pembelian_id) REFERENCES pembelian(id),
        FOREIGN KEY (barang_id)    REFERENCES barang(id))''')

    cur.execute("SELECT * FROM users WHERE username='admin'")
    if not cur.fetchone():
        cur.execute("INSERT INTO users (username, password) VALUES ('admin', 'admin123')")

    conn.commit()
    conn.close()

# ── LOGIN ──────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)).fetchone()
        conn.close()
        if user:
            session['user'] = username
            return redirect(url_for('dashboard'))
        else:
            error = 'Username atau password salah!'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ── DASHBOARD ──────────────────────────────────────
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    jml_kategori  = conn.execute("SELECT COUNT(*) FROM kategori").fetchone()[0]
    jml_satuan    = conn.execute("SELECT COUNT(*) FROM satuan").fetchone()[0]
    jml_barang    = conn.execute("SELECT COUNT(*) FROM barang").fetchone()[0]
    jml_pembelian = conn.execute("SELECT COUNT(*) FROM pembelian").fetchone()[0]
    total_nilai   = conn.execute("SELECT SUM(total) FROM pembelian").fetchone()[0] or 0
    conn.close()
    return render_template('dashboard.html', user=session['user'],
                           jml_kategori=jml_kategori, jml_satuan=jml_satuan,
                           jml_barang=jml_barang, jml_pembelian=jml_pembelian,
                           total_nilai=total_nilai)

# ── MASTER DATA 1 : KATEGORI ───────────────────────
@app.route('/kategori')
def kategori():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    data = conn.execute("SELECT * FROM kategori ORDER BY id ASC").fetchall()
    conn.close()
    return render_template('master1.html', data=data)

@app.route('/kategori/tambah', methods=['POST'])
def kategori_tambah():
    kode = request.form['kode']
    nama = request.form['nama']
    ket  = request.form['keterangan']
    conn = get_db()
    try:
        conn.execute("INSERT INTO kategori (kode, nama, keterangan) VALUES (?,?,?)",
                     (kode, nama, ket))
        conn.commit()
        flash('Data kategori berhasil ditambah!', 'success')
    except:
        flash('Kode sudah ada!', 'danger')
    conn.close()
    return redirect(url_for('kategori'))

@app.route('/kategori/hapus/<int:id>')
def kategori_hapus(id):
    conn = get_db()
    conn.execute("DELETE FROM kategori WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash('Data berhasil dihapus!', 'success')
    return redirect(url_for('kategori'))

# ── MASTER DATA 2 : SATUAN ─────────────────────────
@app.route('/satuan')
def satuan():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    data = conn.execute("SELECT * FROM satuan ORDER BY id ASC").fetchall()
    conn.close()
    return render_template('master2.html', data=data)

@app.route('/satuan/tambah', methods=['POST'])
def satuan_tambah():
    kode  = request.form['kode']
    nama  = request.form['nama']
    sing  = request.form['singkatan']
    conn  = get_db()
    try:
        conn.execute("INSERT INTO satuan (kode, nama, singkatan) VALUES (?,?,?)",
                     (kode, nama, sing))
        conn.commit()
        flash('Data satuan berhasil ditambah!', 'success')
    except:
        flash('Kode sudah ada!', 'danger')
    conn.close()
    return redirect(url_for('satuan'))

@app.route('/satuan/hapus/<int:id>')
def satuan_hapus(id):
    conn = get_db()
    conn.execute("DELETE FROM satuan WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash('Data berhasil dihapus!', 'success')
    return redirect(url_for('satuan'))

# ── INPUT DATA BARANG ──────────────────────────────
@app.route('/input', methods=['GET', 'POST'])
def input_data():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    kategoris = conn.execute("SELECT * FROM kategori").fetchall()
    satuans   = conn.execute("SELECT * FROM satuan").fetchall()

    if request.method == 'POST':
        nama_barang = request.form['nama_barang']
        kategori_id = request.form['kategori_id']
        satuan_id   = request.form['satuan_id']
        jumlah      = request.form['jumlah']
        harga       = request.form['harga']
        keterangan  = request.form['keterangan']
        try:
            conn.execute('''
                INSERT INTO barang (nama_barang, kategori_id, satuan_id, jumlah, harga, keterangan)
                VALUES (?,?,?,?,?,?)
            ''', (nama_barang, kategori_id, satuan_id, jumlah, harga, keterangan))
            conn.commit()
            flash('Data berhasil disimpan!', 'success')
        except Exception as e:
            flash(f'Gagal simpan: {e}', 'danger')
        conn.close()
        return redirect(url_for('input_data'))

    data = conn.execute('''
        SELECT b.*, k.nama as nama_kategori, s.nama as nama_satuan
        FROM barang b
        LEFT JOIN kategori k ON b.kategori_id = k.id
        LEFT JOIN satuan   s ON b.satuan_id   = s.id
        ORDER BY b.id DESC
    ''').fetchall()
    conn.close()
    return render_template('input.html', kategoris=kategoris,
                           satuans=satuans, data=data)

@app.route('/input/hapus/<int:id>')
def input_hapus(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    conn.execute("DELETE FROM barang WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash('Data berhasil dihapus!', 'success')
    return redirect(url_for('input_data'))

# ── TRANSAKSI PEMBELIAN ────────────────────────────
@app.route('/transaksi')
def transaksi():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    data = conn.execute('''
        SELECT p.*, COUNT(d.id) as jml_item
        FROM pembelian p
        LEFT JOIN detail_pembelian d ON p.id = d.pembelian_id
        GROUP BY p.id
        ORDER BY p.id DESC
    ''').fetchall()
    conn.close()
    return render_template('transaksi.html', data=data)

@app.route('/transaksi/tambah', methods=['GET', 'POST'])
def transaksi_tambah():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    barangs = conn.execute('''
        SELECT b.*, s.singkatan as satuan
        FROM barang b
        LEFT JOIN satuan s ON b.satuan_id = s.id
    ''').fetchall()

    if request.method == 'POST':
        no_faktur  = request.form['no_faktur']
        supplier   = request.form['supplier']
        tanggal    = request.form['tanggal']
        ppn        = float(request.form.get('ppn', 0))
        barang_ids = request.form.getlist('barang_id[]')
        jumlahs    = request.form.getlist('jumlah[]')
        hargas     = request.form.getlist('harga[]')
        diskons    = request.form.getlist('diskon[]')

        try:
            subtotal_all = 0
            details = []
            for i in range(len(barang_ids)):
                jml  = float(jumlahs[i])
                hrg  = float(hargas[i])
                dsk  = float(diskons[i]) if diskons[i] else 0
                sub  = jml * hrg * (1 - dsk / 100)
                subtotal_all += sub
                details.append((barang_ids[i], jml, hrg, dsk, sub))

            total_akhir = subtotal_all + (subtotal_all * ppn / 100)

            cur = conn.cursor()
            cur.execute('''
                INSERT INTO pembelian (no_faktur, supplier, tanggal, ppn, total, created_by)
                VALUES (?,?,?,?,?,?)
            ''', (no_faktur, supplier, tanggal, ppn, total_akhir, session['user']))
            pembelian_id = cur.lastrowid

            for d in details:
                cur.execute('''
                    INSERT INTO detail_pembelian
                    (pembelian_id, barang_id, jumlah, harga, diskon, subtotal)
                    VALUES (?,?,?,?,?,?)
                ''', (pembelian_id, d[0], d[1], d[2], d[3], d[4]))

                # Update stok barang
                cur.execute('''
                    UPDATE barang SET jumlah = jumlah + ? WHERE id = ?
                ''', (d[1], d[0]))

            conn.commit()
            flash('Transaksi pembelian berhasil disimpan!', 'success')
            conn.close()
            return redirect(url_for('transaksi'))

        except Exception as e:
            flash(f'Gagal simpan: {e}', 'danger')

    conn.close()
    now = datetime.now().strftime('%Y-%m-%d')
    return render_template('transaksi_tambah.html', barangs=barangs, now=now)

@app.route('/transaksi/detail/<int:id>')
def transaksi_detail(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    header = conn.execute("SELECT * FROM pembelian WHERE id=?", (id,)).fetchone()
    detail = conn.execute('''
        SELECT d.*, b.nama_barang, s.singkatan as satuan
        FROM detail_pembelian d
        LEFT JOIN barang b ON d.barang_id = b.id
        LEFT JOIN satuan s ON b.satuan_id = s.id
        WHERE d.pembelian_id = ?
    ''', (id,)).fetchall()
    conn.close()
    return render_template('transaksi_detail.html', header=header, detail=detail)

@app.route('/transaksi/hapus/<int:id>')
def transaksi_hapus(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    # Kembalikan stok barang
    details = conn.execute(
        "SELECT * FROM detail_pembelian WHERE pembelian_id=?", (id,)).fetchall()
    for d in details:
        conn.execute("UPDATE barang SET jumlah = jumlah - ? WHERE id = ?",
                     (d['jumlah'], d['barang_id']))
    conn.execute("DELETE FROM detail_pembelian WHERE pembelian_id=?", (id,))
    conn.execute("DELETE FROM pembelian WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash('Transaksi berhasil dihapus!', 'success')
    return redirect(url_for('transaksi'))

# ── LAPORAN ────────────────────────────────────────
@app.route('/laporan/barang')
def laporan_barang():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    data = conn.execute('''
        SELECT b.*, k.nama as nama_kategori, s.nama as nama_satuan, s.singkatan
        FROM barang b
        LEFT JOIN kategori k ON b.kategori_id = k.id
        LEFT JOIN satuan   s ON b.satuan_id   = s.id
        ORDER BY b.id ASC
    ''').fetchall()
    total = conn.execute("SELECT SUM(jumlah * harga) FROM barang").fetchone()[0] or 0
    conn.close()
    now = datetime.now().strftime('%d-%m-%Y %H:%M')
    return render_template('laporan_barang.html', data=data, total=total, now=now)

@app.route('/laporan/pembelian')
def laporan_pembelian():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    data = conn.execute('''
        SELECT p.*, COUNT(d.id) as jml_item
        FROM pembelian p
        LEFT JOIN detail_pembelian d ON p.id = d.pembelian_id
        GROUP BY p.id
        ORDER BY p.tanggal DESC
    ''').fetchall()
    total = conn.execute("SELECT SUM(total) FROM pembelian").fetchone()[0] or 0
    conn.close()
    now = datetime.now().strftime('%d-%m-%Y %H:%M')
    return render_template('laporan_pembelian.html', data=data, total=total, now=now)

import os
if __name__ == "__main__":
    init_db()
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )