-- Create users table if not exists
CREATE TABLE IF NOT EXISTS users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(64) NOT NULL,  -- SHA-256 hash is 64 characters
    role ENUM('admin', 'officer', 'analyst', 'data_entry') NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL,
    created_by INT,
    FOREIGN KEY (created_by) REFERENCES users(user_id)
);

-- Create default admin user if not exists (password: admin123)
INSERT INTO users (username, password, role) 
SELECT 'admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin'
WHERE NOT EXISTS (SELECT 1 FROM users WHERE username = 'admin');

-- Create user activity log table
CREATE TABLE IF NOT EXISTS user_activity_log (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    action_type ENUM('LOGIN', 'LOGOUT', 'PASSWORD_CHANGE', 'PROFILE_UPDATE') NOT NULL,
    action_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address VARCHAR(45),
    details TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);