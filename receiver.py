# receiver.py
import logging
from flask import Flask, request
from datetime import datetime
import pyarrow as pa
import pyarrow.parquet as pq
import os

log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

app = Flask(__name__)

DATA_DIR = "/home/randre/Code/ambient_tools/data"
last_write_hour = None

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

def parse_ambient_path(path):
    """Parse the weird path format: /data/report/key=val&key2=val2"""
    data = {}
    # Strip the /data/report/ prefix
    if path.startswith("/data/report/"):
        params = path[len("/data/report/"):]
        for pair in params.split("&"):
            if "=" in pair:
                key, val = pair.split("=", 1)
                data[key] = val
    return data

def write_parquet(data):
    """Append a row to today's parquet file"""
    today = datetime.now().strftime("%Y-%m-%d")
    filepath = os.path.join(DATA_DIR, f"weather_{today}.parquet")
    
    # Convert numeric fields
    numeric_fields = [
        'tempf', 'tempinf', 'humidity', 'humidityin', 'baromrelin', 'baromabsin',
        'windspeedmph', 'windgustmph', 'winddir', 'winddir_avg10m', 'windspdmph_avg10m',
        'maxdailygust', 'hourlyrainin', 'dailyrainin', 'weeklyrainin', 'monthlyrainin',
        'yearlyrainin', 'eventrainin', 'solarradiation', 'uv', 'temp2f', 'humidity2'
    ]
    
    row = {'timestamp': datetime.utcnow().isoformat()}
    for key, val in data.items():
        if key in numeric_fields:
            try:
                row[key] = float(val)
            except:
                row[key] = val
        else:
            row[key] = val
    
    # Create table from single row
    table = pa.Table.from_pylist([row])
    
    # Append or create file
    if os.path.exists(filepath):
        existing = pq.read_table(filepath)
        table = pa.concat_tables([existing, table])
    
    pq.write_table(table, filepath)
    print(f"[{datetime.now()}] Wrote to {filepath}")

@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    global last_write_hour
    
    current_hour = datetime.now().hour
    data = parse_ambient_path("/" + path)
    
    if data:
        #print(f"[{datetime.now()}] Received: tempf={data.get('tempf')}, humidity={data.get('humidity')}")
        
        # Only write once per hour
        if last_write_hour != current_hour:
            write_parquet(data)
            last_write_hour = current_hour
    
    return "OK", 200

@app.route('/health', methods=['GET'])
def health_check():
    return {
        'status': 'ok',
        'service': 'ambient_weather_receiver',
        'timestamp': datetime.now().isoformat()
    }, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
