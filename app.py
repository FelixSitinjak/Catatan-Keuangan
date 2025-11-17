from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import datetime
from pathlib import Path
from werkzeug.utils import secure_filename
from database import save_transaction, get_summary

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


def detect_type_and_category(description: str, amount: float):
    text = (description or "").lower()
    tx_type = "Pemasukan"
    category = "Lainnya"

    expense_keywords = ["beli", "bayar", "makan", "jajan", "top up", "pulsa", "token", "transport", "gojek", "grab"]
    income_keywords = ["gaji", "bonus", "masuk", "transfer masuk", "refund"]

    for w in expense_keywords:
        if w in text:
            tx_type = "Pengeluaran"
            break

    for w in income_keywords:
        if w in text:
            tx_type = "Pemasukan"
            break

    if "makan" in text or "jajan" in text:
        category = "Makan & Minum"
    elif "transport" in text or "gojek" in text or "grab" in text:
        category = "Transport"
    elif "listrik" in text or "token" in text or "internet" in text or "wifi" in text:
        category = "Tagihan"

    if amount < 0:
        tx_type = "Pengeluaran"
    return tx_type, category


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        form_type = request.form.get("form_type", "manual")

        if form_type == "upload":
            file = request.files.get("image")
            if file and file.filename:
                filename = secure_filename(file.filename)
                file.save(UPLOAD_DIR / filename)
            return redirect(url_for("index", upload_success=1, tab="upload"))

        description = request.form.get("description")
        amount_str = request.form.get("amount", "0").replace(",", "").strip()
        date_str = request.form.get("date") or datetime.today().strftime("%Y-%m-%d")
        note = request.form.get("note")

        try:
            amount = float(amount_str)
        except ValueError:
            amount = 0.0

        tx_type_auto, category_auto = detect_type_and_category(description, amount)

        tx_type = request.form.get("tx_type") or tx_type_auto
        category = request.form.get("category") or category_auto

        date_obj = datetime.strptime(date_str, "%Y-%m-%d")

        save_transaction(date_obj, description, tx_type, category, amount, note)

        return redirect(url_for("index", success=1))

    success = request.args.get("success")
    upload_success = request.args.get("upload_success")
    active_tab = request.args.get("tab", "manual")
    return render_template("index.html", success=success, upload_success=upload_success, active_tab=active_tab)


@app.route("/summary")
def summary():
    period = request.args.get("period", "harian")
    today = datetime.today()
    data = get_summary(today, period)
    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True)
