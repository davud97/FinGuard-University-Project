import os
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    abort,
)
from werkzeug.utils import secure_filename

# --------------------------------------------------
# Paths & SQLite helpers
# --------------------------------------------------

# Project root (one level above frontend)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "FinGuard.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------------------------------
# Flask app & upload config
# --------------------------------------------------

app = Flask(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = FRONTEND_DIR / "uploads"
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
MAX_MB = 5

app.config["SECRET_KEY"] = "change-me"
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def allowed_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


# --------------------------------------------------
# Routes
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html", active="home")


# ---------- Upload page ----------

@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        f = request.files.get("file")
        if not f or f.filename == "":
            flash("No file selected.", "error")
            return redirect(url_for("upload"))

        if not allowed_file(f.filename):
            flash("Unsupported file type. Please upload .csv or .xlsx", "error")
            return redirect(url_for("upload"))

        filename = secure_filename(f.filename)
        save_path = UPLOAD_FOLDER / filename
        f.save(save_path)

        try:
            # Read only a small sample for preview
            if filename.lower().endswith(".csv"):
                df = pd.read_csv(save_path, nrows=10)
            else:
                df = pd.read_excel(save_path, nrows=10)

            columns = df.columns.tolist()
            rows = df.to_dict(orient="records")

            flash(f"Uploaded {filename} successfully!", "success")
            return render_template(
                "upload.html",
                active="upload",
                filename=filename,
                columns=columns,
                rows=rows,
            )
        except Exception as e:
            flash(f"Could not read file. Error: {e}", "error")
            return redirect(url_for("upload"))

    return render_template(
        "upload.html",
        active="upload",
        filename=None,
        columns=None,
        rows=None,
    )


# ---------- Dashboard page ----------

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", active="dashboard")

# ---------- API for dashboard charts ----------

@app.route("/api/summary")
def api_summary():
    """
    Returns JSON summary for the dashboard, using data from SQLite.
    Supports optional filters:
    - start (YYYY-MM-DD)
    - end   (YYYY-MM-DD)
    - merchant
    - status (fraud/legit)
    - risk (low/medium/high)
    """
    start = request.args.get("start")
    end = request.args.get("end")
    merchant = request.args.get("merchant")
    status = request.args.get("status")      # 'fraud' or 'legit'
    risk = request.args.get("risk")          # 'low', 'medium', 'high'

    conn = get_db_connection()
    cur = conn.cursor()

    conditions = []
    params = []

    if start:
        conditions.append("date >= ?")
        params.append(start)
    if end:
        conditions.append("date <= ?")
        params.append(end)
    if merchant:
        conditions.append("merchant = ?")
        params.append(merchant)
    if status in ("fraud", "legit"):
        conditions.append("label = ?")
        params.append(status)

    if risk == "low":
        conditions.append("score < 0.40")
    elif risk == "medium":
        conditions.append("score >= 0.40 AND score < 0.70")
    elif risk == "high":
        conditions.append("score >= 0.70")

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # 1) Fraud vs Legit counts
    cur.execute(
        f"""
        SELECT label, COUNT(*) AS cnt
        FROM transactions
        {where_clause}
        GROUP BY label;
        """,
        params,
    )
    label_rows = cur.fetchall()
    fraud_counts = {"fraud": 0, "legit": 0}
    for row in label_rows:
        fraud_counts[row["label"]] = row["cnt"]

    # 2) Merchant counts
    cur.execute(
        f"""
        SELECT merchant, COUNT(*) AS cnt
        FROM transactions
        {where_clause}
        GROUP BY merchant
        ORDER BY cnt DESC;
        """,
        params,
    )
    merch_rows = cur.fetchall()
    merchant_counts = {row["merchant"]: row["cnt"] for row in merch_rows}

    # 3) Time series by date
    cur.execute(
        f"""
        SELECT date, COUNT(*) AS cnt
        FROM transactions
        {where_clause}
        GROUP BY date
        ORDER BY date;
        """,
        params,
    )
    time_rows = cur.fetchall()
    timeseries = {
        "labels": [row["date"] for row in time_rows],
        "counts": [row["cnt"] for row in time_rows],
    }

    conn.close()

    return jsonify(
        {
            "fraud_counts": fraud_counts,
            "merchant_counts": merchant_counts,
            "timeseries": timeseries,
        }
    )

# ---------- Help page ----------
@app.route("/help")
def help_page():
    return render_template("help.html", active="help")

# ---------- Result page ----------
@app.route("/results")
def results():
    """
    Show results ONLY for the most recent upload (latest batch).
    """
    conn = get_db_connection()
    cur = conn.cursor()

    # 1) Find the latest uploaded batch from 'uploads' table
    cur.execute(
        """
        SELECT id, filename, uploaded_at, total_transactions, fraud_count, legit_count
        FROM uploads
        ORDER BY uploaded_at DESC
        LIMIT 1;
        """
    )
    batch = cur.fetchone()

    # If no uploads yet → show empty state
    if batch is None:
        conn.close()
        return render_template(
            "results.html",
            active="results",
            transactions=[],
            summary=None,
            batch=None,
        )

    batch_id = batch["id"]

    # 2) Get all transactions for that batch only
    cur.execute(
        """
        SELECT id,
            batch_id,
            account,
            date,
            merchant,
            amount,
            label,
            score,
            raw_data
        FROM transactions
        WHERE batch_id = ?
        ORDER BY date;
        """,
        (batch_id,),
    )
    rows = cur.fetchall()
    conn.close()

    transactions = [dict(r) for r in rows]

    # 3) Build summary JUST for this batch
    total_count = len(transactions)
    fraud_count = sum(1 for t in transactions if t["label"] == "fraud")
    legit_count = total_count - fraud_count

    summary = {
        "total": total_count,
        "fraud": fraud_count,
        "legit": legit_count,
    }

    batch_info = {
        "id": batch["id"],
        "filename": batch["filename"],
        "uploaded_at": batch["uploaded_at"],
        "total_transactions": batch["total_transactions"],
        "fraud_count": batch["fraud_count"],
        "legit_count": batch["legit_count"],
    }

    return render_template(
        "results.html",
            active="results",
            transactions=transactions,
            summary=summary,
            batch=batch_info,
    )

# ---------- Transaction detail ----------

@app.route("/transaction/<int:tx_id>")
def transaction_detail(tx_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            id,
            batch_id,
            account,
            date,
            merchant,
            amount,
            label,
            score,
            raw_data
        FROM transactions
        WHERE id = ?;
        """,
        (tx_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        abort(404)

    tx = dict(row)

    return render_template(
        "transaction_detail.html",
        active="results",
        tx=tx,
    )


# ---------- Error handlers ----------

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html", active=None), 404

@app.errorhandler(500)
def server_error(e):
    return render_template("500.html", active=None), 500


# ---------- Main ----------

if __name__ == "__main__":
    print(">>> URL map:", app.url_map)
    app.run(debug=True)

# Send to backend model
import requests

response = requests.post(
    "http://127.0.0.1:5001/predict",
    json={"rows": df.to_dict(orient="records")}
)

scores = response.json()["scores"]
