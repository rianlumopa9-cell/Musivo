# =========================================================
# RULES.PY
# Mesin rule-based: deteksi mood/aktivitas dari kalimat user
# (keyword matching) lalu mencocokkannya dengan database lagu
# menggunakan sistem skor.
#
# PENTING: nilai mood & aktivitas di sini SENGAJA memakai
# kata Indonesia yang SAMA PERSIS dengan field "mood" dan
# "aktivitas" di songs.py. Di versi sebelumnya, hasil deteksi
# memakai bahasa Inggris (happiness, sadness, dst) sedangkan
# database lagu memakai bahasa Indonesia (senang, sedih, dst),
# sehingga rekomendasi_lagu() nyaris tidak pernah menemukan
# kecocokan. Ini diperbaiki di sini.
#
# PEMBARUAN:
# - deteksi_rule() sekarang mengumpulkan SEMUA mood/aktivitas
#   yang cocok dalam satu kalimat (bukan berhenti di keyword
#   pertama), lalu memilih yang paling relevan berdasarkan
#   jumlah kata kunci yang cocok.
# - Toleransi typo ringan (mis. "sedihh", "semangatt") lewat
#   pencocokan mirip (fuzzy) per kata.
# - Kata negasi ("nggak", "tidak", "bukan", dst) di depan
#   sebuah keyword akan membatalkan kecocokan itu, supaya
#   "nggak semangat" tidak terbaca sebagai mood "semangat".
# - rekomendasi_lagu() sekarang bisa menerima feedback user
#   (suka/skip) untuk menaikkan skor lagu yang disukai dan
#   menyembunyikan lagu yang pernah di-skip.
# =========================================================

import re

from songs import songs


# Kata kunci -> mood baku (label yang dipakai di songs.py)
MOOD_RULES = {
    "senang": [
        "senang", "bahagia", "happy", "happiness",
        "gembira", "ceria", "riang", "seneng"
    ],
    "sedih": [
        "sedih", "sad", "nangis", "menangis",
        "terpuruk", "sedihh", "hampa"
    ],
    "galau": [
        "galau", "baper", "kecewa", "patah hati",
        "putus cinta", "move on", "mantan", "kangen"
    ],
    "semangat": [
        "semangat", "energik", "energy", "berenergi",
        "bergairah", "on fire", "hype"
    ],
    "santai": [
        "santai", "tenang", "relax", "relaxing",
        "rileks", "kalem", "woles", "chill"
    ],
}

# Kata kunci -> aktivitas baku (label yang dipakai di songs.py)
AKTIVITAS_RULES = {
    "belajar": [
        "belajar", "study", "mengerjakan tugas", "ngerjain tugas",
        "tugas", "kuliah", "ujian", "skripsi"
    ],
    "lari": [
        "lari", "jogging", "running", "lari pagi", "lari sore"
    ],
    "olahraga": [
        "olahraga", "gym", "workout", "fitness",
        "nge-gym", "ngegym", "angkat beban"
    ],
    "tidur": [
        "tidur", "mau tidur", "sebelum tidur", "istirahat malam", "ngantuk"
    ],
    "berkendara": [
        "nyetir", "menyetir", "berkendara", "perjalanan",
        "di jalan", "macet", "road trip"
    ],
    "santai": [
        "rebahan", "nongkrong", "leyeh-leyeh", "waktu luang", "mager"
    ],
}

# Label yang lebih enak dibaca untuk ditampilkan ke user
MOOD_LABELS = {
    "senang": "senang",
    "sedih": "sedih",
    "galau": "galau / baper",
    "semangat": "semangat",
    "santai": "santai",
}

AKTIVITAS_LABELS = {
    "belajar": "belajar",
    "lari": "lari",
    "olahraga": "olahraga",
    "tidur": "menjelang tidur",
    "berkendara": "berkendara",
    "santai": "santai",
}

