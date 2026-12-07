from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import mysql.connector
from dotenv import load_dotenv
import os
import re

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "class12-hospital-project")

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "hospital_db")
    )

NAME_PATTERN = re.compile(r"^[A-Za-z]+( [A-Za-z]+)*$")


def normalize_phone(raw):
    """Keep digits only; drop a leading 91 country code. Returns '' if invalid."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits if len(digits) == 10 else ""


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = " ".join(request.form.get("name", "").split())
        age_text = request.form.get("age", "").strip()
        months_text = request.form.get("age_months", "").strip()
        gender = request.form.get("gender", "").strip()
        phone = request.form.get("phone", "").strip()
        errors = []

        if not name or not NAME_PATTERN.match(name):
            errors.append("Full name must contain only alphabets (no numbers or special symbols).")

        age = None
        if not age_text.isdigit() or not 0 <= int(age_text) <= 120:
            errors.append("Age must be a whole number from 0 to 120.")
        else:
            age = int(age_text)

        age_months = None
        if age == 0:
            if not months_text.isdigit() or not 0 <= int(months_text) <= 11:
                errors.append("Please select the patient's age in months (0 to 11).")
            else:
                age_months = int(months_text)

        if gender not in ("Male", "Female", "Other"):
            errors.append("Please select a gender.")

        if not re.fullmatch(r"[0-9]{10}", phone):
            errors.append("Phone number must contain exactly 10 digits (numbers only).")

        if errors:
            return render_template("register.html", errors=errors, form=request.form)

        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO patients (name, age, age_months, gender, phone) VALUES (%s, %s, %s, %s, %s)",
            (name, age, age_months, gender, phone)
        )
        db.commit()
        cursor.close()
        db.close()

        flash("Patient registered successfully!")
        return redirect(url_for("register"))

    return render_template("register.html", errors=[], form={})

@app.route("/doctors")
def doctors():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM doctors ORDER BY doctor_id")
    doctor_list = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template("doctors.html", doctors=doctor_list)

@app.route("/appointment", methods=["GET", "POST"])
def appointment():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        patient_id = request.form.get("patient_id", "")
        doctor_id = request.form["doctor_id"]
        date = request.form["date"]
        time = request.form["time"]

        if not patient_id.isdigit():
            cursor.close()
            db.close()
            flash("Please find and select a patient using their phone number.")
            return redirect(url_for("appointment"))

        cursor.execute(
            """INSERT INTO appointments
               (patient_id, doctor_id, appointment_date, appointment_time)
               VALUES (%s, %s, %s, %s)""",
            (patient_id, doctor_id, date, time)
        )
        db.commit()
        cursor.close()
        db.close()

        flash("Appointment booked successfully!")
        return redirect(url_for("appointments"))

    cursor.execute("SELECT COUNT(*) AS total FROM patients")
    has_patients = cursor.fetchone()["total"] > 0

    cursor.execute("SELECT * FROM doctors ORDER BY doctor_id")
    doctor_list = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "appointment.html",
        has_patients=has_patients,
        doctors=doctor_list
    )


@app.route("/patients-by-phone")
def patients_by_phone():
    phone = normalize_phone(request.args.get("phone", ""))
    if not phone:
        return jsonify({"valid": False, "patients": []})

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        """SELECT patient_id, name, age, age_months, gender
           FROM patients
           WHERE REPLACE(REPLACE(REPLACE(phone, ' ', ''), '-', ''), '+', '') = %s
           ORDER BY name""",
        (phone,)
    )
    rows = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({"valid": True, "patients": rows})

@app.route("/appointments")
def appointments():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            a.appointment_id,
            p.name AS patient_name,
            d.name AS doctor_name,
            d.specialization,
            a.appointment_date,
            a.appointment_time
        FROM appointments a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        ORDER BY a.appointment_date, a.appointment_time
    """)

    appointment_list = cursor.fetchall()
    cursor.close()
    db.close()

    return render_template(
        "appointments.html",
        appointments=appointment_list
    )

@app.route("/cancel/<int:appointment_id>", methods=["POST"])
def cancel_appointment(appointment_id):
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM appointments WHERE appointment_id = %s",
        (appointment_id,)
    )
    db.commit()

    cursor.close()
    db.close()

    flash("Appointment cancelled successfully.")
    return redirect(url_for("appointments"))

@app.route("/search", methods=["GET", "POST"])
def search():
    patients = []
    searched = False

    if request.method == "POST":
        name = request.form["name"]
        searched = True

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM patients WHERE name LIKE %s",
            ("%" + name + "%",)
        )
        patients = cursor.fetchall()

        cursor.close()
        db.close()

    return render_template(
        "search.html",
        patients=patients,
        searched=searched
    )

@app.route("/patient/<int:patient_id>/delete", methods=["POST"])
def delete_patient(patient_id):
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM appointments WHERE patient_id = %s",
        (patient_id,)
    )
    appointment_count = cursor.fetchone()[0]

    if appointment_count:
        cursor.close()
        db.close()
        flash(
            "This patient cannot be deleted because they have "
            f"{appointment_count} appointment(s). Cancel the appointments first.",
            "warning"
        )
        return redirect(url_for("search"))

    cursor.execute(
        "DELETE FROM patients WHERE patient_id = %s",
        (patient_id,)
    )
    db.commit()
    deleted = cursor.rowcount
    cursor.close()
    db.close()

    if deleted:
        flash("Patient record deleted successfully.", "success")
    else:
        flash("Patient record was not found.", "warning")

    return redirect(url_for("search"))

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "1") == "1")
