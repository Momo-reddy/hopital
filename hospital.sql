CREATE DATABASE IF NOT EXISTS hospital_db;
USE hospital_db;

CREATE TABLE IF NOT EXISTS patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INT NOT NULL,
    age_months INT NULL,
    gender VARCHAR(20) NOT NULL,
    phone VARCHAR(15) NOT NULL
);

CREATE TABLE IF NOT EXISTS doctors (
    doctor_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    phone VARCHAR(15)
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

INSERT INTO doctors (name, specialization, phone)
SELECT 'Dr. Anil Kumar', 'General Physician', '9876543210'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Anil Kumar');

INSERT INTO doctors (name, specialization, phone)
SELECT 'Dr. Priya Sharma', 'Pediatrician', '9876543211'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Priya Sharma');

INSERT INTO doctors (name, specialization, phone)
SELECT 'Dr. Rahul Reddy', 'Cardiologist', '9876543212'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Rahul Reddy');

INSERT INTO doctors (name, specialization, phone)
SELECT 'Dr. Sneha Rao', 'Dermatologist', '9876543213'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Sneha Rao');

INSERT INTO doctors (name, specialization, phone)
SELECT 'Dr. Arjun Mehta', 'Orthopedic', '9876543214'
WHERE NOT EXISTS (SELECT 1 FROM doctors WHERE name = 'Dr. Arjun Mehta');
