from flask import Flask, render_template, request, session
import requests, os, logging

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "demo-2024")
logging.basicConfig(level=logging.INFO)

DEFAULT_API = os.environ.get("PAYMENT_API_URL", "http://payment-service:5000")
DEFAULT_KEY = os.environ.get("PAYMENT_API_KEY", "")

def cfg():
    return session.get("api_url", DEFAULT_API), session.get("api_key", DEFAULT_KEY)

def post(endpoint, payload):
    url, key = cfg()
    hdrs = {"Content-Type": "application/json"}
    if key: hdrs["Authorization"] = f"Bearer {key}"
    try:
        r = requests.post(f"{url}{endpoint}", json=payload, headers=hdrs, timeout=10)
        return r.json(), r.status_code
    except Exception as e:
        return {"error": str(e)}, 503

def get(endpoint):
    url, key = cfg()
    hdrs = {}
    if key: hdrs["Authorization"] = f"Bearer {key}"
    try:
        r = requests.get(f"{url}{endpoint}", headers=hdrs, timeout=10)
        return r.json(), r.status_code
    except Exception as e:
        return {"error": str(e)}, 503

@app.route("/", methods=["GET", "POST"])
def index():
    url, key = cfg()
    pay_result = pay_error = fetch_result = fetch_error = None

    if request.method == "POST":
        action = request.form.get("action")

        if action == "save_config":
            session["api_url"] = request.form.get("api_url", DEFAULT_API).strip()
            session["api_key"] = request.form.get("api_key", "").strip()
            url, key = cfg()

        elif action == "create_payment":
            payload = {
                "amount":      float(request.form.get("amount", 0.01) or 0.01),
                "currency":    request.form.get("currency", "USD"),
                "method":      request.form.get("method", "credit_card"),
                "card_number": request.form.get("card_number", ""),
                "expiry":      request.form.get("expiry", ""),
                "cvv":         request.form.get("cvv", ""),
            }
            data, sc = post("/payments", payload)
            if sc == 201:
                pay_result = data
            else:
                pay_error = data

        elif action == "fetch_payment":
            pid = request.form.get("payment_id", "").strip()
            if pid:
                data, sc = get(f"/payments/{pid}")
                if sc == 200:
                    fetch_result = data
                else:
                    fetch_error = data
            else:
                fetch_error = {"error": "Please enter a Payment ID"}

    return render_template("index.html",
        api_url=url, api_key=key,
        pay_result=pay_result, pay_error=pay_error,
        fetch_result=fetch_result, fetch_error=fetch_error,
    )

@app.route("/health")
def health():
    from flask import jsonify
    d, sc = get("/health")
    return jsonify({"gui": "healthy", "api": d if sc == 200 else "unreachable"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3500, debug=False)
