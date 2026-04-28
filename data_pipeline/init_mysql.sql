CREATE DATABASE IF NOT EXISTS shopguide DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE shopguide;

CREATE TABLE IF NOT EXISTS products (
    sku_id VARCHAR(32) PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    category VARCHAR(64),
    brand VARCHAR(64),
    price DECIMAL(10,2),
    params TEXT,
    detail TEXT,
    comments TEXT,
    rating DECIMAL(2,1),
    source VARCHAR(16),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS product_chunks (
    chunk_id VARCHAR(64) PRIMARY KEY,
    sku_id VARCHAR(32),
    chunk_type VARCHAR(16),
    content TEXT,
    qdrant_id VARCHAR(64),
    FOREIGN KEY (sku_id) REFERENCES products(sku_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS chat_sessions (
    session_id VARCHAR(64) PRIMARY KEY,
    title VARCHAR(256),
    messages JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS title VARCHAR(256) AFTER session_id;

