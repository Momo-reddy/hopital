from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from dotenv import load_dotenv
import os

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

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        gender = request.form["gender"]
        phone = request.form["phone"]

        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO patients (name, age, gender, phone) VALUES (%s, %s, %s, %s)",
            (name, age, gender, phone)
        )
        db.commit()
        cursor.close()
        db.close()

        flash("Patient registered successfully!")
        return redirect(url_for("register"))

    return render_template("register.html")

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
        patient_id = request.form["patient_id"]
        doctor_id = request.form["doctor_id"]
        date = request.form["date"]
        time = request.form["time"]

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

    cursor.execute("SELECT * FROM patients ORDER BY patient_id")
    patients = cursor.fetchall()

    cursor.execute("SELECT * FROM doctors ORDER BY doctor_id")
    doctor_list = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "appointment.html",
        patients=patients,
        doctors=doctor_list
    )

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
