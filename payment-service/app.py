from flask import Flask, request, jsonify
from pymongo import MongoClient
from datetime import datetime
import os, uuid, logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://mongodb:27017/")
client = MongoClient(MONGO_URI)
db = client[os.environ.get("DB_NAME", "paymentdb")]
payments_col = db["payments"]
accounts_col = db["accounts"]

def ser(doc):
    if doc: doc["_id"] = str(doc["_id"])
    return doc

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "payment-service",
                    "timestamp": datetime.utcnow().isoformat()}), 200

@app.route("/payments", methods=["POST"])
def create_payment():
    data = request.get_json() or {}
    amount = float(data.get("amount", 0))
    if amount <= 0:
        return jsonify({"error": "Amount must be positive"}), 400

    payment = {
        "payment_id":  str(uuid.uuid4()),
        "amount":      amount,
        "currency":    data.get("currency", "INR"),
        "method":      data.get("method", "bank_transfer"),
        "card_number": data.get("card_number", ""),
        "expiry":      data.get("expiry", ""),
        "description": data.get("description", ""),
        "sender_id":   data.get("sender_id", "demo-sender"),
        "receiver_id": data.get("receiver_id", "demo-receiver"),
        "status":      "success",
        "timestamp":   datetime.utcnow().isoformat(),
    }
    result = payments_col.insert_one(payment)
    payment["_id"] = str(result.inserted_id)
    logger.info(f"Payment: {payment['payment_id']} amount={amount}")
    return jsonify({"message": "Payment successful", "payment": payment}), 201

@app.route("/payments", methods=["GET"])
def get_payments():
    pays = list(payments_col.find().sort("timestamp", -1))
    return jsonify({"payments": [ser(p) for p in pays], "total": len(pays)}), 200

@app.route("/payments/stats", methods=["GET"])
def stats():
    total = payments_col.count_documents({})
    pipe  = [{"$group": {"_id": None, "vol": {"$sum": "$amount"}, "avg": {"$avg": "$amount"}}}]
    s     = list(payments_col.aggregate(pipe))
    return jsonify({
        "total_payments": total,
        "total_accounts": accounts_col.count_documents({}),
        "total_volume":   round(s[0]["vol"] if s else 0, 2),
        "average_payment":round(s[0]["avg"] if s else 0, 2),
    }), 200

@app.route("/payments/<payment_id>", methods=["GET"])
def get_payment(payment_id):
    p = payments_col.find_one({"payment_id": payment_id})
    if not p:
        return jsonify({"error": "Payment not found"}), 404
    return jsonify({"payment": ser(p)}), 200

# Keep accounts endpoints for backward compat
@app.route("/accounts", methods=["GET"])
def get_accounts():
    return jsonify({"accounts": [ser(a) for a in accounts_col.find()]}), 200

@app.route("/accounts", methods=["POST"])
def create_account():
    data = request.get_json() or {}
    if not data.get("name") or not data.get("email"):
        return jsonify({"error": "name and email required"}), 400
    acc = {"account_id": str(uuid.uuid4()), "name": data["name"],
           "email": data["email"], "balance": float(data.get("balance", 0)),
           "status": "active", "created_at": datetime.utcnow().isoformat()}
    r = accounts_col.insert_one(acc)
    acc["_id"] = str(r.inserted_id)
    return jsonify({"message": "Account created", "account": acc}), 201

@app.route("/accounts/<account_id>", methods=["GET"])
def get_account(account_id):
    a = accounts_col.find_one({"account_id": account_id})
    if not a: return jsonify({"error": "Not found"}), 404
    return jsonify({"account": ser(a)}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
