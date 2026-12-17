# Chat Bot Rekomendasi Musik dengan Metode Rule Based

Chatbot sederhana yang mendeteksi *mood* dan *aktivitas* dari kalimat yang diketik user
(dengan pencocokan kata kunci / rule-based), lalu memberi skor pada database lagu lokal
untuk menentukan rekomendasi. Kalau tidak ada lagu lokal yang cocok, sistem jatuh ke
pencarian umum di YouTube.

## Cara kerja metode rule-based

1. **Deteksi** — `rules.py` menyimpan daftar kata kunci untuk tiap mood
   (`senang`, `sedih`, `galau`, `semangat`, `santai`) dan aktivitas
   (`belajar`, `lari`, `olahraga`, `tidur`, `berkendara`, `santai`).
   Kalimat user dicek terhadap daftar ini (`deteksi_rule`).
2. **Skoring** — `rekomendasi_lagu()` memberi +1 skor untuk tiap kriteria
   (mood, genre, aktivitas, bahasa) yang cocok antara permintaan dan setiap
   lagu di `songs.py`. Lagu dengan skor tertinggi ditampilkan lebih dulu — itulah "rule based"-nya.
3. **Pemutaran** — untuk lagu hasil rule-based, sistem mencari satu video YouTube
   yang sesuai (`youtube.py`) supaya bisa langsung diputar.

## Struktur proyek

```
app.py          -> route Flask (/, /chat, /recommend, /search-song, /filters)
rules.py        -> mesin rule-based (deteksi kata kunci + skoring)
songs.py        -> database lagu lokal
youtube.py      -> pemanggilan YouTube Data API v3
templates/      -> index.html (UI: tab Chat, Filter Rekomendasi, Cari Lagu)
static/         -> style.css, script.js
```

