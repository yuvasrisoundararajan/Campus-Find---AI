from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from pathlib import Path
import sqlite3, os, re
from datetime import datetime, date

# CampusFind AI: educational prototype. Do not use real sensitive personal data.
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "campusfind.db"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "development-only-change-me")
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_type TEXT NOT NULL CHECK(report_type IN ('lost','found')),
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            event_date TEXT NOT NULL,
            photo TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT NOT NULL
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            claimant_note TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL,
            FOREIGN KEY(report_id) REFERENCES reports(id)
        )
        """)
        count = con.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
        if count == 0:
            samples = [
                ("found","Black water bottle","Bottle","Matte black bottle with a small silver sticker","Central library","2026-12-09",None,"open",datetime.now().isoformat(timespec="seconds")),
                ("found","Blue notebook","Books & stationery","A5 blue notebook with a plain cover","Block A classroom","2026-12-10",None,"open",datetime.now().isoformat(timespec="seconds")),
                ("found","USB drive","Electronics","Small silver USB flash drive","Computer laboratory","2026-12-08",None,"open",datetime.now().isoformat(timespec="seconds")),
            ]
            con.executemany("""
            INSERT INTO reports(report_type,item_name,category,description,location,event_date,photo,status,created_at)
            VALUES(?,?,?,?,?,?,?,?,?)
            """, samples)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def tokenize(s):
    return set(re.findall(r"[a-z0-9]+", (s or "").lower()))

def text_similarity(a, b):
    # Lightweight word-overlap similarity for a no-API classroom demo.
    # It is an AI-inspired baseline, not a trained vision model.
    ta, tb = tokenize(a), tokenize(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)

def score_match(lost, found):
    text_a = f"{lost['item_name']} {lost['category']} {lost['description']}"
    text_b = f"{found['item_name']} {found['category']} {found['description']}"
    text_score = text_similarity(text_a, text_b)
    category_score = 1.0 if lost["category"].lower() == found["category"].lower() else 0.0
    location_score = 1.0 if lost["location"].lower() == found["location"].lower() else 0.0
    try:
        days = abs((date.fromisoformat(lost["event_date"]) - date.fromisoformat(found["event_date"])).days)
        date_score = max(0.0, 1.0 - days / 8.0)
    except ValueError:
        date_score = 0.0
    # Weighted score: description 50%, category 20%, location 20%, date 10%.
    score = 0.50 * text_score + 0.20 * category_score + 0.20 * location_score + 0.10 * date_score
    reasons = []
    if text_score >= 0.15: reasons.append("descriptions share words or details")
    if category_score: reasons.append("same item category")
    if location_score: reasons.append("same reported location")
    if date_score >= 0.5: reasons.append("dates are relatively close")
    return score, reasons or ["limited information in common"]

def get_matches(report):
    opposite = "found" if report["report_type"] == "lost" else "lost"
    with db() as con:
        candidates = con.execute(
            "SELECT * FROM reports WHERE report_type=? AND status='open' AND id<>?",
            (opposite, report["id"])
        ).fetchall()
    results = []
    for candidate in candidates:
        score, reasons = score_match(report, candidate)
        results.append((candidate, score, reasons))
    return sorted(results, key=lambda x: x[1], reverse=True)[:5]

@app.route("/")
def index():
    with db() as con:
        lost_count = con.execute("SELECT COUNT(*) FROM reports WHERE report_type='lost'").fetchone()[0]
        found_count = con.execute("SELECT COUNT(*) FROM reports WHERE report_type='found'").fetchone()[0]
        open_reports = con.execute("SELECT * FROM reports WHERE status='open' ORDER BY id DESC LIMIT 8").fetchall()
        claims = con.execute("""
            SELECT claims.*, reports.item_name FROM claims
            JOIN reports ON claims.report_id=reports.id ORDER BY claims.id DESC LIMIT 5
        """).fetchall()
    return render_template("index.html", lost_count=lost_count, found_count=found_count,
                           reports=open_reports, claims=claims)

@app.route("/report", methods=["GET", "POST"])
def report():
    if request.method == "POST":
        report_type = request.form.get("report_type", "")
        item_name = request.form.get("item_name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        event_date = request.form.get("event_date", "").strip()
        photo_name = None
        photo = request.files.get("photo")
        if report_type not in ("lost", "found") or not all([item_name, category, description, location, event_date]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("report"))
        if photo and photo.filename:
            if not allowed_file(photo.filename):
                flash("Use a PNG, JPG, JPEG or WEBP image.", "error")
                return redirect(url_for("report"))
            safe = secure_filename(photo.filename)
            photo_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe}"
            photo.save(UPLOAD_DIR / photo_name)
        with db() as con:
            cur = con.execute("""
                INSERT INTO reports(report_type,item_name,category,description,location,event_date,photo,status,created_at)
                VALUES(?,?,?,?,?,?,?,?,?)
            """, (report_type, item_name, category, description, location, event_date,
                  photo_name, "open", datetime.now().isoformat(timespec="seconds")))
            new_id = cur.lastrowid
            row = con.execute("SELECT * FROM reports WHERE id=?", (new_id,)).fetchone()
        flash("Report submitted. Possible matches are shown below.", "success")
        return redirect(url_for("matches", report_id=new_id))
    return render_template("report.html", today=date.today().isoformat())

@app.route("/matches/<int:report_id>")
def matches(report_id):
    with db() as con:
        report = con.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    if not report:
        flash("Report not found.", "error")
        return redirect(url_for("index"))
    results = get_matches(report)
    return render_template("matches.html", report=report, results=results)

@app.route("/claim/<int:report_id>", methods=["GET", "POST"])
def claim(report_id):
    with db() as con:
        item = con.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    if not item:
        flash("Item not found.", "error")
        return redirect(url_for("index"))
    if request.method == "POST":
        note = request.form.get("claimant_note", "").strip()
        if len(note) < 10:
            flash("Please add a little more information for verification.", "error")
            return redirect(url_for("claim", report_id=report_id))
        with db() as con:
            con.execute("INSERT INTO claims(report_id,claimant_note,status,created_at) VALUES(?,?,?,?)",
                        (report_id, note, "pending", datetime.now().isoformat(timespec="seconds")))
        flash("Claim request recorded as pending. Please verify ownership with campus staff.", "success")
        return redirect(url_for("index"))
    return render_template("claim.html", item=item)

@app.route("/reports")
def reports():
    kind = request.args.get("type", "")
    with db() as con:
        if kind in ("lost", "found"):
            rows = con.execute("SELECT * FROM reports WHERE report_type=? ORDER BY id DESC", (kind,)).fetchall()
        else:
            rows = con.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    return render_template("reports.html", reports=rows, kind=kind)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False) 
