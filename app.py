import os
import secrets
from functools import wraps

from flask import Flask, render_template, request, jsonify, session, redirect, url_for

from rules import (
    deteksi_rule,
    buat_query,
    rekomendasi_lagu,
    nama_mood,
    nama_aktivitas,
    feedback_key,
    MOOD_RULES,
    AKTIVITAS_RULES
)

from songs import songs
from youtube import cari_lagu_youtube, cari_video_untuk_lagu
from db import init_db
from users import (
    create_user,
    verify_user,
    display_name,
    get_feedback,
    set_feedback,
    get_playlist,
    get_playlist_keys,
    toggle_playlist
)


app = Flask(__name__)

# Dipakai Flask untuk menandatangani cookie session (tempat status
# login & feedback disimpan). Isi FLASK_SECRET_KEY di .env untuk
# deployment supaya sesi login tidak hilang tiap kali server di-restart.
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)

# Siapkan database & tabel (users, feedback, playlist) kalau belum ada.
# Kalau MySQL belum jalan / kredensialnya salah, aplikasi berhenti di
# sini dengan pesan yang jelas, bukan error samar belakangan.
try:
    init_db()
except Exception as exc:
    raise SystemExit(
        "❌ Gagal terhubung/menyiapkan database MySQL.\n"
        f"   Detail: {exc}\n"
        "   Cek apakah MySQL/MariaDB sudah jalan dan kredensial di .env sudah benar\n"
        "   (MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE)."
    )


# =========================================================
# AUTENTIKASI
# =========================================================

