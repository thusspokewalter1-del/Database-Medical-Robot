-- filepath: c:\Users\Acer\medical_robot_project\medical-assistant-robot-1\database\schema.sql
CREATE TABLE IF NOT EXISTS patients (
    patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT,
    room_number TEXT,
    age INTEGER,
    gender TEXT,
    contact TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prescriptions (
    prescription_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    medicine_name TEXT,
    dosage TEXT,
    schedule_time TEXT,
    last_dispensed TIMESTAMP,
    status TEXT DEFAULT 'active',
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);