-- IntelliNotify Database Schema
-- PostgreSQL
-- NOTE: This file is only used on first-time volume creation.
-- The application uses SQLAlchemy create_all() which is the source of truth.

-- Users for authentication
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL DEFAULT '',
    hashed_password VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    bio VARCHAR(500),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- Websites being monitored
CREATE TABLE IF NOT EXISTS monitored_websites (
    id SERIAL PRIMARY KEY,
    url VARCHAR(2048) NOT NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    monitoring_interval INTEGER NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    last_checked_at TIMESTAMP,
    UNIQUE (url, user_id)
);

CREATE INDEX IF NOT EXISTS idx_websites_user ON monitored_websites(user_id);

-- Versioned snapshots
CREATE TABLE IF NOT EXISTS snapshots (
    id SERIAL PRIMARY KEY,
    website_id INTEGER REFERENCES monitored_websites(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    previous_snapshot_id INTEGER REFERENCES snapshots(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    snapshot_metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_snapshots_website_time ON snapshots(website_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_snapshots_hash ON snapshots(content_hash);

-- Detected changes
CREATE TABLE IF NOT EXISTS changes (
    id SERIAL PRIMARY KEY,
    current_snapshot_id INTEGER REFERENCES snapshots(id) ON DELETE CASCADE,
    previous_snapshot_id INTEGER REFERENCES snapshots(id) ON DELETE CASCADE,
    change_type VARCHAR(20) NOT NULL,
    old_sentence TEXT,
    new_sentence TEXT,
    position INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_changes_current_snapshot ON changes(current_snapshot_id);
CREATE INDEX IF NOT EXISTS idx_changes_created_at ON changes(created_at DESC);

-- Feature vectors
CREATE TABLE IF NOT EXISTS feature_vectors (
    id SERIAL PRIMARY KEY,
    change_id INTEGER REFERENCES changes(id) ON DELETE CASCADE,
    similarity_score FLOAT,
    keyword_matches TEXT[],
    change_length INTEGER,
    position_ratio FLOAT,
    features JSONB
);

CREATE INDEX IF NOT EXISTS idx_feature_vectors_change ON feature_vectors(change_id);

-- Classifications
CREATE TABLE IF NOT EXISTS classifications (
    id SERIAL PRIMARY KEY,
    feature_vector_id INTEGER REFERENCES feature_vectors(id) ON DELETE CASCADE,
    is_important BOOLEAN NOT NULL,
    confidence FLOAT NOT NULL,
    priority_level VARCHAR(10) NOT NULL,
    classified_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_classifications_priority ON classifications(priority_level, classified_at DESC);

-- Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    change_id INTEGER REFERENCES changes(id) ON DELETE CASCADE,
    priority_level VARCHAR(10) NOT NULL,
    message TEXT NOT NULL,
    delivery_status VARCHAR(20) DEFAULT 'pending',
    sent_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    is_read BOOLEAN DEFAULT false
);

CREATE INDEX IF NOT EXISTS idx_notifications_status ON notifications(delivery_status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_priority ON notifications(priority_level, created_at DESC);

-- Training data for ML model
CREATE TABLE IF NOT EXISTS training_examples (
    id SERIAL PRIMARY KEY,
    feature_vector_id INTEGER REFERENCES feature_vectors(id) ON DELETE CASCADE,
    label BOOLEAN NOT NULL,
    source VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_training_examples_label ON training_examples(label);
