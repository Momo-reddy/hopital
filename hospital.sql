CREATE DATABASE IF NOT EXISTS hospital_db;
USE hospital_db;

CREATE TABLE IF NOT EXISTS patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INT NOT NULL,
    age_months INT NULL,
    gender VARCHAR(20) NOT NULL,
    phone VARCHAR(15) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS doctors (
    doctor_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    phone VARCHAR(15),
    available_days VARCHAR(50),
    start_time TIME,
    end_time TIME
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    attendance VARCHAR(20) NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

INSERT INTO doctors (name, specialization, phone, available_days, start_time, end_time)
SELECT 'Dr. Anil Kumar', 'General Physician', '9876543210', 'Mon,Tue,Wed,Thu,Fri,Sat', '09:00:00', '13:00:00'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Anil Kumar');

INSERT INTO doctors (name, specialization, phone, available_days, start_time, end_time)
SELECT 'Dr. Priya Sharma', 'Pediatrician', '9876543211', 'Mon,Wed,Fri', '10:00:00', '14:00:00'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Priya Sharma');

INSERT INTO doctors (name, specialization, phone, available_days, start_time, end_time)
SELECT 'Dr. Rahul Reddy', 'Cardiologist', '9876543212', 'Tue,Thu,Sat', '14:00:00', '18:00:00'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Rahul Reddy');

INSERT INTO doctors (name, specialization, phone, available_days, start_time, end_time)
SELECT 'Dr. Sneha Rao', 'Dermatologist', '9876543213', 'Mon,Tue,Wed,Thu,Fri', '11:00:00', '15:00:00'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Sneha Rao');

INSERT INTO doctors (name, specialization, phone, available_days, start_time, end_time)
SELECT 'Dr. Arjun Mehta', 'Orthopedic', '9876543214', 'Tue,Wed,Thu,Fri,Sat', '15:00:00', '19:00:00'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Arjun Mehta');
