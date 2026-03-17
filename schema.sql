USE car_rental_db;

-- Step 1: Remove foreign key constraints that reference cars
SET FOREIGN_KEY_CHECKS = 0;

-- Step 2: Drop and recreate tables in correct order
DROP TABLE IF EXISTS feedback;
DROP TABLE IF EXISTS rentals;
DROP TABLE IF EXISTS cars;
DROP TABLE IF EXISTS users;

SET FOREIGN_KEY_CHECKS = 1;

-- Step 3: Recreate all tables cleanly
CREATE TABLE users (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100)         NOT NULL,
    email      VARCHAR(150) UNIQUE  NOT NULL,
    password   VARCHAR(255)         NOT NULL,
    role       ENUM('user','admin') DEFAULT 'user',
    created_at TIMESTAMP            DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE cars (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    brand           VARCHAR(100)                                NOT NULL,
    model           VARCHAR(100)                                NOT NULL,
    year            INT                                         NOT NULL,
    price_per_day   DECIMAL(10,2)                               NOT NULL,
    pickup_location VARCHAR(200)                                NOT NULL,
    fuel_type       ENUM('Petrol','Diesel','Electric','Hybrid') DEFAULT 'Petrol',
    seats           INT          DEFAULT 5,
    image_url       VARCHAR(500) DEFAULT '',
    description     TEXT,
    available       BOOLEAN      DEFAULT TRUE,
    created_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE rentals (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT           NOT NULL,
    car_id      INT           NOT NULL,
    start_date  DATE          NOT NULL,
    end_date    DATE          NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    status      ENUM('active','completed','cancelled') DEFAULT 'active',
    created_at  TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (car_id)  REFERENCES cars(id)  ON DELETE CASCADE
);

CREATE TABLE feedback (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    rental_id  INT NOT NULL,
    rating     INT CHECK(rating BETWEEN 1 AND 5),
    comment    TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_feedback (user_id, rental_id),
    FOREIGN KEY (user_id)   REFERENCES users(id)   ON DELETE CASCADE,
    FOREIGN KEY (rental_id) REFERENCES rentals(id) ON DELETE CASCADE
);





-- Step 6: Verify
SELECT 'Tables created:' AS status;
SHOW TABLES;
SELECT 'Cars loaded:' AS status;
SELECT id, brand, model, year, price_per_day, available FROM cars;
SELECT 'Admin account:' AS status;
SELECT id, name, email, role FROM users;

USE car_rental_db;
ALTER TABLE cars MODIFY COLUMN image_url LONGTEXT DEFAULT NULL;
ALTER TABLE cars ADD COLUMN lat DECIMAL(10,7) DEFAULT NULL;
ALTER TABLE cars ADD COLUMN lng DECIMAL(10,7) DEFAULT NULL;
ALTER TABLE rentals ADD COLUMN payment_id VARCHAR(100) DEFAULT NULL;
ALTER TABLE rentals ADD COLUMN payment_method VARCHAR(50) DEFAULT 'card';
SELECT 'Migration complete' AS status;
select * from users;