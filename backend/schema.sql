CREATE TABLE IF NOT EXISTS balls_table (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    brand VARCHAR(255),
    weight DECIMAL(4,2),
    color VARCHAR(255),
    stock INT DEFAULT 0
);