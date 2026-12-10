
from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "success",
        "service": "Kitob qaytarish eslatmasi",
        "message": "Mikroservis ishlayapti"
    })

@app.route("/reminder", methods=["POST"])
def create_reminder():
    data = request.get_json(silent=True) or {}

    reader = data.get("reader")
    book = data.get("book")
    return_date = data.get("return_date")

    if not reader or not book or not return_date:
        return jsonify({
            "status": "error",
            "message": "O'quvchi, kitob va qaytarish sanasi kiritilishi shart"
        }), 400

    try:
        datetime.strptime(return_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({
            "status": "error",
            "message": "Sana YYYY-MM-DD formatida bo'lishi kerak"
        }), 400

    return jsonify({
        "status": "success",
        "message": f"{reader}, '{book}' kitobini {return_date} sanasida qaytarishni unutmang!",
        "reader": reader,
        "book": book,
        "return_date": return_date
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
