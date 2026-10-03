# sniffer.py
from flask import Flask, request
from datetime import datetime

app = Flask(__name__)

@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    timestamp = datetime.now().isoformat()
    
    print(f"\n{'='*60}")
    print(f"TIME: {timestamp}")
    print(f"PATH: /{path}")
    print(f"METHOD: {request.method}")
    print(f"HEADERS:")
    for key, value in request.headers:
        print(f"  {key}: {value}")
    print(f"ARGS: {dict(request.args)}")
    print(f"FORM: {dict(request.form)}")
    print(f"DATA: {request.data}")
    print(f"{'='*60}\n")
    
    return "OK", 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
