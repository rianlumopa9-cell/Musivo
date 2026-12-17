-- =========================================================
-- SCHEMA.SQL
-- Skema database untuk fitur login/feedback/playlist.
--
-- CATATAN: kamu TIDAK WAJIB menjalankan file ini secara manual.
-- app.py otomatis membuat database & tabel-tabel ini sendiri
-- (lewat db.py -> init_db()) saat pertama kali dijalankan, asal
-- user MySQL di .env punya izin CREATE DATABASE/CREATE TABLE.
--
-- File ini disediakan untuk referensi, atau kalau kamu mau
-- membuat tabelnya secara manual (mis. di phpMyAdmin/HeidiSQL)
-- karena user MySQL yang dipakai tidak diberi izin CREATE DATABASE.
-- =========================================================

CREATE DATABASE IF NOT EXISTS rekomendasi_musik
    CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

USE rekomendasi_musik;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(20) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    song_key VARCHAR(255) NOT NULL,
    status ENUM('suka', 'skip') NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_user_song (user_id, song_key),
    CONSTRAINT fk_feedback_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