## Menjalankan

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000`.

`.env` sudah berisi `YOUTUBE_API_KEY` bawaan supaya langsung bisa dicoba. Tanpa key
yang valid, chatbot tetap jalan (rekomendasi lokal tetap muncul), hanya tombol
"▶ Putar" akan berubah jadi tautan pencarian YouTube manual.

## Apa yang diperbaiki dari versi sebelumnya

- **Bug utama**: `rules.py` lama mendeteksi mood dalam bahasa Inggris
  (`happiness`, `sadness`, dst) sedangkan `songs.py` memakai bahasa Indonesia
  (`senang`, `sedih`, dst) — jadi hasil deteksi hampir tidak pernah cocok dengan
  database lagu. Sekarang keduanya konsisten memakai label Indonesia yang sama.
- **Fitur inti yang belum terpakai**: endpoint `/chat` sebelumnya langsung
  mencari ke YouTube dengan query generik dan **tidak pernah memanggil**
  `rekomendasi_lagu()` — padahal itu adalah inti "metode rule based" yang
  disebut di judul. Sekarang `/chat` memakai database lokal dulu, baru jatuh
  ke pencarian umum kalau tidak ada yang cocok.
- Endpoint `/recommend` (filter manual) dan `/search-song` (cari judul lagu)
  sudah ada di backend tapi belum punya tampilan — sekarang ditambahkan sebagai
  tab "Filter Rekomendasi" dan "Cari Lagu".
- Bug tampilan: error dari `/chat` yang bersarang di `hasil.error` tidak pernah
  tertangkap oleh frontend lama; sekarang ditangani di `app.py`.
- Database lagu diperluas dari 8 ke 26 judul agar tiap kombinasi mood × aktivitas
  punya kecocokan.
- `script.js` lama menyisipkan data dari API langsung lewat `innerHTML` (judul
  video dari YouTube ikut dirender sebagai HTML mentah) — sekarang kartu lagu
  dibangun lewat `textContent`/DOM API agar aman dari karakter HTML tak terduga.
- `app.run(debug=True)` di-hardcode; sekarang dibaca dari `FLASK_DEBUG` di `.env`
  (matikan sebelum deploy ke publik).
- Menambahkan `requirements.txt`, `.gitignore`, dan `.env.example` — sebelumnya
  API key hanya ada di satu `.env` yang gampang ikut ter-share.
- Desain ulang tampilan (tema gelap indigo + aksen amber/teal, font Sora/Manrope)
  dan judul halaman diganti sesuai permintaan.

## Fitur login

Ditambahkan login sederhana berbasis username & password:

- **Penyimpanan akun** ada di `users.py` → file lokal `users.json` (dibuat
  otomatis saat ada yang daftar). **Password tidak pernah disimpan dalam
  bentuk asli** — selalu di-hash pakai `werkzeug.security` (sudah ikut
  terpasang bareng Flask, tidak perlu install apa pun lagi).
- Halaman `/register` untuk daftar (username 3-20 karakter huruf/angka/underscore,
  password minimal 6 karakter) dan `/login` untuk masuk. `/logout` untuk keluar.
- Semua halaman & endpoint utama (`/`, `/chat`, `/recommend`, `/search-song`,
  `/feedback`, `/filters`) sekarang **wajib login**. Kalau belum login:
  halaman biasa akan redirect ke `/login`, endpoint API (dipanggil lewat
  fetch) akan balas `401 Unauthorized`.
- **Feedback suka/skip kini melekat ke akun**, bukan lagi ke cookie browser
  saja — jadi tetap konsisten walau login dari device/browser lain, dan
  tidak bocor ke user lain (sudah diuji: dua akun berbeda punya rekomendasi
  yang independen).
- `users.json` sudah dimasukkan ke `.gitignore` supaya data akun (meski
  password-nya sudah di-hash) tidak ikut ter-commit ke Git.

**Batasan yang perlu diketahui** (wajar untuk skala kecil/tugas, tapi catat
kalau mau dipakai serius):
- `users.json` adalah file JSON biasa, bukan database — kalau banyak orang
  daftar/login bersamaan dalam skala besar, ini bisa jadi bottleneck
  (walau sudah dikasih lock sederhana supaya tidak corrupt). Untuk skala
  lebih besar, ganti ke SQLite/PostgreSQL.
- Tidak ada rate limiting di `/login` — kalau ingin lebih aman dari
  percobaan brute-force, tambahkan `flask-limiter`.
- Tidak ada fitur lupa password / reset password (butuh integrasi email).
- Playlist (fitur sebelumnya) masih tersimpan di `localStorage` browser,
  BUKAN per akun — kalau mau playlist ikut akun juga, itu perlu dipindah
  ke `users.json` (atau database) seperti feedback suka/skip.

## Login sekarang pakai database MySQL (bukan file JSON lagi)

Sebelumnya akun/feedback/playlist disimpan di file `users.json` lokal.
Sekarang semuanya dipindah ke database **MySQL/MariaDB**, lewat modul baru
`db.py` (koneksi + pembuatan tabel) dan `users.py` yang ditulis ulang total
(query SQL, bukan baca-tulis file lagi).

### Cara setup

1. **Siapkan server MySQL/MariaDB.** Kalau belum punya, paling gampang pakai
   salah satu dari ini (pilih satu):
   - **XAMPP** (Windows/Mac, ada MySQL + phpMyAdmin sekalian): https://www.apachefriends.org
   - **Laragon** (Windows, ringan): https://laragon.org
   - Install **MySQL Community Server** langsung: https://dev.mysql.com/downloads/mysql/
   - Sudah punya MySQL/MariaDB jalan di komputer/servermu? Pakai itu saja.

2. **Isi kredensial di `.env`** (contoh ada di `.env.example`):
   ```
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=isi_password_mysql_kamu
   MYSQL_DATABASE=rekomendasi_musik
   ```
   Kalau pakai XAMPP/Laragon default, biasanya `MYSQL_USER=root` dengan
   `MYSQL_PASSWORD` kosong (`MYSQL_PASSWORD=`).

3. **Install dependency baru** (driver MySQL untuk Python):
   ```
   pip install -r requirements.txt
   ```
   (menambahkan `PyMySQL`, driver MySQL murni-Python — tidak perlu
   compile apa pun).

4. **Jalankan seperti biasa**: `python app.py`. Database `rekomendasi_musik`
   dan tabel `users`, `feedback`, `playlist` akan **dibuat otomatis** saat
   pertama kali start (asal user MySQL yang dipakai punya izin CREATE
   DATABASE/CREATE TABLE — user `root` biasanya sudah punya izin penuh).

   Kalau user MySQL-mu tidak diberi izin CREATE DATABASE (mis. di hosting
   shared), buat tabelnya manual lewat `schema.sql` (import lewat
   phpMyAdmin/HeidiSQL/CLI), lalu isi `MYSQL_DATABASE` dengan nama database
   yang sudah kamu buat.

### Yang berubah secara teknis

- `db.py` — koneksi ke MySQL (`get_connection()`) dan pembuatan skema
  (`init_db()`, dipanggil otomatis tiap `app.py` start).
- `users.py` — semua fungsi (`create_user`, `verify_user`, `get_feedback`,
  `set_feedback`, `get_playlist`, `toggle_playlist`, dst) sekarang
  menjalankan query SQL ke MySQL, bukan baca-tulis `users.json`.
- 3 tabel: `users` (akun), `feedback` (suka/skip per user+lagu, dengan
  foreign key ke `users` dan `ON DELETE CASCADE` — hapus akun otomatis
  ikut hapus feedback & playlist-nya), `playlist` (lagu tersimpan per user).
- Username disimpan dengan collation **case-insensitive**
  (`utf8mb4_general_ci`) supaya `"Budi"` dan `"budi"` dianggap akun yang
  sama (mencegah duplikat), tapi bentuk asli hurufnya tetap ditampilkan.
- `users.json` **tidak dipakai lagi** dan sudah bukan bagian dari proyek.
  Kalau kamu masih punya akun lama di `users.json` dari versi sebelumnya,
  itu tidak akan otomatis pindah — user-nya perlu daftar ulang.

## Fitur input suara 🎤

Tab **Chat** sekarang punya tombol mikrofon (🎤) di sebelah kotak pesan,
pakai **Web Speech API** bawaan browser (bukan API berbayar, tidak kirim
audio ke server manapun selain layanan speech-to-text bawaan browser itu
sendiri):

- Klik 🎤 → browser minta izin mikrofon (sekali saja) → bicara dalam
  Bahasa Indonesia → begitu selesai bicara, teksnya otomatis diisi ke kotak
  pesan dan langsung dikirim (sama seperti mengetik lalu klik "Kirim").
- Klik lagi saat merekam (tombol jadi 🔴 berdenyut) untuk berhenti manual.
- **Dukungan browser**: paling stabil di **Google Chrome** (desktop &
  Android) dan Edge. Firefox/Safari dukungannya terbatas atau belum ada —
  tombol akan otomatis nonaktif dengan tooltip penjelasan kalau browser
  tidak mendukung.
- Butuh koneksi internet (mesin speech-to-text-nya jalan di server Google,
  bukan lokal) dan akses HTTPS atau `localhost` (browser modern menolak
  akses mikrofon di halaman HTTP biasa selain localhost).

## Playlist sekarang ikut akun

Playlist yang sebelumnya di `localStorage` browser sekarang dipindah ke
`users.json` juga (seperti feedback suka/skip), lewat endpoint baru:

- `GET /playlist` — daftar lagu tersimpan milik user yang sedang login.
- `POST /playlist` — tambah/hapus (toggle) sebuah lagu dari playlist.
  Body: `{judul, artis, genre?, bahasa?, video?}`.

Konsekuensinya: playlist sekarang **ikut ke mana pun kamu login** (device
lain, browser lain), bukan cuma nempel di satu browser seperti sebelumnya.
Setiap hasil dari `/chat`, `/recommend`, dan `/search-song` juga sekarang
disisipi field `tersimpan` (true/false) supaya tombol 💾 di frontend tahu
status awalnya tanpa perlu request tambahan.

## Pembaruan terbaru

- **Deteksi mood/aktivitas ganda** — `deteksi_rule()` tidak lagi berhenti di
  kata kunci pertama yang cocok. Kalau satu kalimat mengandung sinyal lebih
  dari satu mood atau aktivitas (mis. *"aku sedih tapi harus tetap semangat
  lari"*), semua kandidat dikumpulkan dan yang paling relevan (skor
  kemunculan kata kunci tertinggi) dipakai untuk mencari rekomendasi. Sisanya
  dilaporkan lewat `mood_terdeteksi` / `aktivitas_terdeteksi` (backend) dan
  ditampilkan sebagai baris "Terdeteksi juga: ..." di tab Chat.
- **Toleransi typo ringan** — kata seperti `"sedihh"`, `"semangatt"` tetap
  dikenali sebagai `sedih`/`semangat` lewat pencocokan awalan kata (prefix),
  bukan kemiripan string umum, supaya tidak salah menganggap kata lain yang
  beda makna tapi mirip ejaan (mis. `"senang"` vs `"tenang"`) sebagai typo.
- **Kata negasi** — `"nggak semangat"`, `"kurang santai"`, dst tidak lagi
  terbaca sebagai mood yang bersangkutan; kata negasi dalam 3 kata sebelum
  sebuah keyword akan membatalkan kecocokan itu.
- **Feedback suka/skip** — tiap kartu lagu punya tombol 👍 **Suka** / 👎
  **Skip**. Feedback disimpan di *session* Flask (cookie per-pengunjung,
  tanpa database): lagu yang di-skip tidak akan direkomendasikan lagi
  (endpoint `/chat` & `/recommend`), lagu yang disukai mendapat tambahan
  skor supaya lebih diprioritaskan lain kali. Klik aksi yang sama dua kali
  untuk membatalkannya. Endpoint baru: `POST /feedback` dan `GET /feedback`.
- **Playlist** — tombol 💾 **Simpan** pada tiap kartu lagu menyimpan lagu ke
  `localStorage` browser (tab baru "📁 Playlist"), murni di sisi klien tanpa
  perlu backend/database tambahan.

Catatan: `app.secret_key` sekarang wajib ada supaya session feedback bisa
ditandatangani. Kalau `FLASK_SECRET_KEY` tidak diisi di `.env`, aplikasi akan
membuat kunci acak setiap kali server start (artinya feedback tersimpan akan
"hilang" — reset ke kosong — tiap restart server). Untuk deployment yang
lebih permanen, isi `FLASK_SECRET_KEY` di `.env` dengan nilai acak yang
tetap (mis. hasil `python -c "import secrets; print(secrets.token_hex(32))"`).

## Catatan keamanan

File `.env` yang kamu unggah berisi API key YouTube dalam bentuk plain text.
Karena sudah pernah terkirim/tersebar, sebaiknya **rotate (buat ulang) key
tersebut** di Google Cloud Console dan pastikan `.env` tidak pernah ikut ter-commit
ke Git (sudah ditangani lewat `.gitignore` di atas).
