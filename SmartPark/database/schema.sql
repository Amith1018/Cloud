-- ============================================================================
-- SmartPark - Smart Parking Occupancy & Guidance Platform
-- MySQL 8.0 Relational Database Schema (UTC Timestamps)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS smartpark
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smartpark;

-- 1. Users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(30) NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'operator', 'driver') NOT NULL DEFAULT 'driver',
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at DATETIME NULL,
    last_login_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email),
    INDEX idx_users_role (role),
    INDEX idx_users_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. User Profiles
CREATE TABLE IF NOT EXISTS user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    vehicle_number VARCHAR(40) NULL,
    vehicle_type VARCHAR(40) NULL DEFAULT 'sedan',
    address VARCHAR(255) NULL,
    city VARCHAR(100) NULL,
    email_notifications BOOLEAN NOT NULL DEFAULT TRUE,
    reminder_notifications BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_profiles_user_id (user_id),
    CONSTRAINT fk_user_profiles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Token Blocklist (for JWT Logout & Revocation)
CREATE TABLE IF NOT EXISTS token_blocklist (
    id INT AUTO_INCREMENT PRIMARY KEY,
    jti VARCHAR(64) NOT NULL,
    token_type VARCHAR(20) NOT NULL DEFAULT 'access',
    user_id INT NULL,
    revoked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NULL,
    UNIQUE KEY uq_token_blocklist_jti (jti),
    CONSTRAINT fk_token_blocklist_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. OTP Verifications
CREATE TABLE IF NOT EXISTS otp_verifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    email VARCHAR(255) NOT NULL,
    purpose ENUM('registration', 'password_reset', 'login_verification') NOT NULL DEFAULT 'registration',
    otp_hash VARCHAR(255) NOT NULL,
    attempts INT NOT NULL DEFAULT 0,
    max_attempts INT NOT NULL DEFAULT 5,
    is_used BOOLEAN NOT NULL DEFAULT FALSE,
    expires_at DATETIME NOT NULL,
    last_sent_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_otp_user_id (user_id),
    INDEX idx_otp_email (email),
    INDEX idx_otp_purpose_used (purpose, is_used),
    CONSTRAINT fk_otp_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Parking Areas
CREATE TABLE IF NOT EXISTS parking_areas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(40) NOT NULL,
    name VARCHAR(150) NOT NULL,
    address VARCHAR(255) NOT NULL,
    city VARCHAR(100) NOT NULL,
    parking_type ENUM('multi_story', 'surface', 'underground', 'ev_hub', 'street') NOT NULL DEFAULT 'multi_story',
    latitude DECIMAL(10, 7) NULL,
    longitude DECIMAL(10, 7) NULL,
    total_slots INT NOT NULL DEFAULT 0,
    hourly_rate DECIMAL(10, 2) NOT NULL DEFAULT 2.50,
    currency VARCHAR(10) NOT NULL DEFAULT 'SGD',
    operating_hours VARCHAR(100) NOT NULL DEFAULT '00:00 - 23:59 (24/7)',
    contact_phone VARCHAR(30) NULL,
    contact_email VARCHAR(255) NULL,
    rules TEXT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_parking_areas_code (code),
    INDEX idx_parking_areas_city (city),
    INDEX idx_parking_areas_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Operator <-> Parking Area Assignments
CREATE TABLE IF NOT EXISTS operator_parking_areas (
    operator_id INT NOT NULL,
    parking_area_id INT NOT NULL,
    assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (operator_id, parking_area_id),
    CONSTRAINT fk_opa_operator FOREIGN KEY (operator_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_opa_area FOREIGN KEY (parking_area_id) REFERENCES parking_areas(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Parking Slots
CREATE TABLE IF NOT EXISTS parking_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    parking_area_id INT NOT NULL,
    slot_code VARCHAR(40) NOT NULL,
    floor_level VARCHAR(30) NOT NULL DEFAULT 'Level 1',
    zone VARCHAR(30) NOT NULL DEFAULT 'Zone A',
    slot_type ENUM('standard', 'ev', 'disabled', 'compact') NOT NULL DEFAULT 'standard',
    status ENUM('available', 'occupied', 'reserved', 'maintenance') NOT NULL DEFAULT 'available',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at DATETIME NULL,
    last_status_changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_parking_slots_code (slot_code),
    INDEX idx_parking_slots_area_id (parking_area_id),
    INDEX idx_parking_slots_status (status),
    CONSTRAINT fk_parking_slots_area FOREIGN KEY (parking_area_id) REFERENCES parking_areas(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Sensors
CREATE TABLE IF NOT EXISTS sensors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id VARCHAR(60) NOT NULL,
    api_key_hash VARCHAR(255) NOT NULL,
    parking_area_id INT NULL,
    slot_id INT NULL,
    hardware_model VARCHAR(100) NOT NULL DEFAULT 'SmartPark-Ultrasonic-v2',
    firmware_version VARCHAR(40) NOT NULL DEFAULT '2.1.0',
    status ENUM('online', 'offline', 'error', 'maintenance') NOT NULL DEFAULT 'online',
    last_heartbeat_at DATETIME NULL,
    last_event_at DATETIME NULL,
    error_count INT NOT NULL DEFAULT 0,
    duplicate_count INT NOT NULL DEFAULT 0,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at DATETIME NULL,
    registered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_sensors_sensor_id (sensor_id),
    UNIQUE KEY uq_sensors_slot_id (slot_id),
    INDEX idx_sensors_area_id (parking_area_id),
    INDEX idx_sensors_status (status),
    CONSTRAINT fk_sensors_area FOREIGN KEY (parking_area_id) REFERENCES parking_areas(id) ON DELETE SET NULL,
    CONSTRAINT fk_sensors_slot FOREIGN KEY (slot_id) REFERENCES parking_slots(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Sensor Events
CREATE TABLE IF NOT EXISTS sensor_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id VARCHAR(80) NOT NULL,
    sensor_id INT NULL,
    sensor_code VARCHAR(60) NOT NULL,
    slot_id INT NULL,
    slot_code VARCHAR(40) NOT NULL,
    reported_status VARCHAR(30) NOT NULL,
    event_timestamp DATETIME NOT NULL,
    processing_status ENUM('processed', 'duplicate', 'stale', 'rejected', 'unauthorized') NOT NULL DEFAULT 'processed',
    rejection_reason VARCHAR(255) NULL,
    raw_payload TEXT NULL,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_sensor_events_event_id (event_id),
    INDEX idx_sensor_events_sensor_id (sensor_id),
    INDEX idx_sensor_events_sensor_code (sensor_code),
    INDEX idx_sensor_events_slot_id (slot_id),
    INDEX idx_sensor_events_processing (processing_status),
    INDEX idx_sensor_events_created_at (created_at),
    CONSTRAINT fk_sensor_events_sensor FOREIGN KEY (sensor_id) REFERENCES sensors(id) ON DELETE CASCADE,
    CONSTRAINT fk_sensor_events_slot FOREIGN KEY (slot_id) REFERENCES parking_slots(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Reservations
CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_code VARCHAR(40) NOT NULL,
    user_id INT NOT NULL,
    parking_area_id INT NOT NULL,
    slot_id INT NOT NULL,
    vehicle_number VARCHAR(40) NOT NULL,
    aadhaar_encrypted TEXT NULL,
    aadhaar_masked VARCHAR(20) NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    duration_hours DECIMAL(6, 2) NOT NULL,
    hourly_rate DECIMAL(10, 2) NOT NULL,
    estimated_amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'SGD',
    status ENUM('pending', 'confirmed', 'active', 'completed', 'cancelled', 'expired') NOT NULL DEFAULT 'confirmed',
    notes VARCHAR(255) NULL,
    cancellation_reason VARCHAR(255) NULL,
    expires_at DATETIME NULL,
    checked_in_at DATETIME NULL,
    completed_at DATETIME NULL,
    cancelled_at DATETIME NULL,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_reservations_code (reservation_code),
    INDEX idx_reservations_user_id (user_id),
    INDEX idx_reservations_area_id (parking_area_id),
    INDEX idx_reservations_slot_id (slot_id),
    INDEX idx_reservations_status (status),
    INDEX idx_reservations_start_time (start_time),
    INDEX idx_reservations_end_time (end_time),
    CONSTRAINT fk_reservations_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_reservations_area FOREIGN KEY (parking_area_id) REFERENCES parking_areas(id) ON DELETE CASCADE,
    CONSTRAINT fk_reservations_slot FOREIGN KEY (slot_id) REFERENCES parking_slots(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    category ENUM('reservation', 'sensor_alert', 'security', 'system') NOT NULL DEFAULT 'system',
    channel ENUM('in_app', 'email', 'both') NOT NULL DEFAULT 'in_app',
    delivery_status ENUM('pending', 'sent', 'failed', 'skipped') NOT NULL DEFAULT 'sent',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at DATETIME NULL,
    related_entity_type VARCHAR(50) NULL,
    related_entity_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_notifications_user_id (user_id),
    INDEX idx_notifications_is_read (is_read),
    INDEX idx_notifications_created_at (created_at),
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Reservation Status History
CREATE TABLE IF NOT EXISTS reservation_status_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    previous_status VARCHAR(30) NULL,
    new_status VARCHAR(30) NOT NULL,
    changed_by INT NULL,
    reason VARCHAR(255) NULL,
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_rsh_reservation_id (reservation_id),
    CONSTRAINT fk_rsh_reservation FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
    CONSTRAINT fk_rsh_changed_by FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    actor_id INT NULL,
    actor_email VARCHAR(255) NULL,
    actor_role VARCHAR(30) NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(60) NOT NULL,
    entity_id VARCHAR(60) NULL,
    details TEXT NULL,
    ip_address VARCHAR(64) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_actor_id (actor_id),
    INDEX idx_audit_action (action),
    INDEX idx_audit_created_at (created_at),
    CONSTRAINT fk_audit_actor FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- System Settings
CREATE TABLE IF NOT EXISTS system_settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL,
    setting_value TEXT NOT NULL,
    description VARCHAR(255) NULL,
    updated_by INT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_system_settings_key (setting_key),
    CONSTRAINT fk_system_settings_user FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
