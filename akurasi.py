# =========================================================
# AKURASI.PY
# Evaluasi (pengujian) akurasi chatbot rekomendasi musik
# berbasis rule-based.
#
# Cara menjalankan (dari folder proyek, venv aktif):
#     python akurasi.py            -> ringkasan hasil
#     python akurasi.py --detail   -> + daftar kalimat yang salah
#
# Yang diuji:
#   1) VALIDASI DATA     : semua label di songs.py harus dikenal rules.py
#   2) AKURASI DETEKSI   : deteksi_rule() vs label benar (ground truth)
#                          - mood
#                          - aktivitas
#                          + confusion matrix, precision, recall, F1
#   3) VALIDASI REKOMENDASI : rekomendasi_lagu() harus mengembalikan
#                          lagu yang cocok dengan mood & aktivitas
#
# Tidak butuh Flask / MySQL / internet. Hanya Python standar.
#
# ---------------------------------------------------------
# GAMBARAN UMUM (analogi: guru memeriksa ujian)
#   - DATA_UJI           = kunci jawaban (label benar)
#   - deteksi_rule()     = jawaban siswa (prediksi chatbot)
#   - hitung_metrik()    = menghitung nilai (akurasi, dll)
#
# Alur program:
#   data uji -> deteksi -> bandingkan dengan label benar
#            -> hitung akurasi, precision, recall, F1
#            -> validasi rekomendasi
# ---------------------------------------------------------

# sys dipakai untuk membaca argumen dari terminal (contoh: --detail).
import sys

# Mengambil fungsi dan aturan dari chatbot ASLI (rules.py),
# jadi yang diuji adalah kode chatbot sebenarnya, bukan salinan.
#   MOOD_RULES / AKTIVITAS_RULES : daftar kata kunci mood & aktivitas
#   deteksi_rule                 : fungsi pendeteksi mood & aktivitas
#   rekomendasi_lagu             : fungsi pemberi rekomendasi lagu
from rules import (
    MOOD_RULES,
    AKTIVITAS_RULES,
    deteksi_rule,
    rekomendasi_lagu,
)

# Daftar lagu (database lagu) dari songs.py
from songs import songs


# ---------------------------------------------------------
# DATA UJI (ground truth)
# Format: (kalimat, mood_benar, aktivitas_benar)
# None = memang tidak ada mood/aktivitas pada kalimat itu.
# Label ditentukan manual berdasarkan MAKNA kalimat, bukan
# berdasarkan keluaran program.
#
# PENJELASAN:
#   Ini adalah "kunci jawaban". Ada 30 kalimat uji yang sudah
#   diberi label benar secara manual. Isinya sengaja bervariasi:
#   kalimat normal, typo ("sedihh"), negasi ("nggak semangat"),
#   kalimat tanpa mood ("halo"), dan kalimat yang memakai kata
#   di luar daftar kata kunci ("bagus") untuk melihat kelemahan.
# ---------------------------------------------------------
DATA_UJI = [
    ("aku lagi senang banget hari ini",                  "senang",   None),
    ("lagi sedih nih pengen dengerin lagu",              "sedih",    None),
    ("aku galau gara-gara mantan",                       "galau",    None),
    ("semangat banget mau olahraga",                     "semangat", "olahraga"),
    ("pengen santai sambil rebahan",                     "santai",   "santai"),
    ("mau belajar buat ujian besok",                     None,       "belajar"),
    ("lagi lari pagi butuh lagu",                        None,       "lari"),
    ("mau tidur tapi masih kepikiran",                   None,       "tidur"),
    ("lagi nyetir di jalan macet",                       None,       "berkendara"),
    ("aku bahagia banget bisa lulus",                    "senang",   None),
    ("hati terasa hampa dan menangis terus",             "sedih",    None),
    ("lagi baper abis lihat foto lama",                  "galau",    None),
    ("pengen nge-gym biar berenergi",                    "semangat", "olahraga"),
    ("suasana tenang lagi chill",                        "santai",   None),
    ("aku sedihh banget",                                "sedih",    None),
    ("semangatt banget hari ini",                        "semangat", None),
    ("aku nggak semangat sama sekali",                   None,       None),
    ("bukan sedih cuma capek",                           None,       None),
    ("sedih banget tapi harus tetap belajar",            "sedih",    "belajar"),
    ("ngerjain tugas sambil santai",                     "santai",   "belajar"),
    ("lagi happy mau jogging",                           "senang",   "lari"),
    ("kangen dia pengen dengerin lagu sebelum tidur",    "galau",    "tidur"),
    ("lagu apa yang enak",                               None,       None),
    ("halo",                                             None,       None),
    ("mood lagi bagus pengen lagu romantis",             "senang",   None),
    ("lagi mager di rumah",                              None,       "santai"),
    ("capek banget habis kerja pengen tenang",           "santai",   None),
    ("mau road trip sama teman lagi gembira",            "senang",   "berkendara"),
    ("kecewa banget sama keadaan",                       "galau",    None),
    ("pengen workout biar on fire",                      "semangat", "olahraga"),
]


