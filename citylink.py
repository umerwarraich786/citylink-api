from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import json

app = Flask(__name__)
CORS(app)  # Allow requests from the HTML frontend

CITYLINK_URL = "https://www.citylink.express/wp-content/plugins/rate/check-php7.php"

HEADERS = {
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Origin": "https://www.citylink.express",
    "Referer": "https://www.citylink.express/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest",
}


@app.route("/api/citylink", methods=["POST"])
def citylink_rate():
    """
    Accepts: { country_id, weight, w, l, h }
    Returns: DHL-TH discounted_price only (or error)
    """
    body = request.get_json()

    # Validate required fields
    required = ["country_id", "weight", "w", "l", "h"]
    missing = [f for f in required if f not in body]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    data = {
        "country_id": body["country_id"],
        "weight":     str(body["weight"]),
        "w":          str(body["w"]),
        "l":          str(body["l"]),
        "h":          str(body["h"]),
    }

    try:
        response = requests.post(CITYLINK_URL, headers=HEADERS, data=data, timeout=15)
        response.raise_for_status()

        # Strip UTF-8 BOM before parsing JSON
        result = json.loads(response.content.decode("utf-8-sig"))

        # Filter for DHL-TH only
        dhl = next(
            (item for item in result.get("data", []) if item["company_name"] == "DHL-TH"),
            None
        )

        if dhl:
            return jsonify({
                "found": True,
                "country_name":      result.get("country_name"),
                "actual_weight":     result.get("actual_weight"),
                "company_name":      dhl["company_name"],
                "service_name_eng":  dhl["service_name_eng"],
                "price":             dhl["price"],
                "discounted_price":  dhl["discounted_price"],
                "min_weight":        dhl["min_weight"],
                "max_weight":        dhl["max_weight"],
            })
        else:
            return jsonify({
                "found": False,
                "country_name":  result.get("country_name"),
                "actual_weight": result.get("actual_weight"),
                "message":       "DHL-TH not available for this country/weight",
            })

    except requests.exceptions.Timeout:
        return jsonify({"error": "CityLink API timed out"}), 504
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Request failed: {str(e)}"}), 502
    except (json.JSONDecodeError, KeyError) as e:
        return jsonify({"error": f"Failed to parse CityLink response: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)