# =========================================================
# SONGS.PY
# Database lagu lokal untuk mesin rekomendasi rule-based.
#
# Nilai "mood" & "aktivitas" harus sama persis dengan label
# baku di rules.py (MOOD_RULES / AKTIVITAS_RULES), supaya
# proses pencocokan skor berjalan.
# =========================================================

songs = [
    # ---------- SEDIH ----------
    {"judul": "Bertaut", "artis": "Nadin Amizah", "genre": "pop",
     "mood": "sedih", "aktivitas": "santai", "bahasa": "indonesia"},
    {"judul": "Secukupnya", "artis": "Hindia", "genre": "indie",
     "mood": "sedih", "aktivitas": "belajar", "bahasa": "indonesia"},
    {"judul": "Tak Ingin Usai", "artis": "Keisya Levronka", "genre": "pop",
     "mood": "sedih", "aktivitas": "tidur", "bahasa": "indonesia"},
    {"judul": "Fix You", "artis": "Coldplay", "genre": "alternative",
     "mood": "sedih", "aktivitas": "santai", "bahasa": "inggris"},
    {"judul": "Someone Like You", "artis": "Adele", "genre": "pop",
     "mood": "sedih", "aktivitas": "tidur", "bahasa": "inggris"},

    # ---------- GALAU ----------
    {"judul": "Sial", "artis": "Mahalini", "genre": "pop",
     "mood": "galau", "aktivitas": "santai", "bahasa": "indonesia"},
    {"judul": "Adu Rayu", "artis": "Yovie Widianto ft. Tulus & Raisa", "genre": "pop",
     "mood": "galau", "aktivitas": "berkendara", "bahasa": "indonesia"},
    {"judul": "Komang", "artis": "Raim Laode", "genre": "pop",
     "mood": "galau", "aktivitas": "berkendara", "bahasa": "indonesia"},
    {"judul": "The Night We Met", "artis": "Lord Huron", "genre": "indie",
     "mood": "galau", "aktivitas": "santai", "bahasa": "inggris"},
    {"judul": "Cardigan", "artis": "Taylor Swift", "genre": "indie",
     "mood": "galau", "aktivitas": "tidur", "bahasa": "inggris"},

    # ---------- SENANG ----------
    {"judul": "Until I Found You", "artis": "Stephen Sanchez", "genre": "pop",
     "mood": "senang", "aktivitas": "santai", "bahasa": "inggris"},
    {"judul": "Selamat Ulang Tahun", "artis": "Jamrud", "genre": "pop",
     "mood": "senang", "aktivitas": "santai", "bahasa": "indonesia"},
    {"judul": "Pesta", "artis": "Sheila On 7", "genre": "pop",
     "mood": "senang", "aktivitas": "berkendara", "bahasa": "indonesia"},
    {"judul": "Sunday Morning", "artis": "Maroon 5", "genre": "pop",
     "mood": "senang", "aktivitas": "santai", "bahasa": "inggris"},
    {"judul": "Walking On Sunshine", "artis": "Katrina & The Waves", "genre": "pop",
     "mood": "senang", "aktivitas": "berkendara", "bahasa": "inggris"},

    # ---------- SEMANGAT ----------
    {"judul": "Believer", "artis": "Imagine Dragons", "genre": "rock",
     "mood": "semangat", "aktivitas": "olahraga", "bahasa": "inggris"},
    {"judul": "Thunder", "artis": "Imagine Dragons", "genre": "rock",
     "mood": "semangat", "aktivitas": "olahraga", "bahasa": "inggris"},
    {"judul": "Eye Of The Tiger", "artis": "Survivor", "genre": "rock",
     "mood": "semangat", "aktivitas": "olahraga", "bahasa": "inggris"},
    {"judul": "Lose Yourself", "artis": "Eminem", "genre": "hip-hop",
     "mood": "semangat", "aktivitas": "lari", "bahasa": "inggris"},
    {"judul": "Laskar Pelangi", "artis": "Nidji", "genre": "pop",
     "mood": "semangat", "aktivitas": "belajar", "bahasa": "indonesia"},
    {"judul": "Pupus", "artis": "Dewa 19", "genre": "rock",
     "mood": "semangat", "aktivitas": "lari", "bahasa": "indonesia"},

    # ---------- SANTAI ----------
    {"judul": "Coffee", "artis": "beabadoobee", "genre": "lofi",
     "mood": "santai", "aktivitas": "belajar", "bahasa": "inggris"},
    {"judul": "Sweater Weather", "artis": "The Neighbourhood", "genre": "indie",
     "mood": "santai", "aktivitas": "berkendara", "bahasa": "inggris"},
    {"judul": "Weightless", "artis": "Marconi Union", "genre": "instrumental",
     "mood": "santai", "aktivitas": "tidur", "bahasa": "inggris"},
    {"judul": "Kupu-Kupu Kertas", "artis": "Sheila On 7", "genre": "pop",
     "mood": "santai", "aktivitas": "belajar", "bahasa": "indonesia"},
    {"judul": "Studying Lofi Beats", "artis": "Lofi Fruits Music", "genre": "lofi",
     "mood": "santai", "aktivitas": "belajar", "bahasa": "instrumental"},
    {"judul": "Malam Ini", "artis": "Yura Yunita", "genre": "jazz",
     "mood": "santai", "aktivitas": "tidur", "bahasa": "indonesia"},
]