# ---------------------------------------------------------
# FUNGSI BANTU
# ---------------------------------------------------------
def _nama(label):
    # PENJELASAN:
    # Label None (tidak ada mood/aktivitas) tidak bisa dipakai sebagai
    # nama kolom di tabel. Fungsi ini mengubah None menjadi tulisan
    # "(tidak ada)" supaya bisa dihitung sebagai satu kelas sendiri.
    return label if label is not None else "(tidak ada)"


def hitung_metrik(benar, prediksi):
    """
    Hitung akurasi, confusion matrix, dan precision/recall/F1
    per kelas dari dua daftar label (benar vs prediksi).

    PENJELASAN:
      benar    = daftar label yang SEHARUSNYA (kunci jawaban)
      prediksi = daftar label hasil tebakan chatbot
      Urutannya sama: benar[0] dibandingkan dengan prediksi[0], dst.
    """
    # Kumpulan semua kelas yang muncul (di label benar maupun prediksi),
    # diurutkan abjad. Contoh mood: galau, santai, sedih, dst.
    kelas = sorted({_nama(x) for x in benar} | {_nama(x) for x in prediksi})
    total = len(benar)   # jumlah seluruh data uji

    # confusion[aktual][prediksi]
    # PENJELASAN: tabel hitungan. Baris = label benar, kolom = prediksi.
    # Awalnya semua 0. Contoh confusion["senang"]["senang"] = berapa kali
    # kalimat senang berhasil ditebak senang.
    confusion = {a: {p: 0 for p in kelas} for a in kelas}
    for b, p in zip(benar, prediksi):
        # Tiap pasangan (benar, prediksi) menambah hitungan 1 di sel-nya.
        confusion[_nama(b)][_nama(p)] += 1

    # Jumlah benar = penjumlahan DIAGONAL tabel (benar = prediksi).
    jumlah_benar = sum(confusion[k][k] for k in kelas)

    # RUMUS AKURASI = jumlah benar / total data
    # (kalau total 0, hasilnya 0 supaya tidak error dibagi nol)
    akurasi = jumlah_benar / total if total else 0.0

    per_kelas = {}
    for k in kelas:
        # TP (True Positive) : seharusnya kelas k, ditebak kelas k (benar)
        tp = confusion[k][k]
        # FP (False Positive): seharusnya kelas lain, tapi ditebak kelas k
        fp = sum(confusion[a][k] for a in kelas if a != k)
        # FN (False Negative): seharusnya kelas k, tapi ditebak kelas lain
        fn = sum(confusion[k][p] for p in kelas if p != k)

        # RUMUS PRECISION = TP / (TP + FP)
        # artinya: dari semua yang ditebak kelas k, berapa yang benar.
        precision = tp / (tp + fp) if (tp + fp) else 0.0

        # RUMUS RECALL = TP / (TP + FN)
        # artinya: dari semua yang seharusnya kelas k, berapa yang berhasil ditemukan.
        recall = tp / (tp + fn) if (tp + fn) else 0.0

        # RUMUS F1 = 2 x precision x recall / (precision + recall)
        # artinya: rata-rata gabungan precision dan recall.
        f1 = (2 * precision * recall / (precision + recall)
              if (precision + recall) else 0.0)
        per_kelas[k] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
        }

    # Semua hasil dikembalikan dalam satu dictionary
    # supaya bisa dicetak oleh cetak_metrik().
    return {
        "total": total,
        "benar": jumlah_benar,
        "akurasi": akurasi,
        "kelas": kelas,
        "confusion": confusion,
        "per_kelas": per_kelas,
    }