# Kata yang membatalkan kecocokan sebuah keyword jika muncul
# tepat sebelumnya, mis. "nggak semangat", "kurang santai".
NEGATION_WORDS = {
    "tidak", "nggak", "enggak", "ga", "gak",
    "bukan", "kurang", "belum", "tak"
}

# Berapa kata sebelum keyword yang dicek untuk kata negasi.
NEGATION_WINDOW_WORDS = 3

# Panjang kata minimum yang boleh ditoleransi typo-nya (biar kata
# pendek seperti "aku", "mau" tidak salah kena fuzzy match).
FUZZY_MIN_LENGTH = 4

# Selisih panjang maksimum yang ditoleransi antara kata di kalimat
# user dan keyword aslinya (mis. "sedihh" vs "sedih" -> selisih 1).
FUZZY_MAX_DIFF = 2


def _mirip_typo(kata, keyword):
    """
    Anggap "kata" adalah typo ringan dari "keyword" HANYA kalau salah
    satu merupakan awalan (prefix) dari yang lain dengan selisih
    panjang kecil -- menangkap pola typo yang umum: huruf kurang/lebih
    di akhir kata (mis. "sedihh", "semangatt", "santaii").

    Sengaja TIDAK memakai kemiripan string umum (mis. difflib ratio)
    karena itu bisa salah menganggap kata lain yang beda makna tapi
    mirip ejaannya (mis. "senang" vs "tenang") sebagai typo satu sama
    lain, padahal keduanya kata sah dengan arti berbeda.
    """

    if kata == keyword:
        return True

    if abs(len(kata) - len(keyword)) > FUZZY_MAX_DIFF:
        return False

    return kata.startswith(keyword) or keyword.startswith(kata)


def _cari_kemunculan(pesan, keyword):
    """
    Cari semua posisi (index karakter) kemunculan sebuah keyword
    di dalam pesan.

    - Untuk keyword berupa frasa (mengandung spasi), tetap dicocokkan
      persis sebagai substring seperti sebelumnya.
    - Untuk keyword satu kata, kalau tidak ada exact match, dicoba
      juga pencocokan mirip (fuzzy) terhadap tiap kata di kalimat
      untuk menoleransi typo ringan (mis. "sedihh" -> "sedih").
    """

    posisi = []
    start = 0
    while True:
        idx = pesan.find(keyword, start)
        if idx == -1:
            break
        posisi.append(idx)
        start = idx + len(keyword)

    if posisi or " " in keyword:
        return posisi

    for match in re.finditer(r"[a-z]+", pesan):
        kata = match.group()
        if len(kata) < FUZZY_MIN_LENGTH:
            continue
        if _mirip_typo(kata, keyword):
            posisi.append(match.start())

    return posisi


def _dinegasikan(pesan, posisi_keyword):
    """
    Cek apakah ada kata negasi dalam beberapa kata terakhir
    sebelum posisi sebuah keyword yang cocok.
    """

    sebelum = pesan[:posisi_keyword]
    kata_sebelum = re.findall(r"[a-z]+", sebelum)[-NEGATION_WINDOW_WORDS:]
    return any(kata in NEGATION_WORDS for kata in kata_sebelum)


def _skor_rule(pesan, rule_dict):
    """
    Hitung skor tiap kategori (mood ATAU aktivitas) berdasarkan
    berapa banyak kata kunci valid (cocok & tidak dinegasikan)
    muncul di kalimat. Skor ini dipakai untuk mendukung deteksi
    lebih dari satu kategori sekaligus dalam satu kalimat, lalu
    memilih kategori dengan skor tertinggi sebagai yang paling
    relevan.
    """

    skor = {}

    for kategori, keywords in rule_dict.items():
        total = 0
        for keyword in keywords:
            for posisi in _cari_kemunculan(pesan, keyword):
                if not _dinegasikan(pesan, posisi):
                    total += 1
        if total > 0:
            skor[kategori] = total

    return skor


