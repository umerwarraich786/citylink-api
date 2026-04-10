from flask import Flask, request, jsonify
import requests
import json
import os

app = Flask(__name__)

@app.route('/api/rates', methods=['POST'])
def get_rates():
    # Expect JSON data from the client
    data = request.get_json()

    if not data:
        return jsonify({"error": "No JSON payload provided"}), 400

    # Extract parameters (defaulting to empty strings for dimensions if not provided)
    country_id = data.get('country_id', '').strip().lower()
    weight = data.get('weight', '').strip()
    width = data.get('width', '').strip()
    length = data.get('length', '').strip()
    height = data.get('height', '').strip()

    # Validate required fields
    if not country_id or not weight:
        return jsonify({"error": "Missing required fields: 'country_id' and 'weight'"}), 400

    headers = {
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Connection': 'keep-alive',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Origin': 'https://www.citylink.express',
        'Referer': 'https://www.citylink.express/',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36',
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
        # Fetch data from CityLink
        response = requests.post(
            'https://www.citylink.express/wp-content/plugins/rate/check-php7.php',
            headers=headers,
            data=payload,
            timeout=15 # Added timeout for good API practice
        )
        response.raise_for_status()

        # Parse response (handling utf-8-sig for BOM characters)
        result = json.loads(response.content.decode('utf-8-sig'))

        # Filter specifically for DHL-TH
        dhl = next((item for item in result.get("data", []) if item.get("company_name") == "DHL-TH"), None)

        # Build our clean API response
        api_response = {
            "success": True,
            "country_name": result.get('country_name'),
            "actual_weight_kg": result.get('actual_weight'),
            "dhl_th_available": bool(dhl),
            "dhl_th_rate": dhl,
            "all_rates": result.get('data', [])
        }

        return jsonify(api_response), 200

    except requests.exceptions.RequestException as e:
        return jsonify({"success": False, "error": "Failed to fetch data from upstream API", "details": str(e)}), 502
    except json.JSONDecodeError:
        return jsonify({"success": False, "error": "Invalid JSON received from upstream API"}), 502
    except Exception as e:
        return jsonify({"success": False, "error": "An unexpected error occurred", "details": str(e)}), 500

# Basic health check endpoint
@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"status": "CityLink Shipping API is running."}), 200

if __name__ == '__main__':
    # Render provides the port dynamically via the PORT environment variable
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)