def cetak_metrik(judul, m):
    # PENJELASAN: fungsi ini hanya untuk MENAMPILKAN hasil hitung_metrik()
    # ke layar. Tidak ada perhitungan baru di sini.
    print("=" * 64)
    print(judul)
    print("=" * 64)
    print(f"Jumlah data uji : {m['total']}")
    print(f"Prediksi benar  : {m['benar']}")
    print(f"AKURASI         : {m['benar']}/{m['total']} = {m['akurasi'] * 100:.2f}%")

    # Tabel precision / recall / F1 untuk tiap kelas
    print("\nPrecision / Recall / F1 per kelas:")
    print(f"{'kelas':<14}{'TP':>4}{'FP':>4}{'FN':>4}{'Prec':>8}{'Rec':>8}{'F1':>8}")
    for k in m["kelas"]:
        r = m["per_kelas"][k]
        print(f"{k:<14}{r['tp']:>4}{r['fp']:>4}{r['fn']:>4}"
              f"{r['precision']:>8.2f}{r['recall']:>8.2f}{r['f1']:>8.2f}")

    # Tabel confusion matrix: angka di diagonal = prediksi yang benar.
    print("\nConfusion matrix (baris = benar, kolom = prediksi):")
    kelas = m["kelas"]
    lebar = 12
    print(" " * 14 + "".join(f"{k[:lebar - 1]:>{lebar}}" for k in kelas))
    for a in kelas:
        print(f"{a[:13]:<14}" + "".join(f"{m['confusion'][a][p]:>{lebar}}" for p in kelas))
    print()


# ---------------------------------------------------------
# 1) VALIDASI DATA
# ---------------------------------------------------------
def validasi_data():
    # PENJELASAN:
    # Mengecek konsistensi data. Setiap lagu di songs.py punya label
    # mood dan aktivitas. Label itu HARUS ada di rules.py. Kalau tidak
    # (misal salah ketik "sedhi"), lagu itu tidak akan pernah muncul
    # sebagai rekomendasi.
    print("=" * 64)
    print("1) VALIDASI DATA (label songs.py harus dikenal rules.py)")
    print("=" * 64)

    mood_valid = set(MOOD_RULES)            # daftar mood yang dikenal rules
    aktivitas_valid = set(AKTIVITAS_RULES)  # daftar aktivitas yang dikenal rules
    masalah = []                            # menampung temuan masalah

    # Periksa satu per satu lagu di database
    for lagu in songs:
        if lagu["mood"] not in mood_valid:
            masalah.append(f"mood '{lagu['mood']}' pada lagu '{lagu['judul']}' tidak ada di rules")
        if lagu["aktivitas"] not in aktivitas_valid:
            masalah.append(f"aktivitas '{lagu['aktivitas']}' pada lagu '{lagu['judul']}' tidak ada di rules")

    print(f"Jumlah lagu di database : {len(songs)}")
    print(f"Mood di rules           : {sorted(mood_valid)}")
    print(f"Aktivitas di rules      : {sorted(aktivitas_valid)}")
    if masalah:
        print("HASIL: ADA MASALAH")
        for x in masalah:
            print("  -", x)
    else:
        print("HASIL: VALID (semua label lagu cocok dengan label rules)")
    print()
    return not masalah   # True kalau tidak ada masalah


# ---------------------------------------------------------
# 2) AKURASI DETEKSI MOOD & AKTIVITAS
# ---------------------------------------------------------
def uji_deteksi(detail=False):
    # PENJELASAN:
    # Bagian inti pengujian. Tiap kalimat di DATA_UJI dijalankan lewat
    # deteksi_rule() (cara kerja chatbot asli), lalu hasilnya
    # dibandingkan dengan label benar.
    mood_benar, mood_pred = [], []   # label benar vs prediksi untuk MOOD
    akt_benar, akt_pred = [], []     # label benar vs prediksi untuk AKTIVITAS
    salah = []                       # kalimat yang prediksinya meleset

    for kalimat, mood_b, akt_b in DATA_UJI:
        hasil = deteksi_rule(kalimat)       # chatbot menebak mood & aktivitas
        mood_benar.append(mood_b)
        mood_pred.append(hasil["mood"])
        akt_benar.append(akt_b)
        akt_pred.append(hasil["aktivitas"])

        # Kalimat dianggap salah kalau mood ATAU aktivitas tidak cocok.
        if hasil["mood"] != mood_b or hasil["aktivitas"] != akt_b:
            salah.append((kalimat, mood_b, hasil["mood"], akt_b, hasil["aktivitas"]))

    # Hitung akurasi, precision, recall, F1 (mood dan aktivitas dipisah)
    m_mood = hitung_metrik(mood_benar, mood_pred)
    m_akt = hitung_metrik(akt_benar, akt_pred)

    cetak_metrik("2a) AKURASI DETEKSI MOOD", m_mood)
    cetak_metrik("2b) AKURASI DETEKSI AKTIVITAS", m_akt)

    # Akurasi gabungan: kalimat dianggap benar kalau mood DAN aktivitas benar
    # (lebih ketat daripada akurasi mood / aktivitas sendiri-sendiri)
    kalimat_benar = len(DATA_UJI) - len(salah)
    print("=" * 64)
    print("2c) AKURASI GABUNGAN (mood DAN aktivitas harus benar)")
    print("=" * 64)
    print(f"AKURASI : {kalimat_benar}/{len(DATA_UJI)} = "
          f"{kalimat_benar / len(DATA_UJI) * 100:.2f}%\n")

    # Tampilkan kalimat yang salah (otomatis tampil kalau ada yang salah,
    # atau paksa tampil dengan argumen --detail).
    if detail or salah:
        print("Kalimat yang prediksinya belum tepat:")
        for k, mb, mp, ab, ap in salah:
            print(f'  "{k}"')
            print(f"     mood      benar={_nama(mb)} | prediksi={_nama(mp)}")
            print(f"     aktivitas benar={_nama(ab)} | prediksi={_nama(ap)}")
        print()

    return m_mood, m_akt, kalimat_benar


