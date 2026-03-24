# filepath: c:\Users\Acer\medical_robot_project\medical-assistant-robot-1\scripts\init_db.py
import sqlite3

with open("database/schema.sql") as f:
    schema = f.read()

conn = sqlite3.connect("medical_robot.db")
conn.executescript(schema)
conn.close()

print("Database initialized!")