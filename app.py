from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import mysql.connector
from dotenv import load_dotenv
import os
import re
import datetime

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

PHONE_EXISTS_MESSAGE = "Patient record exists. A patient is already registered with this phone number."
NAME_PATTERN = re.compile(r"^[A-Za-z]+( [A-Za-z]+)*$")


def normalize_phone(raw):
    """Keep digits only; drop a leading 91 country code. Returns '' if invalid."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits if len(digits) == 10 else ""


DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def to_minutes(value):
    """Convert a TIME value (timedelta, time or 'HH:MM[:SS]' text) to minutes after midnight."""
    if value is None:
        return None
    if hasattr(value, "total_seconds"):
        return int(value.total_seconds() // 60)
    if hasattr(value, "hour"):
        return value.hour * 60 + value.minute
    parts = str(value).split(":")
    return int(parts[0]) * 60 + int(parts[1])


def clock_label(minutes):
    hour, minute = divmod(minutes, 60)
    suffix = "AM" if hour < 12 else "PM"
    return f"{hour % 12 or 12}:{minute:02d} {suffix}"


def days_label(days):
    """['Mon','Tue','Wed','Fri'] -> 'Mon-Wed, Fri'."""
    idx = sorted(DAY_NAMES.index(d) for d in days)
    groups, run = [], []
    for i in idx:
        if run and i == run[-1] + 1:
            run.append(i)
        else:
            if run:
                groups.append(run)
            run = [i]
    if run:
        groups.append(run)
    parts = []
    for g in groups:
        if len(g) >= 3:
            parts.append(f"{DAY_NAMES[g[0]]}\u2013{DAY_NAMES[g[-1]]}")
        else:
            parts.extend(DAY_NAMES[i] for i in g)
    return ", ".join(parts)


def add_schedule(doctor):
    """Add display and validation fields describing the doctor's availability."""
    days = [d.strip() for d in (doctor.get("available_days") or "").split(",") if d.strip() in DAY_NAMES]
    start = to_minutes(doctor.get("start_time"))
    end = to_minutes(doctor.get("end_time"))
    doctor["days_list"] = days
    doctor["has_schedule"] = bool(days) and start is not None and end is not None
    if doctor["has_schedule"]:
        doctor["days_label"] = days_label(days)
        doctor["hours_label"] = f"{clock_label(start)} \u2013 {clock_label(end)}"
        doctor["start_str"] = f"{start // 60:02d}:{start % 60:02d}"
        doctor["end_str"] = f"{end // 60:02d}:{end % 60:02d}"
        doctor["start_min"], doctor["end_min"] = start, end
    return doctor


SLOT_MINUTES = 15
BOOKING_WINDOW_DAYS = 30
CLINIC_TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30))  # India time


def clinic_now():
    return datetime.datetime.now(CLINIC_TZ)


def booked_slots(cursor, doctor_id, first_day, last_day):
    """Set of (date, minutes) already booked for this doctor in the date range."""
    cursor.execute(
        """SELECT appointment_date, appointment_time FROM appointments
           WHERE doctor_id = %s AND appointment_date BETWEEN %s AND %s""",
        (doctor_id, first_day, last_day)
    )
    taken = set()
    for row in cursor.fetchall():
        day = row["appointment_date"]
        if isinstance(day, str):
            day = datetime.date.fromisoformat(day)
        taken.add((day, to_minutes(row["appointment_time"])))
    return taken


CLASH_MESSAGE = ("This patient already has an appointment at that time. A patient can have another "
                 "appointment only if it is at least 15 minutes apart from their existing appointments.")


def patient_appointments(cursor, patient_id, first_day, last_day):
    """{date: [minutes, ...]} of all appointments this patient has with any doctor."""
    cursor.execute(
        """SELECT appointment_date, appointment_time FROM appointments
           WHERE patient_id = %s AND appointment_date BETWEEN %s AND %s""",
        (patient_id, first_day, last_day)
    )
    booked = {}
    for row in cursor.fetchall():
        day = row["appointment_date"]
        if isinstance(day, str):
            day = datetime.date.fromisoformat(day)
        booked.setdefault(day, []).append(to_minutes(row["appointment_time"]))
    return booked