def deteksi_rule(pesan):
    """
    Deteksi mood & aktivitas dari sebuah kalimat berdasarkan
    daftar kata kunci (rule-based / keyword matching).

    Bisa mendeteksi LEBIH DARI SATU mood/aktivitas dalam satu
    kalimat (mis. "aku sedih tapi harus tetap semangat lari"),
    lalu memilih satu yang paling relevan (skor tertinggi) untuk
    dipakai mencari rekomendasi, sambil tetap melaporkan semua
    kandidat yang terdeteksi lewat "mood_terdeteksi" dan
    "aktivitas_terdeteksi".
    """

    pesan = pesan.lower()

    skor_mood = _skor_rule(pesan, MOOD_RULES)
    skor_aktivitas = _skor_rule(pesan, AKTIVITAS_RULES)

    mood_terdeteksi = sorted(skor_mood, key=skor_mood.get, reverse=True)
    aktivitas_terdeteksi = sorted(skor_aktivitas, key=skor_aktivitas.get, reverse=True)

    mood = mood_terdeteksi[0] if mood_terdeteksi else None
    aktivitas = aktivitas_terdeteksi[0] if aktivitas_terdeteksi else None

    return {
        "mood": mood,
        "aktivitas": aktivitas,
        "mood_terdeteksi": mood_terdeteksi,
        "aktivitas_terdeteksi": aktivitas_terdeteksi,
    }


def nama_mood(mood):
    return MOOD_LABELS.get(mood, mood)


def nama_aktivitas(aktivitas):
    return AKTIVITAS_LABELS.get(aktivitas, aktivitas)


def buat_query(mood=None, aktivitas=None):
    """
    Query cadangan untuk YouTube, dipakai kalau tidak ada
    satupun lagu di database lokal yang cocok.
    """

    query = "lagu"

    if mood:
        query += " " + nama_mood(mood)

    if aktivitas:
        query += " untuk " + nama_aktivitas(aktivitas)

    if not mood and not aktivitas:
        query = "lagu populer"

    return query


def feedback_key(judul, artis):
    """
    Kunci unik untuk menyimpan feedback (suka/skip) sebuah lagu,
    dipakai baik saat menyimpan ke session maupun saat membaca
    kembali di rekomendasi_lagu().
    """

    return f"{(judul or '').strip().lower()}|{(artis or '').strip().lower()}"


def rekomendasi_lagu(mood="", genre="", aktivitas="", bahasa="", feedback=None):
    """
    Inti dari metode rule-based: setiap lagu di database diberi
    skor berdasarkan berapa banyak kriteria (mood, genre,
    aktivitas, bahasa) yang cocok dengan permintaan user.
    Semakin banyak kriteria yang cocok, semakin tinggi skornya,
    dan hasil diurutkan dari skor tertinggi.

    Parameter "feedback" (opsional) adalah dict {kunci: "suka"/"skip"}
    dari feedback_key(judul, artis) -> status, biasanya diambil dari
    session pengguna:
    - Lagu berstatus "skip" tidak akan direkomendasikan lagi.
    - Lagu berstatus "suka" mendapat tambahan skor supaya lebih
      diprioritaskan di kali berikutnya.
    """

    feedback = feedback or {}
    hasil = []

    for lagu in songs:

        status = feedback.get(feedback_key(lagu["judul"], lagu["artis"]))

        if status == "skip":
            continue

        skor = 0

        if mood and lagu["mood"] == mood:
            skor += 1

        if genre and lagu["genre"] == genre:
            skor += 1

        if aktivitas and lagu["aktivitas"] == aktivitas:
            skor += 1

        if bahasa and lagu["bahasa"] == bahasa:
            skor += 1

        if status == "suka":
            skor += 2

        if skor > 0:

            hasil.append({
                "judul": lagu["judul"],
                "artis": lagu["artis"],
                "genre": lagu["genre"],
                "mood": lagu["mood"],
                "aktivitas": lagu["aktivitas"],
                "bahasa": lagu["bahasa"],
                "skor": skor,
                "feedback": status
            })

    hasil.sort(
        key=lambda x: x["skor"],
        reverse=True
    )

    return hasil[:5]
