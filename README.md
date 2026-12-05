# Hospital / Clinic Appointment Booking System

A simple Class 12-level project made using **Python, Flask, HTML, CSS and MySQL**.

## Features

- Patient registration
- Doctor list
- Appointment booking
- View appointments
- Cancel appointments
- Patient search
- MySQL database

## Technologies Used

- Python
- Flask
- MySQL
- HTML
- CSS

## 1. Install Python

Install Python from the official Python website.

Check installation:

```bash
python --version
```

## 2. Install MySQL

Install MySQL Server and MySQL Workbench.

Remember your MySQL username and password.

## 3. Create the database

Open MySQL Workbench.

Open `hospital.sql`, copy/run the complete file.

It creates:

- `hospital_db`
- `patients`
- `doctors`
- `appointments`

## 4. Create a virtual environment (recommended)

Open Command Prompt/Terminal inside the project folder:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

## 5. Install Python packages

```bash
pip install -r requirements.txt
```

## 6. Configure the database

Make a copy of `.env.example` and rename it to:

```text
.env
```

Open `.env` and enter your MySQL password.

Example:

```text
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=hospital_db
SECRET_KEY=my-project-key
```

Do NOT upload `.env` to GitHub.

## 7. Run the project

```bash
python app.py
```

You should see a local address such as:

```text
http://127.0.0.1:5000
```

Open it in your browser.

## 8. GitHub Upload

Create a new repository on GitHub.

Inside the project folder, run:

```bash
git init
git add .
git commit -m "Initial hospital appointment system"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

The `.gitignore` file prevents your `.env` and Python cache files from being uploaded.

## Project Structure

```text
hospital-appointment-system/
│
├── app.py
├── hospital.sql
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── register.html
│   ├── doctors.html
│   ├── appointment.html
│   ├── appointments.html
│   └── search.html
│
└── static/
    └── style.css
```

## Educational Note

This project is intentionally kept simple for a school-level project. Flask is used as a small bridge between Python and HTML, while MySQL handles storing and retrieving data.

## Deploying on Render (free)

1. Create a free MySQL database (TiDB Cloud or Aiven). Note host, port, user, password, database name.
2. Run `hospital_cloud.sql` in that database's SQL console (it has no CREATE DATABASE / USE lines).
3. Push this project to GitHub (do not upload your `.env`).
4. On render.com: New -> Web Service -> pick the repo.
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
5. Add environment variables: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`, `FLASK_DEBUG=0`.
