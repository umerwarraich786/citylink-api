from flask import Flask, request, jsonify
from flask_cors import CORS  # ✅ IMPORT CORS
import requests
import json
import os

app = Flask(__name__)

# ✅ ENABLE CORS FOR ALL ORIGINS (Allows thaibynature.com to talk to this API)
CORS(app)

@app.route('/api/rates', methods=['POST', 'OPTIONS']) # Added OPTIONS just in case
def get_rates():
    # Handle preflight CORS request explicitly if needed
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    # Expect JSON data from the client
    data = request.get_json()

    if not data:
        return jsonify({"error": "No JSON payload provided"}), 400

    # Extract parameters
    country_id = data.get('country_id', '').strip().lower()
    weight = data.get('weight', '').strip()
    width = data.get('width', '').strip()
    length = data.get('length', '').strip()
    height = data.get('height', '').strip()

    if not country_id or not weight:
        return jsonify({"error": "Missing required fields"}), 400

    headers = {
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Connection': 'keep-alive',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Origin': 'https://www.citylink.express',
        'Referer': 'https://www.citylink.express/',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'X-Requested-With': 'XMLHttpRequest',
    }

    payload = {
        'country_id': country_id,
        'weight': weight,
        'w': width,
        'l': length,
        'h': height,
    }

    try:
        response = requests.post(
            'https://www.citylink.express/wp-content/plugins/rate/check-php7.php',
            headers=headers,
            data=payload,
            timeout=15
        )
        response.raise_for_status()

        result = json.loads(response.content.decode('utf-8-sig'))

        dhl = next((item for item in result.get("data", []) if item.get("company_name") == "DHL-TH"), None)

        api_response = {
            "success": True,
            "country_name": result.get('country_name'),
            "actual_weight_kg": result.get('actual_weight'),
            "dhl_th_available": bool(dhl),
            "dhl_th_rate": dhl,
        }

        return jsonify(api_response), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"status": "CityLink Shipping API is running."}), 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)