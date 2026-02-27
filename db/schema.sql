-- db/schema.sql
-- Optimized for high-scale historical data snapshots

CREATE DATABASE IF NOT EXISTS profile_data CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE profile_data;

-- Store discovered active profile IDs
CREATE TABLE IF NOT EXISTS profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    site_numeric_id BIGINT NOT NULL UNIQUE COMMENT 'Numeric ID from the target website',
    url VARCHAR(512) NOT NULL,
    first_discovered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE COMMENT 'Indicates if the profile is still valid',
    INDEX idx_site_numeric_id (site_numeric_id),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB;

-- Track each scraping mission (Run) for historical batch separation
CREATE TABLE IF NOT EXISTS scraping_runs (
    run_id INT AUTO_INCREMENT PRIMARY KEY,
    run_type VARCHAR(50) NOT NULL COMMENT 'discovery or scraping',
    start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    end_time DATETIME NULL,
    status VARCHAR(50) DEFAULT 'RUNNING' COMMENT 'RUNNING, COMPLETED, FAILED'
) ENGINE=InnoDB;

-- Store numeric snapshots for each profile per run (No overwriting)
CREATE TABLE IF NOT EXISTS profile_snapshots (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    profile_id INT NOT NULL,
    run_id INT NOT NULL,
    follower_count INT DEFAULT 0,
    following_count INT DEFAULT 0,
    post_count INT DEFAULT 0,
    captured_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (run_id) REFERENCES scraping_runs(run_id) ON DELETE CASCADE,
    -- Combined index for faster historical queries
    INDEX idx_run_profile (run_id, profile_id)
) ENGINE=InnoDB;
