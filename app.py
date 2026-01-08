print("🚀 Starting Flask app...")

from flask import Flask, render_template, request, redirect, url_for, flash, session
from pyngrok import ngrok
import json
from pathlib import Path
from werkzeug.utils import secure_filename
from docxtpl import DocxTemplate
from datetime import date
from docx2pdf import convert
from flask import send_from_directory

# ======================
# CONFIG
# ======================
ADMIN_PASSWORD = "admin123"

app = Flask(__name__)
app.secret_key = "aivancity-secret-key"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "students.json"
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ======================
# ROUTES
# ======================

@app.route("/")
def index():
    return render_template("form.html")

@app.route("/submit", methods=["POST"])
def submit():
    # Handle file upload
    uploaded_file = request.files["document"]
    filename = secure_filename(uploaded_file.filename)
    uploaded_file.save(UPLOAD_FOLDER / filename)

    # Collect form data
    student_data = {
        "full_name": request.form["full_name"],
        "dob": request.form["dob"],
        "email": request.form["email"],
        "phone": request.form["phone"],
        "nationality": request.form["nationality"],
        "program": request.form["program"],
        "academic_year": request.form["academic_year"],
        "address": request.form["address"],
        "uploaded_document": filename
    }

    students = []
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            students = json.load(f)

    students.append(student_data)

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(students, f, indent=4)

    flash("✅ Student registered successfully!")
    return redirect(url_for("index"))

# ======================
# ADMIN
# ======================

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["password"] == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            flash("❌ Incorrect admin password")

    return render_template("admin_login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    students = []
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            students = json.load(f)

    return render_template("admin_dashboard.html", students=students)

@app.route("/admin/generate-certificates", methods=["POST"])
def generate_certificates():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    TEMPLATE_FILE = BASE_DIR / "templates" / "Certificate_Template.docx"
    OUTPUT_DOCX = BASE_DIR / "generated_certificates"
    OUTPUT_PDF = BASE_DIR / "generated_certificates_pdf"

    OUTPUT_DOCX.mkdir(exist_ok=True)
    OUTPUT_PDF.mkdir(exist_ok=True)

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        students = json.load(f)

    students= students[:25]

    for student in students:
        doc = DocxTemplate(TEMPLATE_FILE)

        context = {
            "student_name": student["full_name"],
            "date_of_birth": student["dob"],
            "place_of_birth": student["nationality"],
            "nationality": student["nationality"],
            "program_name": student["program"],
            "academic_year_level": "1st Year",
            "start_date": "2025-09-01",
            "academic_period": student["academic_year"],
            "issue_date": date.today().strftime("%Y-%m-%d")
        }

        doc.render(context)

        filename = f"Certificate_{student['full_name'].replace(' ', '_')}.docx"
        docx_path = OUTPUT_DOCX / filename
        pdf_path = OUTPUT_PDF / filename.replace(".docx", ".pdf")

        doc.save(docx_path)
       # convert(docx_path, pdf_path)

    return render_template(
        "admin_dashboard.html",
        message="🎉 Certificates (DOCX) generated successfully!"
    )


@app.route("/admin/generate-invoices", methods=["POST"])
def generate_invoices():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    TEMPLATE_FILE = BASE_DIR / "templates" / "Invoice_Template.docx"
    OUTPUT_DOCX = BASE_DIR / "generated_invoices"
    OUTPUT_DOCX.mkdir(exist_ok=True)

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        students = json.load(f)

    students = students[:50]  # 🔒 demo-safe batch size

    for index, student in enumerate(students, start=1):
        doc = DocxTemplate(TEMPLATE_FILE)

        context = {
            "student_name": student["full_name"],
            "student_address": student["address"],
            "invoice_number": f"INV-2026-{index:04d}",
            "invoice_date": date.today().strftime("%Y-%m-%d"),
            "academic_period": student["academic_year"],
            "tuition_amount": "9500 €"
        }

        doc.render(context)

        filename = f"Invoice_{student['full_name'].replace(' ', '_')}.docx"
        doc.save(OUTPUT_DOCX / filename)

    # Reload students for dashboard
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        students = json.load(f)

    return render_template(
        "admin_dashboard.html",
        students=students,
        message="🧾 Invoices generated successfully!"
    )

@app.route("/admin/download/<filename>")
def download_certificate(filename):
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    pdf_dir = BASE_DIR / "generated_certificates_pdf"
    return send_from_directory(pdf_dir, filename, as_attachment=True)

@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    flash("👋 Logged out successfully")
    return redirect(url_for("admin_login"))


# ======================
# RUN
# ======================

if __name__ == "__main__":
    public_url = ngrok.connect(5000)
    print("🌍 Public URL:", public_url)
    app.run()
