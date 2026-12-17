# =========================================================
# USERS.PY
# Penyimpanan akun, feedback (suka/skip), dan playlist --
# sekarang disimpan di database MySQL/MariaDB (lewat db.py),
# BUKAN lagi di file JSON lokal.
#
# Password TIDAK PERNAH disimpan dalam bentuk asli -- selalu
# di-hash pakai fungsi bawaan Werkzeug (dependency Flask, jadi
# tidak perlu install apa-apa lagi selain driver MySQL-nya).
# =========================================================

import re

from werkzeug.security import generate_password_hash, check_password_hash

from db import get_connection


def username_valid(username):
    """Username: 3-20 karakter, huruf/angka/underscore saja."""
    return bool(re.fullmatch(r"[a-zA-Z0-9_]{3,20}", username or ""))


def password_valid(password):
    """Password minimal 6 karakter. Silakan diperketat kalau perlu."""
    return bool(password) and len(password) >= 6


def _cari_user(cur, username):
    """
    Ambil baris user berdasarkan username. Kolom username memakai
    collation case-insensitive (lihat db.py) jadi "Budi" dan "budi"
    otomatis dianggap sama tanpa perlu lower() manual di query.
    """

    cur.execute(
        "SELECT id, username, password_hash FROM users WHERE username = %s",
        (username,)
    )
    return cur.fetchone()


def user_exists(username):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            return _cari_user(cur, username) is not None
    finally:
        conn.close()


def create_user(username, password):
    """
    Daftarkan user baru. Mengembalikan (True, None) kalau berhasil,
    atau (False, "pesan error") kalau gagal.
    """

    if not username_valid(username):
        return False, "Username harus 3-20 karakter, hanya huruf/angka/underscore."

    if not password_valid(password):
        return False, "Password minimal 6 karakter."

    conn = get_connection()
    try:
        with conn.cursor() as cur:

            if _cari_user(cur, username):
                return False, "Username sudah dipakai, coba yang lain."

            cur.execute(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                (username, generate_password_hash(password))
            )

        return True, None
    finally:
        conn.close()


def verify_user(username, password):
    """Cek kombinasi username+password. True kalau cocok."""

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user = _cari_user(cur, username)
    finally:
        conn.close()

    if not user:
        return False

    return check_password_hash(user["password_hash"], password or "")


def display_name(username):
    """Ambil bentuk asli username (huruf besar/kecil) untuk ditampilkan di UI."""

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user = _cari_user(cur, username)
    finally:
        conn.close()

    return user["username"] if user else username


def _user_id(cur, username):
    user = _cari_user(cur, username)
    return user["id"] if user else None


def get_feedback(username):
    """Ambil dict feedback {song_key: 'suka'/'skip'} milik seorang user."""

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user_id = _user_id(cur, username)
            if not user_id:
                return {}

            cur.execute(
                "SELECT song_key, status FROM feedback WHERE user_id = %s",
                (user_id,)
            )
            return {row["song_key"]: row["status"] for row in cur.fetchall()}
    finally:
        conn.close()


def set_feedback(username, key, aksi):
    """
    Set/toggle feedback untuk sebuah lagu (key = feedback_key(judul, artis)).
    Klik aksi yang sama dua kali akan membatalkannya (dihapus).
    Mengembalikan status baru ("suka"/"skip"/None).
    """

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user_id = _user_id(cur, username)
            if not user_id:
                return None

            cur.execute(
                "SELECT status FROM feedback WHERE user_id = %s AND song_key = %s",
                (user_id, key)
            )
            existing = cur.fetchone()

            if existing and existing["status"] == aksi:
                cur.execute(
                    "DELETE FROM feedback WHERE user_id = %s AND song_key = %s",
                    (user_id, key)
                )
                return None

            cur.execute("""
                INSERT INTO feedback (user_id, song_key, status)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE status = VALUES(status)
            """, (user_id, key, aksi))

            return aksi
    finally:
        conn.close()


def get_playlist(username):
    """
    Ambil daftar lagu di playlist seorang user (urutan sesuai kapan
    disimpan). Tiap item disisipi "tersimpan": True supaya bisa
    langsung dipakai render kartu lagu di frontend.
    """

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user_id = _user_id(cur, username)
            if not user_id:
                return []

            cur.execute("""
                SELECT judul, artis, genre, bahasa, video_url, video_thumbnail
                FROM playlist
                WHERE user_id = %s
                ORDER BY created_at ASC
            """, (user_id,))

            hasil = []
            for row in cur.fetchall():
                video = None
                if row["video_url"]:
                    video = {"url": row["video_url"], "thumbnail": row["video_thumbnail"] or ""}

                hasil.append({
                    "judul": row["judul"],
                    "artis": row["artis"],
                    "genre": row["genre"],
                    "bahasa": row["bahasa"],
                    "video": video,
                    "tersimpan": True
                })

            return hasil
    finally:
        conn.close()


def get_playlist_keys(username):
    """Ambil set kunci lagu yang ada di playlist user, untuk cek cepat (flag 'tersimpan')."""

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user_id = _user_id(cur, username)
            if not user_id:
                return set()

            cur.execute("SELECT song_key FROM playlist WHERE user_id = %s", (user_id,))
            return {row["song_key"] for row in cur.fetchall()}
    finally:
        conn.close()


def toggle_playlist(username, key, song_data):
    """
    Tambah/hapus sebuah lagu dari playlist user (toggle).
    "song_data" adalah dict {judul, artis, genre, bahasa, video}.

    Mengembalikan True kalau sekarang TERSIMPAN, False kalau baru saja
    DIHAPUS dari playlist.
    """

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            user_id = _user_id(cur, username)
            if not user_id:
                return False

            cur.execute(
                "SELECT id FROM playlist WHERE user_id = %s AND song_key = %s",
                (user_id, key)
            )

            if cur.fetchone():
                cur.execute(
                    "DELETE FROM playlist WHERE user_id = %s AND song_key = %s",
                    (user_id, key)
                )
                return False

            video = song_data.get("video") or {}

            cur.execute("""
                INSERT INTO playlist
                    (user_id, song_key, judul, artis, genre, bahasa, video_url, video_thumbnail)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id, key,
                song_data.get("judul"), song_data.get("artis"),
                song_data.get("genre"), song_data.get("bahasa"),
                video.get("url"), video.get("thumbnail")
            ))

            return True
    finally:
        conn.close()
