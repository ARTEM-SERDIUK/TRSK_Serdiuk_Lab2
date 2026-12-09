from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

from flask import Flask, jsonify, request

app = Flask(__name__)

users: dict[int, dict] = {}
categories: dict[int, dict] = {}
records: dict[int, dict] = {}

next_user_id = 1
next_category_id = 1
next_record_id = 1

@app.route("/healthz/live", methods=["GET"])
def liveness_check():
    return jsonify(
        {
            "status": "alive",
            "timestamp": datetime.now(UTC).isoformat(),
        }
    ), 200

@app.route("/healthz/ready", methods=["GET"])
def readiness_check():
    return jsonify(
        {
            "status": "ready",
            "database": "in_memory",
            "timestamp": datetime.now(UTC).isoformat(),
        }
    ), 200

@app.route("/users", methods=["GET"])
def get_users():
    return jsonify(list(users.values())), 200

@app.route("/user/<int:user_id>", methods=["GET"])
def get_user(user_id: int):
    user = users.get(user_id)
    if not user:
        return jsonify({"error": "not_found", "message": f"User {user_id} not found"}), 404
    return jsonify(user), 200

@app.route("/user", methods=["POST"])
def create_user():
    global next_user_id
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not name or not isinstance(name, str) or not name.strip():
        return jsonify({"error": "invalid_request", "message": "Field 'name' is required"}), 400

    user = {
        "id": next_user_id,
        "name": name.strip(),
    }
    users[next_user_id] = user
    next_user_id += 1
    return jsonify(user), 201

@app.route("/user/<int:user_id>", methods=["DELETE"])
def delete_user(user_id: int):
    if user_id not in users:
        return jsonify({"error": "not_found", "message": f"User {user_id} not found"}), 404
    del users[user_id]
    return "", 204

@app.route("/category", methods=["GET"])
def get_categories():
    return jsonify(list(categories.values())), 200

@app.route("/category", methods=["POST"])
def create_category():
    global next_category_id
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not name or not isinstance(name, str) or not name.strip():
        return jsonify({"error": "invalid_request", "message": "Field 'name' is required"}), 400

    category = {
        "id": next_category_id,
        "name": name.strip(),
    }
    categories[next_category_id] = category
    next_category_id += 1
    return jsonify(category), 201

@app.route("/category/<int:category_id>", methods=["DELETE"])
def delete_category(category_id: int):
    if category_id not in categories:
        return jsonify(
            {"error": "not_found", "message": f"Category {category_id} not found"}
        ), 404
    del categories[category_id]
    return "", 204

@app.route("/record", methods=["POST"])
def create_record():
    global next_record_id
    data = request.get_json(silent=True) or {}

    user_id = data.get("user_id")
    category_id = data.get("category_id")
    amount_raw = data.get("amount")

    if user_id is None or category_id is None or amount_raw is None:
        return jsonify(
            {
                "error": "invalid_request",
                "message": "Fields 'user_id', 'category_id', and 'amount' are required",
            }
        ), 400

    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id not in users:
        return jsonify(
            {"error": "not_found", "message": f"User {user_id} does not exist"}
        ), 404

    if (
        not isinstance(category_id, int)
        or isinstance(category_id, bool)
        or category_id not in categories
    ):
        return jsonify(
            {"error": "not_found", "message": f"Category {category_id} does not exist"}
        ), 404

    try:
        amount = Decimal(str(amount_raw))
        if amount <= 0:
            raise InvalidOperation
    except InvalidOperation:
        return jsonify(
            {
                "error": "invalid_request",
                "message": "Field 'amount' must be a positive decimal number",
            }
        ), 400

    record = {
        "id": next_record_id,
        "user_id": user_id,
        "category_id": category_id,
        "created_at": datetime.now(UTC).isoformat(),
        "amount": float(round(amount, 2)),
    }
    records[next_record_id] = record
    next_record_id += 1
    return jsonify(record), 201

@app.route("/record/<int:record_id>", methods=["GET"])
def get_record(record_id: int):
    record = records.get(record_id)
    if not record:
        return jsonify(
            {"error": "not_found", "message": f"Record {record_id} not found"}
        ), 404
    return jsonify(record), 200

@app.route("/record/<int:record_id>", methods=["DELETE"])
def delete_record(record_id: int):
    if record_id not in records:
        return jsonify(
            {"error": "not_found", "message": f"Record {record_id} not found"}
        ), 404
    del records[record_id]
    return "", 204

@app.route("/record", methods=["GET"])
def filter_records():
    user_id_param = request.args.get("user_id")
    category_id_param = request.args.get("category_id")

    if user_id_param is None and category_id_param is None:
        return jsonify(
            {
                "error": "invalid_request",
                "message": (
                    "At least one query parameter ('user_id' or 'category_id') "
                    "is required for filtration"
                ),
            }
        ), 400

    try:
        user_id = int(user_id_param) if user_id_param is not None else None
        category_id = int(category_id_param) if category_id_param is not None else None
    except ValueError:
        return jsonify(
            {
                "error": "invalid_request",
                "message": "Query parameters 'user_id' and 'category_id' must be integers",
            }
        ), 400

    filtered = [
        rec
        for rec in records.values()
        if (user_id is None or rec["user_id"] == user_id)
        and (category_id is None or rec["category_id"] == category_id)
    ]
    return jsonify(filtered), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)