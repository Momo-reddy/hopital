-- Run once on an EXISTING database. Keeps all current data.
USE hospital_db;

ALTER TABLE doctors ADD COLUMN available_days VARCHAR(50);
ALTER TABLE doctors ADD COLUMN start_time TIME;
ALTER TABLE doctors ADD COLUMN end_time TIME;

UPDATE doctors SET available_days = 'Mon,Tue,Wed,Thu,Fri,Sat', start_time = '09:00:00', end_time = '13:00:00' WHERE name = 'Dr. Anil Kumar';
UPDATE doctors SET available_days = 'Mon,Wed,Fri',             start_time = '10:00:00', end_time = '14:00:00' WHERE name = 'Dr. Priya Sharma';
UPDATE doctors SET available_days = 'Tue,Thu,Sat',             start_time = '14:00:00', end_time = '18:00:00' WHERE name = 'Dr. Rahul Reddy';
UPDATE doctors SET available_days = 'Mon,Tue,Wed,Thu,Fri',     start_time = '11:00:00', end_time = '15:00:00' WHERE name = 'Dr. Sneha Rao';
UPDATE doctors SET available_days = 'Tue,Wed,Thu,Fri,Sat',     start_time = '15:00:00', end_time = '19:00:00' WHERE name = 'Dr. Arjun Mehta';
