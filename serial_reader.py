from app.database import get_connection
from app.mock_serial import fake_sensor_data

def read_serial_data():
    conn = get_connection()
    cursor = conn.cursor()

    for line in fake_sensor_data():
        temp, hr, spo2 = line.split(",")

        temp = float(temp)
        hr = int(hr)
        spo2 = int(spo2)

        print(f"[DATA] TEMP={temp} HR={hr} SPO2={spo2}")

        if (30 <= temp <= 45) and (40 <= hr <= 150) and (80 <= spo2 <= 100):
            cursor.execute("""
                INSERT INTO sensor_logs 
                (patient_id, temperature, heart_rate, spo2)
                VALUES (?, ?, ?, ?)
            """, (1, temp, hr, spo2))

            conn.commit()