# ---------------------------------------------------------
# 3) VALIDASI REKOMENDASI
# Untuk setiap kombinasi (mood, aktivitas) yang ada di database,
# lagu teratas harus cocok pada kedua kriteria (skor = 2) dan
# semua hasil harus berurutan dari skor tertinggi.
# ---------------------------------------------------------
def validasi_rekomendasi():
    # PENJELASAN:
    # Menguji fungsi rekomendasi_lagu(). Skor lagu: mood cocok +1,
    # aktivitas cocok +1, jadi skor maksimal 2. Kalau pengguna meminta
    # kombinasi yang ada di database, lagu teratas harus skor 2.
    print("=" * 64)
    print("3) VALIDASI REKOMENDASI (rekomendasi_lagu)")
    print("=" * 64)

    # Semua kombinasi (mood, aktivitas) unik yang ada di database lagu.
    kombinasi = sorted({(l["mood"], l["aktivitas"]) for l in songs})
    lolos = 0
    gagal = []

    for mood, akt in kombinasi:
        hasil = rekomendasi_lagu(mood=mood, aktivitas=akt)

        # Cek 1: ada hasil, dan lagu teratas cocok mood DAN aktivitas (skor 2)
        top_ok = bool(hasil) and hasil[0]["skor"] == 2 \
            and hasil[0]["mood"] == mood and hasil[0]["aktivitas"] == akt

        # Cek 2: urutan hasil dari skor tertinggi ke terendah
        urut_ok = all(hasil[i]["skor"] >= hasil[i + 1]["skor"]
                      for i in range(len(hasil) - 1))

        # Lolos hanya jika kedua cek terpenuhi
        if top_ok and urut_ok:
            lolos += 1
        else:
            gagal.append((mood, akt))

    print(f"Kombinasi mood x aktivitas yang diuji : {len(kombinasi)}")
    print(f"Lolos (Top-1 skor 2 & urut skor)      : {lolos}/{len(kombinasi)} "
          f"= {lolos / len(kombinasi) * 100:.2f}%")
    for g in gagal:
        print("  GAGAL:", g)

    # Precision@5 untuk filter mood saja
    # PENJELASAN: kalau pengguna hanya meminta mood (tanpa aktivitas),
    # berapa persen dari (maksimal 5) lagu yang ditampilkan benar-benar
    # bermood itu? Seharusnya 100%.
    print("\nPrecision@5 (filter mood saja):")
    for mood in sorted(MOOD_RULES):
        hasil = rekomendasi_lagu(mood=mood)
        if not hasil:
            print(f"  {mood:<10}: tidak ada hasil")
            continue
        cocok = sum(1 for h in hasil if h["mood"] == mood)
        print(f"  {mood:<10}: {cocok}/{len(hasil)} = {cocok / len(hasil) * 100:.0f}%")
    print()


# ---------------------------------------------------------
# MAIN
# PENJELASAN: bagian ini hanya jalan kalau file dijalankan langsung
# (python akurasi.py), bukan saat di-import dari file lain.
# ---------------------------------------------------------
if __name__ == "__main__":
    # True kalau pengguna mengetik: python akurasi.py --detail
    detail = "--detail" in sys.argv

    # Urutan eksekusi: validasi data -> uji deteksi -> validasi rekomendasi
    validasi_data()
    uji_deteksi(detail=detail)
    validasi_rekomendasi()