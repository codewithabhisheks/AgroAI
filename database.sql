-- Database Export for Kisan AI AgroCare
-- Import this file in phpMyAdmin to set up the database automatically.

-- 1. Create the Database
CREATE DATABASE IF NOT EXISTS agroai_db;
USE agroai_db;

-- 2. Create Users Table (for Login/Register)
CREATE TABLE IF NOT EXISTS admin_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Create Chats Table (for storing history)
-- (Optional: Matches your existing structure)
CREATE TABLE IF NOT EXISTS chats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    user_message TEXT NOT NULL,
    bot_reply TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Verified agricultural knowledge. Only records reviewed by a named
-- verifier, with source metadata, and is_verified = TRUE are used for answers.
-- No sample advice is inserted: populate this table only with reviewed sources.
CREATE TABLE IF NOT EXISTS verified_agro_knowledge (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(120) NULL,
    topic VARCHAR(255) NOT NULL,
    keywords TEXT NULL,
    content MEDIUMTEXT NOT NULL,
    source_title VARCHAR(500) NOT NULL,
    authors VARCHAR(1000) NULL,
    publisher VARCHAR(255) NOT NULL,
    publication_year SMALLINT NULL,
    page_number INT NULL,
    source_url VARCHAR(1000) NULL,
    language_code VARCHAR(12) NOT NULL DEFAULT 'en',
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    verified_by VARCHAR(255) NULL,
    verified_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_verified_crop (is_verified, crop_name)
);

-- Uploaded PDFs and UTF-8 text files are indexed into semantically searchable
-- chunks. Records remain unavailable to farmer answers until reviewed.
CREATE TABLE IF NOT EXISTS verified_agro_documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    content_sha256 CHAR(64) NOT NULL UNIQUE,
    original_filename VARCHAR(255) NOT NULL,
    source_title VARCHAR(500) NOT NULL,
    authors VARCHAR(1000) NULL,
    publisher VARCHAR(255) NULL,
    publication_year SMALLINT NULL,
    source_url VARCHAR(1000) NULL,
    crop_name VARCHAR(120) NULL,
    topic VARCHAR(255) NULL,
    language_code VARCHAR(12) NOT NULL DEFAULT 'en',
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    verified_by VARCHAR(255) NULL,
    verified_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_document_verification (is_verified, created_at)
);

CREATE TABLE IF NOT EXISTS verified_agro_document_chunks (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    chunk_index INT NOT NULL,
    page_number INT NULL,
    content MEDIUMTEXT NOT NULL,
    embedding JSON NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY idx_document_chunk (document_id, chunk_index),
    INDEX idx_chunk_document (document_id),
    CONSTRAINT fk_agro_chunk_document
        FOREIGN KEY (document_id)
        REFERENCES verified_agro_documents(id)
        ON DELETE CASCADE
);

-- Only set is_verified, verified_by, and verified_at after source review.
-- 5. Insert Default Admin User (Optional)
-- Username: admin
-- Password: password123 (hashed for security, this is just a placeholder example)
-- INSERT INTO admin_users (username, password) VALUES ('admin', 'scrypt:32768:8:1$...'); 
