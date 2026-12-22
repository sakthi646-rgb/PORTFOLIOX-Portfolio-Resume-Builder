-- PORTFOLIOX MySQL 8.0 Database Initialization Script
-- Safe & non-destructive: does NOT drop or overwrite existing databases.
-- Run as MySQL root / admin user:
--   mysql -u root -p < database/setup.sql

CREATE DATABASE IF NOT EXISTS `portfolio_db`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- Create dedicated application user (update password before running in production)
CREATE USER IF NOT EXISTS 'portfolio_user'@'127.0.0.1' IDENTIFIED BY 'PortfolioX@2026!';
CREATE USER IF NOT EXISTS 'portfolio_user'@'localhost' IDENTIFIED BY 'PortfolioX@2026!';

-- Grant full privileges on the application database
GRANT ALL PRIVILEGES ON `portfolio_db`.* TO 'portfolio_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON `portfolio_db`.* TO 'portfolio_user'@'localhost';

-- Grant privileges on Django's automated test database
GRANT ALL PRIVILEGES ON `test_portfolio_db`.* TO 'portfolio_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON `test_portfolio_db`.* TO 'portfolio_user'@'localhost';

FLUSH PRIVILEGES;

-- Verify configuration
USE `portfolio_db`;
SELECT @@character_set_database AS db_charset, @@collation_database AS db_collation;
