-- Run once on an EXISTING database. Keeps all current data.
USE hospital_db;
ALTER TABLE appointments ADD COLUMN attendance VARCHAR(20) NOT NULL DEFAULT 'Pending';
