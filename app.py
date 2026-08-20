import os

from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "job-management-secret-key"
)

DB_CONFIG = {
    "host": os.environ.get("MYSQLHOST"),
    "port": int(os.environ.get("MYSQLPORT", 3306)),
    "user": os.environ.get("MYSQLUSER"),
    "password": os.environ.get("MYSQLPASSWORD"),
    "database": os.environ.get("MYSQLDATABASE")
}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def query(sql, params=(), fetch=True):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        if fetch:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = None
        return result
    finally:
        cursor.close()
        conn.close()

@app.route("/")
def index():
    stats = {
        "companies": query("SELECT COUNT(*) AS c FROM company")[0]["c"],
        "jobs": query("SELECT COUNT(*) AS c FROM job")[0]["c"],
        "applicants": query("SELECT COUNT(*) AS c FROM applicant")[0]["c"],
        "applications": query("SELECT COUNT(*) AS c FROM application")[0]["c"],
        "interviews": query("SELECT COUNT(*) AS c FROM interview")[0]["c"]
    }
    recent = query("""
        SELECT a.Application_ID, ap.Applicant_Name, j.Job_Title,
               c.Company_Name, a.Status, a.Apply_Date
        FROM application a
        JOIN applicant ap ON a.Applicant_ID = ap.Applicant_ID
        JOIN job j ON a.Job_ID = j.Job_ID
        JOIN company c ON j.Company_ID = c.Company_ID
        ORDER BY a.Application_ID DESC LIMIT 5
    """)
    return render_template("index.html", stats=stats, recent=recent)

@app.route("/companies")
def companies():
    rows = query("SELECT * FROM company ORDER BY Company_ID")
    return render_template("companies.html", rows=rows)

