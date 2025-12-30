import os
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import psycopg2

from flask import Flask, render_template_string, jsonify, request, Response

POSTGRES_DSN = os.environ.get(
    "POSTGRES_DSN",
    "dbname=fraud user=fraud password=fraud host=postgres port=5432",
)

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Fraud Monitoring Dashboard</title>
    <style>
        body {
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            background: #f4f5f7;
            color: #1f2933;
        }
        .page {
            max-width: 1100px;
            margin: 0 auto;
            padding: 24px 16px 40px;
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 20px;
        }
        .header-title {
            font-size: 28px;
            font-weight: 700;
        }
        .header-subtitle {
            font-size: 14px;
            color: #6b7280;
        }
        .cards {
            display: grid;
            grid-template-columns: 1.2fr 1.1fr;
            gap: 20px;
            align-items: flex-start;
        }
        .card {
            background: #ffffff;
            border-radius: 10px;
            box-shadow: 0 4px 10px rgba(15,23,42,0.06);
            padding: 16px 18px 18px;
        }
        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
        }
        .card-title {
            font-size: 16px;
            font-weight: 600;
        }
        .small {
            font-size: 12px;
            color: #9ca3af;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }
        th, td {
            padding: 6px 8px;
            text-align: left;
            border-bottom: 1px solid #e5e7eb;
        }
        th {
            font-weight: 600;
            background: #f9fafb;
        }
        tr:nth-child(even) td {
            background: #f9fafb;
        }
        .badge-true {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 600;
            color: #b91c1c;
            background: #fee2e2;
        }
        .badge-false {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 500;
            color: #065f46;
            background: #d1fae5;
        }
        .mode-switch {
            display: inline-flex;
            border-radius: 999px;
            background: #e5e7eb;
            padding: 2px;
        }
        .mode-btn {
            border: none;
            outline: none;
            padding: 4px 10px;
            font-size: 11px;
            border-radius: 999px;
            cursor: pointer;
            background: transparent;
            color: #4b5563;
        }
        .mode-btn.active {
            background: #111827;
            color: #f9fafb;
        }
        #histogram {
            width: 100%;
            max-height: 320px;
            object-fit: contain;
            border-radius: 6px;
        }
        .footer {
            margin-top: 18px;
            font-size: 11px;
            color: #9ca3af;
            text-align: right;
        }
    </style>
</head>
<body>
<div class="page">
    <div class="header">
        <div>
            <div class="header-title">Fraud Monitoring Dashboard</div>
            <div class="header-subtitle">
                Live view of fraud alerts and score distribution (auto-refresh every 2s)
            </div>
        </div>
    </div>

    <div class="cards">
        <div class="card">
            <div class="card-header">
                <div class="card-title">Latest fraud transactions</div>
                <div class="small">Top 10 rows with fraud_flag = TRUE</div>
            </div>
            <table>
                <thead>
                <tr>
                    <th>Transaction ID</th>
                    <th>Score</th>
                    <th>Fraud</th>
                    <th>Timestamp</th>
                </tr>
                </thead>
                <tbody id="fraud-table-body">
                {% for row in latest_fraud %}
                    <tr>
                        <td>{{ row.transaction_id or "-" }}</td>
                        <td>{{ "%.5f"|format(row.score) }}</td>
                        <td>
                            {% if row.fraud_flag %}
                                <span class="badge-true">FRAUD</span>
                            {% else %}
                                <span class="badge-false">OK</span>
                            {% endif %}
                        </td>
                        <td>{{ row.created_at }}</td>
                    </tr>
                {% endfor %}
                </tbody>
            </table>
        </div>

        <div class="card">
            <div class="card-header">
                <div class="card-title">Score distribution</div>
                <div class="mode-switch">
                    <button id="mode-last100"
                            class="mode-btn {% if current_mode == 'last100' %}active{% endif %}"
                            onclick="setMode('last100')">
                        Last 100
                    </button>
                    <button id="mode-all"
                            class="mode-btn {% if current_mode == 'all' %}active{% endif %}"
                            onclick="setMode('all')">
                        All time
                    </button>
                </div>
            </div>
            <img id="histogram"
                 src="/histogram.png?mode={{ current_mode }}&ts={{ ts }}"
                 alt="Score histogram">
            <div class="small" style="margin-top: 6px;">
                Mode: <span id="mode-label">
                    {% if current_mode == 'all' %}All time scores{% else %}Last 100 scores{% endif %}
                </span>
            </div>
        </div>
    </div>

    <div class="footer">
        Updated automatically · Refresh interval: 2 seconds
    </div>
