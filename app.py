from flask import Flask, render_template, request, jsonify
import pandas as pd
import os
import io
import socket
from generate_listing import fill_template

def get_local_ip():
    """Returns the local IP address of the machine."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # doesn't even have to be reachable
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

app = Flask(__name__)

# Constants
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_FILE = os.path.join(BASE_DIR, 'eBay Souce Code (USE).txt')

@app.route('/')
def index():
    local_ip = get_local_ip()
    return render_template('index.html', local_ip=local_ip, port=2341)

@app.route('/process', methods=['POST'])
def process():
    try:
        # Get recommendation links from form - always create 4 slots
        recs = []
        for i in range(1, 5):
            item_id = request.form.get(f'rec{i}_id', '').strip()
            img = request.form.get(f'rec{i}_img', '').strip()
            # Always add a slot so the IDs exist in the DOM for live sync
            recs.append({
                'link': f"https://www.ebay.com/itm/{item_id}" if item_id else "#",
                'img': img if img else f"https://via.placeholder.com/200?text=Item+{i}"
            })
        
        # Get Excel file
        file = request.files.get('excel_file')
        if not file:
            return jsonify({'error': 'No Excel file uploaded'}), 400
        
        # Read Excel using pandas
        df = pd.read_excel(file)
        
        # Read the eBay template
        with open(TEMPLATE_FILE, 'r', encoding='utf-8') as f:
            template_str = f.read()
            
        # Fill template
        filled_html = fill_template(template_str, df, recs)
        
        return jsonify({
            'success': True,
            'html': filled_html
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=2341, host='0.0.0.0')