def login_required_page(view):
    """Untuk halaman biasa: kalau belum login, redirect ke /login."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("username"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapper


def login_required_api(view):
    """Untuk endpoint yang dipanggil lewat fetch/AJAX: kalau belum
    login, balas JSON 401 (bukan redirect, karena bukan halaman)."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("username"):
            return jsonify({"error": "Silakan login dulu."}), 401
        return view(*args, **kwargs)

    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("username"):
        return redirect(url_for("home"))

    if request.method == "GET":
        return render_template("auth.html", mode="login")

    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""

    if not verify_user(username, password):
        return render_template(
            "auth.html", mode="login", username=username,
            error="Username atau password salah."
        )

    session["username"] = username.lower()
    return redirect(request.args.get("next") or url_for("home"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("username"):
        return redirect(url_for("home"))

    if request.method == "GET":
        return render_template("auth.html", mode="register")

    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    password_confirm = request.form.get("password_confirm") or ""

    if password != password_confirm:
        return render_template(
            "auth.html", mode="register", username=username,
            error="Password dan ulangi password tidak sama."
        )

    berhasil, pesan_error = create_user(username, password)

    if not berhasil:
        return render_template(
            "auth.html", mode="register", username=username,
            error=pesan_error
        )

    # Langsung login-kan user setelah daftar.
    session["username"] = username.lower()
    return redirect(url_for("home"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def _feedback_user():
    """Ambil dict feedback (suka/skip) milik user yang sedang login."""
    return get_feedback(session.get("username"))


def _playlist_keys_user():
    """Ambil set kunci lagu di playlist user yang sedang login (untuk flag tersimpan)."""
    return get_playlist_keys(session.get("username"))


# =========================================================
# HALAMAN UTAMA
# =========================================================

@app.route("/")
@login_required_page
def home():
    return render_template("index.html", username=display_name(session.get("username")))


# =========================================================
# CHAT
# =========================================================

@app.route("/chat", methods=["POST"])
@login_required_api
def chat():

    data = request.get_json(silent=True) or {}

    pesan = data.get("message", "").strip()

    if not pesan:
        return jsonify({
            "error": "Pesan belum diberikan."
        }), 400

    # =========================
    # 1) DETEKSI MOOD + AKTIVITAS (rule-based / keyword matching)
    #    Bisa mendeteksi lebih dari satu mood/aktivitas sekaligus;
    #    yang paling relevan (skor tertinggi) dipakai untuk mencari
    #    rekomendasi, sisanya dilaporkan lewat mood_lain/aktivitas_lain.
    # =========================

    deteksi = deteksi_rule(pesan)

    mood = deteksi["mood"]
    aktivitas = deteksi["aktivitas"]

    mood_lain = [
        nama_mood(m) for m in deteksi["mood_terdeteksi"] if m != mood
    ]
    aktivitas_lain = [
        nama_aktivitas(a) for a in deteksi["aktivitas_terdeteksi"] if a != aktivitas
    ]

    if not mood and not aktivitas:
        return jsonify({
            "deteksi": deteksi,
            "metode": "tidak_terdeteksi",
            "query": None,
            "lagu": []
        })

    # =========================
    # 2) COCOKKAN DENGAN DATABASE LOKAL (inti metode rule-based)
    #    feedback suka/skip milik user (disimpan per akun) dipakai
    #    untuk menaikkan skor lagu yang disukai & menyembunyikan
    #    lagu yang di-skip.
    # =========================

    rekomendasi = rekomendasi_lagu(
        mood=mood or "",
        aktivitas=aktivitas or "",
        feedback=_feedback_user()
    )

    lagu_hasil = []
    playlist_keys = _playlist_keys_user()

    if rekomendasi:
        # Untuk tiap lagu yang lolos rule-based, cari 1 video
        # YouTube yang sesuai supaya bisa langsung diputar.
        for lagu in rekomendasi:
            video = cari_video_untuk_lagu(lagu["judul"], lagu["artis"])
            lagu_hasil.append({
                **lagu,
                "video": video,
                "tersimpan": feedback_key(lagu["judul"], lagu["artis"]) in playlist_keys
            })

        metode = "rule_based_lokal"
        query = None

    else:
        # =========================
        # 3) FALLBACK: tidak ada lagu lokal yang cocok,
        #    cari langsung ke YouTube pakai query umum.
        # =========================

        query = buat_query(mood, aktivitas)
        hasil_youtube = cari_lagu_youtube(query)

        if isinstance(hasil_youtube, dict) and hasil_youtube.get("error"):
            return jsonify({
                "deteksi": deteksi,
                "mood_label": nama_mood(mood) if mood else None,
                "aktivitas_label": nama_aktivitas(aktivitas) if aktivitas else None,
                "mood_lain": mood_lain,
                "aktivitas_lain": aktivitas_lain,
                "metode": "pencarian_umum",
                "query": query,
                "lagu": [],
                "error": hasil_youtube["error"]
            })

        feedback_user = _feedback_user()

        for video in hasil_youtube:
            lagu_hasil.append({
                "judul": video["judul"],
                "artis": video["channel"],
                "genre": None,
                "mood": mood,
                "aktivitas": aktivitas,
                "bahasa": None,
                "skor": None,
                "feedback": feedback_user.get(
                    feedback_key(video["judul"], video["channel"])
                ),
                "tersimpan": feedback_key(video["judul"], video["channel"]) in playlist_keys,
                "video": video
            })

        metode = "pencarian_umum"

    return jsonify({
        "deteksi": deteksi,
        "mood_label": nama_mood(mood) if mood else None,
        "aktivitas_label": nama_aktivitas(aktivitas) if aktivitas else None,
        "mood_lain": mood_lain,
        "aktivitas_lain": aktivitas_lain,
        "metode": metode,
        "query": query,
        "lagu": lagu_hasil
    })


@app.route("/recommend", methods=["POST"])
@login_required_api
def recommend():

    data = request.get_json(silent=True) or {}

    mood = data.get("mood", "")
    genre = data.get("genre", "")
    aktivitas = data.get("aktivitas", "")
    bahasa = data.get("bahasa", "")

    hasil = rekomendasi_lagu(mood, genre, aktivitas, bahasa, feedback=_feedback_user())

    playlist_keys = _playlist_keys_user()
    for lagu in hasil:
        lagu["tersimpan"] = feedback_key(lagu["judul"], lagu["artis"]) in playlist_keys

    return jsonify(hasil)


@app.route("/search-song", methods=["POST"])
@login_required_api
def search_song():

    data = request.get_json(silent=True) or {}

    query = data.get("query", "").strip()

    if not query:
        return jsonify({
            "error": "Judul lagu belum diberikan."
        }), 400

    hasil = cari_lagu_youtube(query)

    if isinstance(hasil, dict) and hasil.get("error"):
        return jsonify(hasil), 502

    playlist_keys = _playlist_keys_user()
    for video in hasil:
        video["tersimpan"] = feedback_key(video["judul"], video["channel"]) in playlist_keys

    return jsonify(hasil)


@app.route("/feedback", methods=["POST"])
@login_required_api
def kirim_feedback():
    """
    Simpan feedback suka/skip untuk sebuah lagu ke akun user yang
    sedang login. Klik aksi yang sama dua kali akan membatalkan
    feedback tersebut (toggle).
    """

    data = request.get_json(silent=True) or {}

    judul = (data.get("judul") or "").strip()
    artis = (data.get("artis") or "").strip()
    aksi = (data.get("aksi") or "").strip().lower()

    if not judul or not artis:
        return jsonify({"error": "judul dan artis wajib diisi."}), 400

    if aksi not in ("suka", "skip"):
        return jsonify({"error": "aksi harus 'suka' atau 'skip'."}), 400

    key = feedback_key(judul, artis)
    status = set_feedback(session.get("username"), key, aksi)

    return jsonify({"judul": judul, "artis": artis, "feedback": status})


@app.route("/feedback", methods=["GET"])
@login_required_api
def lihat_feedback():
    """Kembalikan seluruh feedback milik user yang sedang login."""
    return jsonify(_feedback_user())


@app.route("/playlist", methods=["GET"])
@login_required_api
def lihat_playlist():
    """Kembalikan seluruh isi playlist milik user yang sedang login."""
    return jsonify(get_playlist(session.get("username")))


@app.route("/playlist", methods=["POST"])
@login_required_api
def simpan_playlist():
    """
    Tambah/hapus (toggle) sebuah lagu dari playlist user yang sedang
    login. Body: {judul, artis, genre?, bahasa?, video?}. Data lagu
    disimpan apa adanya supaya playlist bisa ditampilkan lagi tanpa
    perlu request ulang ke YouTube.
    """

    data = request.get_json(silent=True) or {}

    judul = (data.get("judul") or "").strip()
    artis = (data.get("artis") or "").strip()

    if not judul or not artis:
        return jsonify({"error": "judul dan artis wajib diisi."}), 400

    song_data = {
        "judul": judul,
        "artis": artis,
        "genre": data.get("genre"),
        "bahasa": data.get("bahasa"),
        "video": data.get("video")
    }

    key = feedback_key(judul, artis)
    tersimpan = toggle_playlist(session.get("username"), key, song_data)

    return jsonify({"judul": judul, "artis": artis, "tersimpan": tersimpan})


@app.route("/filters", methods=["GET"])
@login_required_api
def filters():
    """
    Daftar opsi mood/aktivitas/genre/bahasa untuk mengisi
    dropdown filter di frontend, diambil langsung dari rules.py
    (mood & aktivitas) dan songs.py (genre & bahasa) supaya
    selalu sinkron dengan data aslinya.
    """

    return jsonify({
        "mood": [
            {"value": key, "label": nama_mood(key)}
            for key in MOOD_RULES
        ],
        "aktivitas": [
            {"value": key, "label": nama_aktivitas(key)}
            for key in AKTIVITAS_RULES
        ],
        "genre": sorted({lagu["genre"] for lagu in songs}),
        "bahasa": sorted({lagu["bahasa"] for lagu in songs})
    })


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug_mode)