</div>

<script>
    let currentMode = "{{ current_mode }}";

    function setMode(mode) {
        currentMode = mode;
        document.getElementById("mode-last100").classList.toggle("active", mode === "last100");
        document.getElementById("mode-all").classList.toggle("active", mode === "all");
        document.getElementById("mode-label").textContent =
            mode === "all" ? "All time scores" : "Last 100 scores";
        refreshHistogram();
    }

    function refreshHistogram() {
        const img = document.getElementById("histogram");
        img.src = "/histogram.png?mode=" + currentMode + "&ts=" + Date.now();
    }

    async function refreshTable() {
        try {
            const resp = await fetch("/api/latest_fraud");
            if (!resp.ok) return;
            const data = await resp.json();
            const tbody = document.getElementById("fraud-table-body");
            tbody.innerHTML = "";
            for (const row of data.latest_fraud) {
                const tr = document.createElement("tr");

                const tdId = document.createElement("td");
                tdId.textContent = row.transaction_id || "-";
                tr.appendChild(tdId);

                const tdScore = document.createElement("td");
                tdScore.textContent = Number(row.score).toFixed(5);
                tr.appendChild(tdScore);

                const tdFlag = document.createElement("td");
                const span = document.createElement("span");
                if (row.fraud_flag) {
                    span.className = "badge-true";
                    span.textContent = "FRAUD";
                } else {
                    span.className = "badge-false";
                    span.textContent = "OK";
                }
                tdFlag.appendChild(span);
                tr.appendChild(tdFlag);

                const tdTs = document.createElement("td");
                tdTs.textContent = row.created_at;
                tr.appendChild(tdTs);

                tbody.appendChild(tr);
            }
        } catch (e) {
            console.error("Failed to refresh table:", e);
        }
    }

    function autoRefresh() {
        refreshHistogram();
        refreshTable();
    }

    document.addEventListener("DOMContentLoaded", function () {
        autoRefresh();
        setInterval(autoRefresh, 2000);  // каждые 2 секунды
    });
</script>
</body>
</html>
"""

def get_db_conn():
    return psycopg2.connect(POSTGRES_DSN)

def fetch_latest_fraud(limit: int = 10):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT transaction_id, score, fraud_flag, created_at
        FROM fraud_scores
        WHERE fraud_flag = TRUE
        ORDER BY created_at DESC
        LIMIT %s
        """,
        (limit,),
    )
    rows = [
        {
            "transaction_id": r[0],
            "score": r[1],
            "fraud_flag": r[2],
            "created_at": r[3].isoformat() if r[3] is not None else None,
        }
        for r in cur.fetchall()
    ]
    cur.close()
    conn.close()
    return rows

def fetch_scores(mode: str):
    conn = get_db_conn()
    cur = conn.cursor()
    if mode == "all":
        cur.execute("SELECT score FROM fraud_scores ORDER BY created_at ASC")
    else:
        cur.execute(
            "SELECT score FROM fraud_scores ORDER BY created_at DESC LIMIT 100"
        )
    scores = [r[0] for r in cur.fetchall()]
    cur.close()
    conn.close()
    return scores

@app.route("/")
def dashboard():
    mode = request.args.get("mode", "last100")
    if mode not in ("last100", "all"):
        mode = "last100"

    latest_fraud = fetch_latest_fraud()
    return render_template_string(
        HTML_TEMPLATE,
        latest_fraud=latest_fraud,
        current_mode=mode,
        ts=0,
    )

@app.route("/api/latest_fraud")
def api_latest_fraud():
    latest_fraud = fetch_latest_fraud()
    return jsonify({"latest_fraud": latest_fraud})

@app.route("/histogram.png")
def histogram_png():
    mode = request.args.get("mode", "last100")
    if mode not in ("last100", "all"):
        mode = "last100"

    scores = fetch_scores(mode)

    plt.figure(figsize=(4, 3))
    if scores:
        counts, bins, patches = plt.hist(scores, bins=20)
        if mode == "all":
            plt.yscale("log")
            title = "All time scores (log scale)"
            ylabel = "Count (log)"
        else:
            title = "Last 100 scores"
            ylabel = "Count"
        plt.title(title)
        plt.xlabel("Score")
        plt.ylabel(ylabel)
    else:
        plt.text(0.5, 0.5, "No data yet", ha="center", va="center")
        plt.axis("off")

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png")
    plt.close()
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="image/png")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
