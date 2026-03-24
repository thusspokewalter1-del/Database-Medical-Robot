# AI-Based Medical Assistant Robot

## Features
- Patient Registration with Room Number
- Schedule-Based Medicine Dispensing
- Automated Time Checking System
- Web Dashboard for Sensor Logs

## Setup

```bash
git clone https://github.com/yourusername/medical-assistant-robot.git
cd medical-assistant-robot

python scripts/init_db.py
python app/main.py  # For scheduler
# Or python run.py for Flask dashboard
```

Sample Schedule Format: `08:00,14:00,20:00`