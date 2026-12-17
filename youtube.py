import os
import requests
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


def _parse_items(items):
    hasil = []

    for item in items:

        video_id = item.get("id", {}).get("videoId")

        if not video_id:
            continue

        snippet = item.get("snippet", {})
        thumbnails = snippet.get("thumbnails", {})
        thumb = thumbnails.get("medium") or thumbnails.get("default") or {}

        hasil.append({
            "judul": snippet.get("title", ""),
            "channel": snippet.get("channelTitle", ""),
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "thumbnail": thumb.get("url", "")
        })

    return hasil


def cari_lagu_youtube(query, max_results=10):
    """Pencarian umum di YouTube berdasarkan sebuah query teks."""

    if not YOUTUBE_API_KEY:
        return {
            "error": "API Key YouTube belum diatur. Tambahkan YOUTUBE_API_KEY di file .env."
        }

    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "videoCategoryId": "10",
        "maxResults": max_results,
        "regionCode": "ID",
        "relevanceLanguage": "id",
        "key": YOUTUBE_API_KEY
    }

    try:
        response = requests.get(
            YOUTUBE_SEARCH_URL,
            params=params,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        return _parse_items(data.get("items", []))

    except requests.exceptions.RequestException as error:
        return {
            "error": f"Gagal menghubungi YouTube: {error}"
        }


def cari_video_untuk_lagu(judul, artis):
    """
    Mencari SATU video YouTube yang paling cocok untuk sebuah
    lagu hasil rekomendasi rule-based (dicari lewat judul + artis),
    supaya user bisa langsung memutar lagu yang direkomendasikan
    dari database lokal, bukan hasil pencarian generik.

    Mengembalikan dict video, atau None kalau tidak ditemukan
    (termasuk saat API key belum diatur / kuota habis).
    """

    hasil = cari_lagu_youtube(f"{judul} {artis} official audio", max_results=1)

    if isinstance(hasil, dict) and hasil.get("error"):
        return None

    if isinstance(hasil, list) and hasil:
        return hasil[0]

    return None
