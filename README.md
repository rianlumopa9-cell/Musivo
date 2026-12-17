# 🎵 Musivo
### Discover Music, Match Your Mood.

Musivo adalah aplikasi rekomendasi musik berbasis web yang membantu pengguna menemukan lagu berdasarkan suasana hati (*mood*) dan aktivitas melalui metode **Rule-Based**.

Aplikasi ini menggunakan sistem pencocokan kata kunci dan pemberian skor untuk menghasilkan rekomendasi lagu yang sesuai dengan preferensi pengguna.

## ✨ Fitur Utama

- **Music Recommendation** – Rekomendasi lagu berdasarkan mood dan aktivitas.
- **Chat Recommendation** – Mencari lagu melalui percakapan dengan sistem.
- **Smart Mood Detection** – Mendeteksi suasana hati dan aktivitas dari teks pengguna.
- **Music Search** – Mencari lagu melalui YouTube.
- **Filter Recommendation** – Memilih lagu berdasarkan mood, genre, aktivitas, dan bahasa.
- **User Authentication** – Registrasi dan login pengguna.
- **Personal Playlist** – Menyimpan lagu favorit ke playlist akun.
- **Music Feedback** – Memberikan penilaian suka atau skip pada lagu.
- **Voice Input** – Memasukkan permintaan rekomendasi menggunakan suara.

## 🛠️ Teknologi

- Python
- Flask
- HTML, CSS, JavaScript
- MySQL / MariaDB
- YouTube Data API v3
- Web Speech API

## 📁 Struktur Project

```text
Musivo/
├── app.py
├── db.py
├── users.py
├── rules.py
├── songs.py
├── youtube.py
├── akurasi.py
├── schema.sql
├── requirements.txt
├── .env.example
├── .gitignore
├── templates/
│   ├── auth.html
│   └── index.html
└── static/
    ├── gambar.jpg
    ├── script.js
    └── style.css
```

## 🚀 Instalasi dan Menjalankan

### 1. Clone Repository

```bash
git clone https://github.com/rianlumopa9-cell/Musivo.git
cd Musivo
```

### 2. Buat Virtual Environment

```bash
python -m venv venv
```

Aktifkan:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Konfigurasi Environment

Salin `.env.example` menjadi `.env`, kemudian isi konfigurasi berikut:

```env
YOUTUBE_API_KEY=api_key_kamu
FLASK_SECRET_KEY=kunci_rahasia_kamu

MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DATABASE=rekomendasi_musik
```

### 5. Jalankan MySQL

Pastikan server MySQL/MariaDB sudah aktif.

### 6. Jalankan Aplikasi

```bash
python app.py
```

Buka browser dan akses:

```text
http://127.0.0.1:5000
```

## 🔐 Keamanan

- API Key dan konfigurasi rahasia disimpan dalam file `.env`.
- File `.env` tidak disertakan dalam repository.
- Password pengguna disimpan dalam bentuk hash.
- Data akun, feedback, dan playlist disimpan menggunakan MySQL.

## 👨‍💻 Developer

**Rian Febriano Lumopa**
**Muhamad Zibran Sabili**
**Elang Samudra**

GitHub: [rianlumopa9-cell](https://github.com/rianlumopa9-cell)

---

*Musivo — Discover Music, Match Your Mood.*
