# =========================================================
# DB.PY
# Koneksi ke database MySQL/MariaDB untuk menyimpan akun,
# feedback (suka/skip), dan playlist -- menggantikan
# penyimpanan file JSON lokal (users.json) yang dipakai
# sebelumnya.
#
# Konfigurasi koneksi diambil dari environment variable (.env):
#   MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
# =========================================================

import os

import pymysql
from pymysql.cursors import DictCursor


def _config():
    return {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "charset": "utf8mb4",
        "autocommit": True,
        "cursorclass": DictCursor,
    }


def _nama_database():
    return os.getenv("MYSQL_DATABASE", "rekomendasi_musik")


def get_connection():
    """
    Buka koneksi baru ke database aplikasi. Dipakai di tiap query
    (bukan koneksi tunggal yang dipakai terus-menerus) supaya
    sederhana dan aman dipakai di banyak request Flask sekaligus.
    """

    config = _config()
    config["database"] = _nama_database()
    return pymysql.connect(**config)


def init_db():
    """
    Siapkan database & tabel yang dibutuhkan aplikasi kalau belum
    ada (idempotent -- aman dipanggil berkali-kali, mis. tiap kali
    aplikasi start). Dipanggil sekali dari app.py saat startup.
    """

    nama_db = _nama_database()

    # 1) Pastikan database-nya ada (connect tanpa memilih database dulu).
    conn = pymysql.connect(**_config())
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{nama_db}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
            )
    finally:
        conn.close()

    # 2) Buat tabel-tabel yang dibutuhkan.
    conn = get_connection()
    try:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(20) NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY uniq_username (username)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)
            # Catatan: kolom username memakai collation *_general_ci (case-
            # insensitive) supaya "Budi" dan "budi" dianggap username yang
            # sama, sekaligus tetap menyimpan huruf besar/kecil aslinya
            # untuk ditampilkan di UI.

            cur.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    song_key VARCHAR(255) NOT NULL,
                    status ENUM('suka', 'skip') NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY uniq_user_song (user_id, song_key),
                    CONSTRAINT fk_feedback_user FOREIGN KEY (user_id)
                        REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS playlist (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    song_key VARCHAR(255) NOT NULL,
                    judul VARCHAR(255) NOT NULL,
                    artis VARCHAR(255) NOT NULL,
                    genre VARCHAR(100),
                    bahasa VARCHAR(50),
                    video_url VARCHAR(500),
                    video_thumbnail VARCHAR(500),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY uniq_user_song (user_id, song_key),
                    CONSTRAINT fk_playlist_user FOREIGN KEY (user_id)
                        REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
    finally:
        conn.close()
