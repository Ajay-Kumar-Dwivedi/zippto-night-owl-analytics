-- Zippto Night Owl Analytics
-- M3: Database Setup

CREATE DATABASE IF NOT EXISTS zippto_analytics;

USE zippto_analytics;

SELECT DATABASE();


USE zippto_analytics;

CREATE TABLE IF NOT EXISTS orders (
    order_id VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    rider_id VARCHAR(50) NOT NULL,
    city VARCHAR(30) NOT NULL,
    created_at VARCHAR(40),
    source_system VARCHAR(30),
    status VARCHAR(20) NOT NULL,
    gmv DECIMAL(12,2) NOT NULL,
    discount DECIMAL(12,2) NOT NULL,
    delivery_fee DECIMAL(12,2) NOT NULL,
    promo_code VARCHAR(50),
    promised_minutes INT,
    delivered_minutes DECIMAL(6,2),
    is_test BOOLEAN NOT NULL,
    created_at_ist DATETIME NOT NULL,

    INDEX idx_customer_id (customer_id),
    INDEX idx_store_id (store_id),
    INDEX idx_rider_id (rider_id),
    INDEX idx_city (city),
    INDEX idx_status (status),
    INDEX idx_created_at_ist (created_at_ist)
);


USE zippto_analytics;

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(50) PRIMARY KEY,
    city VARCHAR(30) NOT NULL,
    signup_date DATE NOT NULL,

    INDEX idx_customer_city (city),
    INDEX idx_signup_date (signup_date)
);

-- 3. Stores table
CREATE TABLE IF NOT EXISTS stores (
    store_id VARCHAR(50) NOT NULL,
    city VARCHAR(30) NOT NULL,
    night_enabled TINYINT(1) NOT NULL,
    PRIMARY KEY (store_id),
    KEY idx_store_city (city),
    KEY idx_night_enabled (night_enabled)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- 4. Riders table
CREATE TABLE IF NOT EXISTS riders (
    rider_id VARCHAR(50) NOT NULL,
    city VARCHAR(30) NOT NULL,
    PRIMARY KEY (rider_id),
    KEY idx_rider_city (city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- 5. Experiment assignment table
CREATE TABLE IF NOT EXISTS experiment_assignment (
    customer_id VARCHAR(50) NOT NULL,
    experiment_group VARCHAR(30) NOT NULL,
    assigned_at DATE NOT NULL,
    PRIMARY KEY (customer_id),
    KEY idx_experiment_group (experiment_group),
    KEY idx_assigned_at (assigned_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- 6. Rider cost by hour table
CREATE TABLE IF NOT EXISTS cost_rider_by_hour (
    hour TINYINT NOT NULL,
    rider_cost_per_order DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (hour)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- Verify all six tables
SHOW TABLES;