@app.route("/companies/add", methods=["POST"])
def add_company():
    try:
        query("""INSERT INTO company
                 (Company_ID, Company_Name, Location, Email, Phone)
                 VALUES (%s,%s,%s,%s,%s)""",
              (request.form["Company_ID"], request.form["Company_Name"],
               request.form.get("Location"), request.form.get("Email"),
               request.form.get("Phone")), False)
        flash("Company added successfully.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("companies"))

@app.route("/companies/delete/<int:id>", methods=["POST"])
def delete_company(id):
    try:
        query("DELETE FROM company WHERE Company_ID=%s", (id,), False)
        flash("Company deleted.", "success")
    except Error as e:
        flash(f"Cannot delete company: {e}", "danger")
    return redirect(url_for("companies"))

@app.route("/jobs")
def jobs():
    rows = query("""
        SELECT j.*, c.Company_Name
        FROM job j JOIN company c ON j.Company_ID=c.Company_ID
        ORDER BY j.Job_ID
    """)
    companies = query("SELECT Company_ID, Company_Name FROM company ORDER BY Company_Name")
    return render_template("jobs.html", rows=rows, companies=companies)

@app.route("/jobs/add", methods=["POST"])
def add_job():
    try:
        query("""INSERT INTO job
                 (Job_ID, Company_ID, Job_Title, Job_Type, Salary, Posted_Date)
                 VALUES (%s,%s,%s,%s,%s,%s)""",
              (request.form["Job_ID"], request.form["Company_ID"],
               request.form["Job_Title"], request.form.get("Job_Type"),
               request.form["Salary"], request.form["Posted_Date"]), False)
        flash("Job added successfully.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("jobs"))

@app.route("/jobs/delete/<int:id>", methods=["POST"])
def delete_job(id):
    try:
        query("DELETE FROM job WHERE Job_ID=%s", (id,), False)
        flash("Job deleted.", "success")
    except Error as e:
        flash(f"Cannot delete job: {e}", "danger")
    return redirect(url_for("jobs"))

@app.route("/applicants")
def applicants():
    rows = query("SELECT * FROM applicant ORDER BY Applicant_ID")
    return render_template("applicants.html", rows=rows)

@app.route("/applicants/add", methods=["POST"])
def add_applicant():
    try:
        query("""INSERT INTO applicant
                 (Applicant_ID, Applicant_Name, Email, Phone, Qualification, Skills)
                 VALUES (%s,%s,%s,%s,%s,%s)""",
              (request.form["Applicant_ID"], request.form["Applicant_Name"],
               request.form.get("Email"), request.form.get("Phone"),
               request.form.get("Qualification"), request.form.get("Skills")), False)
        flash("Applicant added successfully.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("applicants"))

@app.route("/applicants/delete/<int:id>", methods=["POST"])
def delete_applicant(id):
    try:
        query("DELETE FROM applicant WHERE Applicant_ID=%s", (id,), False)
        flash("Applicant deleted.", "success")
    except Error as e:
        flash(f"Cannot delete applicant: {e}", "danger")
    return redirect(url_for("applicants"))

@app.route("/applications")
def applications():
    rows = query("""
        SELECT a.*, j.Job_Title, c.Company_Name, ap.Applicant_Name
        FROM application a
        JOIN job j ON a.Job_ID=j.Job_ID
        JOIN company c ON j.Company_ID=c.Company_ID
        JOIN applicant ap ON a.Applicant_ID=ap.Applicant_ID
        ORDER BY a.Application_ID
    """)
    jobs = query("SELECT Job_ID, Job_Title FROM job ORDER BY Job_ID")
    applicants = query("SELECT Applicant_ID, Applicant_Name FROM applicant ORDER BY Applicant_ID")
    return render_template("applications.html", rows=rows, jobs=jobs, applicants=applicants)

@app.route("/applications/add", methods=["POST"])
def add_application():
    try:
        query("""INSERT INTO application
                 (Application_ID, Job_ID, Applicant_ID, Apply_Date, Status)
                 VALUES (%s,%s,%s,%s,%s)""",
              (request.form["Application_ID"], request.form["Job_ID"],
               request.form["Applicant_ID"], request.form["Apply_Date"],
               request.form["Status"]), False)
        flash("Application added successfully.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("applications"))

@app.route("/applications/status/<int:id>", methods=["POST"])
def update_application_status(id):
    try:
        query("UPDATE application SET Status=%s WHERE Application_ID=%s",
              (request.form["Status"], id), False)
        flash("Application status updated.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("applications"))

@app.route("/applications/delete/<int:id>", methods=["POST"])
def delete_application(id):
    try:
        query("DELETE FROM application WHERE Application_ID=%s", (id,), False)
        flash("Application deleted.", "success")
    except Error as e:
        flash(f"Cannot delete application: {e}", "danger")
    return redirect(url_for("applications"))

@app.route("/interviews")
def interviews():
    rows = query("""
        SELECT i.*, a.Applicant_ID, ap.Applicant_Name, j.Job_Title
        FROM interview i
        JOIN application a ON i.Application_ID=a.Application_ID
        JOIN applicant ap ON a.Applicant_ID=ap.Applicant_ID
        JOIN job j ON a.Job_ID=j.Job_ID
        ORDER BY i.Interview_ID
    """)
    applications = query("""
        SELECT a.Application_ID, ap.Applicant_Name, j.Job_Title
        FROM application a
        JOIN applicant ap ON a.Applicant_ID=ap.Applicant_ID
        JOIN job j ON a.Job_ID=j.Job_ID
        ORDER BY a.Application_ID
    """)
    return render_template("interviews.html", rows=rows, applications=applications)

@app.route("/interviews/add", methods=["POST"])
def add_interview():
    try:
        query("""INSERT INTO interview
                 (Interview_ID, Application_ID, Interview_Date, Interview_Time, Result)
                 VALUES (%s,%s,%s,%s,%s)""",
              (request.form["Interview_ID"], request.form["Application_ID"],
               request.form["Interview_Date"], request.form["Interview_Time"],
               request.form["Result"]), False)
        flash("Interview scheduled successfully.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("interviews"))

@app.route("/interviews/result/<int:id>", methods=["POST"])
def update_interview_result(id):
    try:
        query("UPDATE interview SET Result=%s WHERE Interview_ID=%s",
              (request.form["Result"], id), False)
        flash("Interview result updated.", "success")
    except Error as e:
        flash(f"Error: {e}", "danger")
    return redirect(url_for("interviews"))

@app.route("/interviews/delete/<int:id>", methods=["POST"])
def delete_interview(id):
    try:
        query("DELETE FROM interview WHERE Interview_ID=%s", (id,), False)
        flash("Interview deleted.", "success")
    except Error as e:
        flash(f"Cannot delete interview: {e}", "danger")
    return redirect(url_for("interviews"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))