def clashes_with(minute, other_minutes):
    """True if the slot is less than 15 minutes from any of the patient's other appointments."""
    return any(abs(minute - other) < SLOT_MINUTES for other in other_minutes)


def free_slots(doctor, day, taken, now):
    """Open 15-minute slots (minutes after midnight) for a doctor on a given day."""
    if not doctor["has_schedule"] or DAY_NAMES[day.weekday()] not in doctor["days_list"]:
        return []
    now_minutes = now.hour * 60 + now.minute
    slots = []
    for minute in range(doctor["start_min"], doctor["end_min"], SLOT_MINUTES):
        if (day, minute) in taken:
            continue
        if day == now.date() and minute <= now_minutes:
            continue
        slots.append(minute)
    return slots


@app.route("/")
def intro():
    return render_template("intro.html")


@app.route("/home")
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

        # Only the phone number must be unique; every other field may repeat.
        cursor.execute(
            """SELECT 1 FROM patients
               WHERE REPLACE(REPLACE(REPLACE(phone, ' ', ''), '-', ''), '+', '') = %s
               LIMIT 1""",
            (phone,)
        )
        exists = cursor.fetchone() is not None

        if not exists:
            try:
                cursor.execute(
                    "INSERT INTO patients (name, age, age_months, gender, phone) VALUES (%s, %s, %s, %s, %s)",
                    (name, age, age_months, gender, phone)
                )
                db.commit()
            except mysql.connector.IntegrityError:
                # Someone registered the same phone number a moment ago
                db.rollback()
                exists = True

        cursor.close()
        db.close()

        if exists:
            return render_template("register.html", errors=[PHONE_EXISTS_MESSAGE], form=request.form)

        flash("Patient registered successfully!")
        return redirect(url_for("register"))

    return render_template("register.html", errors=[], form={})

@app.route("/doctors")
def doctors():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM doctors ORDER BY doctor_id")
    doctor_list = [add_schedule(d) for d in cursor.fetchall()]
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
            flash("Please find and select a patient using their phone number.", "warning")
            return redirect(url_for("appointment"))

        cursor.execute("SELECT * FROM doctors WHERE doctor_id = %s", (doctor_id,))
        doctor = cursor.fetchone()
        if not doctor:
            cursor.close()
            db.close()
            flash("Please choose a valid doctor.", "warning")
            return redirect(url_for("appointment"))

        add_schedule(doctor)
        try:
            day = datetime.date.fromisoformat(date)
            minutes = to_minutes(time)
        except (ValueError, IndexError):
            cursor.close()
            db.close()
            flash("Please choose a valid date and time slot.", "warning")
            return redirect(url_for("appointment"))

        now = clinic_now()
        problem = None
        if not doctor["has_schedule"]:
            problem = f"{doctor['name']} has no consultation schedule set yet."
        elif day < now.date():
            problem = "That date has already passed. Please choose an upcoming date."
        elif DAY_NAMES[day.weekday()] not in doctor["days_list"]:
            problem = (f"{doctor['name']} is not available on {DAY_NAMES[day.weekday()]}. "
                       f"Available: {doctor['days_label']}.")
        elif minutes not in free_slots(doctor, day, booked_slots(cursor, doctor_id, day, day), now):
            problem = ("That time slot is not available (already booked, outside consultation hours "
                       "or in the past). Please choose another slot.")
        elif clashes_with(minutes, patient_appointments(cursor, patient_id, day, day).get(day, [])):
            problem = CLASH_MESSAGE
        if problem:
            cursor.close()
            db.close()
            flash(problem, "warning")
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
    doctor_list = [add_schedule(d) for d in cursor.fetchall()]

    cursor.close()
    db.close()

    return render_template(
        "appointment.html",
        has_patients=has_patients,
        doctors=doctor_list
    )


