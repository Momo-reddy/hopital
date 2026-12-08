-- REBUILD THE TiDB DATABASE FROM SCRATCH
-- WARNING: this deletes all patients and appointments. Use it only for test data.
-- Result: IDs start at 1 and go 1, 2, 3... with no jumps, and a phone number can be registered only once.
USE hospital_db;

DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS doctors;

CREATE TABLE patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INT NOT NULL,
    age_months INT NULL,
    gender VARCHAR(20) NOT NULL,
    phone VARCHAR(15) NOT NULL UNIQUE
) AUTO_ID_CACHE = 1;

CREATE TABLE doctors (
    doctor_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    phone VARCHAR(15),
    available_days VARCHAR(50),
    start_time TIME,
    end_time TIME
) AUTO_ID_CACHE = 1;

CREATE TABLE appointments (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    attendance VARCHAR(20) NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
) AUTO_ID_CACHE = 1;

INSERT INTO doctors (doctor_id, name, specialization, phone, available_days, start_time, end_time) VALUES
(1, 'Dr. Anil Kumar',   'General Physician', '9876543210', 'Mon,Tue,Wed,Thu,Fri,Sat', '09:00:00', '13:00:00'),
(2, 'Dr. Priya Sharma', 'Pediatrician',      '9876543211', 'Mon,Wed,Fri',             '10:00:00', '14:00:00'),
(3, 'Dr. Rahul Reddy',  'Cardiologist',      '9876543212', 'Tue,Thu,Sat',             '14:00:00', '18:00:00'),
(4, 'Dr. Sneha Rao',    'Dermatologist',     '9876543213', 'Mon,Tue,Wed,Thu,Fri',     '11:00:00', '15:00:00'),
(5, 'Dr. Arjun Mehta',  'Orthopedic',        '9876543214', 'Tue,Wed,Thu,Fri,Sat',     '15:00:00', '19:00:00');
