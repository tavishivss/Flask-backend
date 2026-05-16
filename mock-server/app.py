import json
import os
from flask import Flask, jsonify, request

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "customers.json")


def load_customers():
    with open(DATA_FILE, "r") as f:
        return json.load(f)


@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy", "service": "mock-server"})


@app.route("/api/customers", methods=["GET"])
def get_customers():
    customers = load_customers()

    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 10, type=int)

    page = max(1, page)
    limit = max(1, min(limit, 100))

    total = len(customers)
    start = (page - 1) * limit
    end = start + limit
    paginated = customers[start:end]

    return jsonify({
        "data": paginated,
        "total": total,
        "page": page,
        "limit": limit
    })


@app.route("/api/customers/<string:customer_id>", methods=["GET"])
def get_customer(customer_id):
    customers = load_customers()

    customer = next(
        (c for c in customers if c["customer_id"] == customer_id), None
    )

    if customer is None:
        return jsonify({"error": "Customer not found"}), 404

    return jsonify({"data": customer})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
