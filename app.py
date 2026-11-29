from flask import Flask, render_template, request, redirect, url_for, jsonify
import hashlib
import time
import json
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.colors import gray

app = Flask(__name__)

# ========== PAYONEER 支付配置（你后续在这里填自己的链接）==========
PAYONEER_PAY_LINK = "https://payoneer.com/your-payment-link-here"
PRICE_PER_REPORT = 25
ADMIN_NOTIFY_EMAIL = "your-email@xxx.com"
# ==============================================================

TASK_DIR = "./tasks"
os.makedirs(TASK_DIR, exist_ok=True)

def save_report_task(report_id, data):
    path = os.path.join(TASK_DIR, f"{report_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)

def load_report_task(report_id):
    path = os.path.join(TASK_DIR, f"{report_id}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def build_log_appendix_pdf(log_data, out_path, report_id):
    raw_log_bytes = str(log_data).encode("utf-8")
    log_hash = hashlib.sha256(raw_log_bytes).hexdigest()
    aircraft_model = log_data.get("aircraft_model", "Unidentified Model")
    sn = log_data.get("serial_number", "N/A")

    c = canvas.Canvas(out_path, pagesize=A4)
    width, height = A4

    # 页眉：机型、SN、报告ID、哈希
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, height - 40, f"Flight Log Appendix | Aircraft: {aircraft_model} | SN: {sn}")
    c.setFont("Helvetica", 8)
    c.drawString(40, height - 55, f"Report ID: {report_id} | SHA256: {log_hash}")
    c.drawString(40, height - 70, "NOTICE: This document is RAW flight data appendix. It contains NO accident conclusion or liability judgement.")

    # 溯源浅色水印
    c.setFillColor(gray)
    c.setFont("Helvetica", 40)
    c.rotate(45)
    c.drawString(200, -100, f"APPENDIX {report_id} | {log_hash[:16]}")
    c.rotate(-45)
    c.setFillColorRGB(0,0,0)

    # 标准化字段块
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, height - 100, "1. Basic Flight Metadata")
    y_pos = height - 120
    basic_fields = [
        ("Takeoff Location", log_data.get("takeoff_gps", "N/A")),
        ("Flight Start Time", log_data.get("start_time", "N/A")),
        ("Flight End Time", log_data.get("end_time", "N/A")),
        ("Battery Count", log_data.get("battery_count", "N/A")),
        ("Firmware Version", log_data.get("firmware", "N/A"))
    ]
    for k,v in basic_fields:
        c.setFont("Helvetica",9)
        c.drawString(50, y_pos, f"{k}: {v}")
        y_pos -=16

    # 【保留你原有轨迹、告警绘图逻辑，在这后面继续放你原来的代码】
    # 你原来画轨迹、告警列表的代码放在这里，不要删掉
    c.save()
    return log_hash

@app.route('/')
def index():
    return render_template("index.html")

@app.route('/pricing')
def pricing():
    return render_template("pricing.html")

@app.route("/checkout/<report_id>")
def checkout(report_id):
    task = load_report_task(report_id)
    if not task:
        return "Report task not found",404
    return render_template("checkout.html",
                           report_id=report_id,
                           price=PRICE_PER_REPORT,
                           pay_link=PAYONEER_PAY_LINK,
                           admin_email=ADMIN_NOTIFY_EMAIL)

@app.route("/activate/<report_id>")
def activate_report(report_id):
    task = load_report_task(report_id)
    if not task:
        return "Task not found",404
    task["paid"] = True
    save_report_task(report_id, task)
    return f"✅ Report {report_id} activated, user can download now."

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=False)