@app.route("/doctor-availability")
def doctor_availability():
    doctor_id = request.args.get("doctor_id", "")
    if not doctor_id.isdigit():
        return jsonify({"dates": []})

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM doctors WHERE doctor_id = %s", (doctor_id,))
    doctor = cursor.fetchone()
    if not doctor:
        cursor.close()
        db.close()
        return jsonify({"dates": []})

    add_schedule(doctor)
    now = clinic_now()
    today = now.date()
    last_day = today + datetime.timedelta(days=BOOKING_WINDOW_DAYS - 1)
    taken = booked_slots(cursor, doctor_id, today, last_day)
    patient_id = request.args.get("patient_id", "")
    patient_booked = (patient_appointments(cursor, patient_id, today, last_day)
                      if patient_id.isdigit() else {})
    cursor.close()
    db.close()

    dates = []
    hidden_for_patient = False
    for offset in range(BOOKING_WINDOW_DAYS):
        day = today + datetime.timedelta(days=offset)
        slots = free_slots(doctor, day, taken, now)
        if patient_booked.get(day):
            kept = [m for m in slots if not clashes_with(m, patient_booked[day])]
            hidden_for_patient = hidden_for_patient or len(kept) != len(slots)
            slots = kept
        if slots:
            dates.append({
                "value": day.isoformat(),
                "label": f"{DAY_NAMES[day.weekday()]}, {day.day} {day.strftime('%b %Y')}",
                "slots": [{"value": f"{m // 60:02d}:{m % 60:02d}", "label": clock_label(m)} for m in slots],
            })
    return jsonify({"dates": dates, "scheduled": doctor["has_schedule"],
                    "hidden_for_patient": hidden_for_patient})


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
            a.appointment_time,
            COALESCE(a.attendance, 'Pending') AS attendance
        FROM appointments a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        WHERE COALESCE(a.attendance, 'Pending') = 'Pending'
        ORDER BY a.appointment_date, a.appointment_time
    """)

    appointment_list = cursor.fetchall()
    cursor.close()
    db.close()

    return render_template(
        "appointments.html",
        appointments=appointment_list
    )

ATTENDANCE_OPTIONS = ("Pending", "Attended", "Did not attend")


@app.route("/appointment/<int:appointment_id>/attendance", methods=["POST"])
def mark_attendance(appointment_id):
    status = request.form.get("status", "")
    if status not in ATTENDANCE_OPTIONS:
        flash("Invalid attendance status.", "warning")
        return redirect(url_for("appointments"))

    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE appointments SET attendance = %s WHERE appointment_id = %s",
        (status, appointment_id)
    )
    db.commit()
    cursor.close()
    db.close()

    if status == "Pending":
        flash("Attendance reset to pending.")
    else:
        flash(f"Marked as: {status}. The appointment has moved to the patient's appointment history.")
    return redirect(url_for("appointments"))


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
    history = {}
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

        if patients:
            placeholders = ", ".join(["%s"] * len(patients))
            cursor.execute(
                f"""SELECT a.patient_id, a.appointment_date, a.appointment_time,
                           d.name AS doctor_name, d.specialization,
                           COALESCE(a.attendance, 'Pending') AS attendance
                    FROM appointments a
                    JOIN doctors d ON a.doctor_id = d.doctor_id
                    WHERE a.patient_id IN ({placeholders})
                    ORDER BY a.appointment_date DESC, a.appointment_time DESC""",
                tuple(p["patient_id"] for p in patients)
            )
            for row in cursor.fetchall():
                day = row["appointment_date"]
                if isinstance(day, str):
                    day = datetime.date.fromisoformat(day)
                row["date_label"] = f"{day.day} {day.strftime('%b %Y')}"
                row["time_label"] = clock_label(to_minutes(row["appointment_time"]))
                history.setdefault(row["patient_id"], []).append(row)

        cursor.close()
        db.close()

    summary = {
        pid: {
            "attended": sum(1 for r in rows if r["attendance"] == "Attended"),
            "missed": sum(1 for r in rows if r["attendance"] == "Did not attend"),
            "pending": sum(1 for r in rows if r["attendance"] not in ("Attended", "Did not attend")),
        }
        for pid, rows in history.items()
    }

    return render_template(
        "search.html",
        patients=patients,
        searched=searched,
        history=history,
        summary=summary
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
