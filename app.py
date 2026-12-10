import os
import re
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from mysql.connector import Error


# =========================================================
# FLASK APPLICATION
# =========================================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "job-management-secret-key"
)


# =========================================================
# DATABASE CONFIGURATION
# =========================================================

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "Dsk@2798",
    "database": "jobrecruitment"
}


# =========================================================
# BACKEND VALIDATION
# =========================================================

def valid_email(email):
    if not email:
        return True

    pattern = r'^[^@\s]+@[^@\s]+\.[^@\s]+$'
    return re.match(pattern, email) is not None


def valid_phone(phone):
    if not phone:
        return False

    return phone.isdigit() and 10 <= len(phone) <= 15


def valid_date(date_value):
    if not date_value:
        return False

    try:
        datetime.strptime(date_value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def valid_time(time_value):
    if not time_value:
        return False

    try:
        datetime.strptime(time_value, "%H:%M")
        return True
    except ValueError:
        return False


def valid_positive_int(value):
    if not value:
        return False

    return value.isdigit() and int(value) > 0


def valid_salary(value):
    if not value:
        return False

    try:
        salary = float(value)
        return salary >= 0
    except ValueError:
        return False


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():
    return mysql.connector.connect(
        **DB_CONFIG
    )


def query(sql, params=(), fetch=True):

    conn = get_db()

    cursor = conn.cursor(
        dictionary=True
    )

    try:

        cursor.execute(
            sql,
            params
        )

        if fetch:

            result = cursor.fetchall()

        else:

            conn.commit()

            result = None

        return result

    finally:

        cursor.close()
        conn.close()


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/")
def index():

    stats = {

        "companies": query(
            "SELECT COUNT(*) AS c FROM company"
        )[0]["c"],

        "jobs": query(
            "SELECT COUNT(*) AS c FROM job"
        )[0]["c"],

        "applicants": query(
            "SELECT COUNT(*) AS c FROM applicant"
        )[0]["c"],

        "applications": query(
            "SELECT COUNT(*) AS c FROM application"
        )[0]["c"],

        "interviews": query(
            "SELECT COUNT(*) AS c FROM interview"
        )[0]["c"]
    }

    recent = query("""
        SELECT
            a.Application_ID,
            ap.Applicant_Name,
            j.Job_Title,
            c.Company_Name,
            a.Status,
            a.Apply_Date

        FROM application a

        JOIN applicant ap
            ON a.Applicant_ID = ap.Applicant_ID

        JOIN job j
            ON a.Job_ID = j.Job_ID

        JOIN company c
            ON j.Company_ID = c.Company_ID

        ORDER BY a.Application_ID DESC

        LIMIT 5
    """)

    return render_template(
        "index.html",
        stats=stats,
        recent=recent
    )


# =========================================================
# COMPANIES
# =========================================================

@app.route("/companies")
def companies():

    rows = query("""
        SELECT *
        FROM company
        ORDER BY Company_ID
    """)

    return render_template(
        "companies.html",
        rows=rows
    )


# ---------------------------------------------------------
# ADD COMPANY
# ---------------------------------------------------------

@app.route("/companies/add", methods=["POST"])
def add_company():

    company_id = request.form.get(
        "Company_ID",
        ""
    ).strip()

    company_name = request.form.get(
        "Company_Name",
        ""
    ).strip()

    location = request.form.get(
        "Location",
        ""
    ).strip()

    email = request.form.get(
        "Email",
        ""
    ).strip()

    phone = request.form.get(
        "Phone",
        ""
    ).strip()


    if not valid_positive_int(company_id):

        flash(
            "Company ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("companies")
        )


    if not company_name:

        flash(
            "Company name is required.",
            "danger"
        )

        return redirect(
            url_for("companies")
        )


    if not valid_phone(phone):

        flash(
            "Phone must contain 10 to 15 digits.",
            "danger"
        )

        return redirect(
            url_for("companies")
        )


    if not valid_email(email):

        flash(
            "Please enter a valid email address.",
            "danger"
        )

        return redirect(
            url_for("companies")
        )


    try:

        query("""
            INSERT INTO company
            (
                Company_ID,
                Company_Name,
                Location,
                Email,
                Phone
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            int(company_id),
            company_name,
            location or None,
            email or None,
            phone
        ), False)


        flash(
            "Company added successfully.",
            "success"
        )

    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("companies")
    )


# ---------------------------------------------------------
# DELETE COMPANY
# ---------------------------------------------------------

@app.route(
    "/companies/delete/<int:id>",
    methods=["POST"]
)
def delete_company(id):

    conn = get_db()

    cursor = conn.cursor()

    try:

        cursor.execute("""
            DELETE i
            FROM interview i
            JOIN application a
                ON i.Application_ID = a.Application_ID
            JOIN job j
                ON a.Job_ID = j.Job_ID
            WHERE j.Company_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE a
            FROM application a
            JOIN job j
                ON a.Job_ID = j.Job_ID
            WHERE j.Company_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE FROM job
            WHERE Company_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE FROM company
            WHERE Company_ID = %s
        """, (id,))


        conn.commit()


        flash(
            "Company and related records deleted successfully.",
            "success"
        )

    except Error as e:

        conn.rollback()

        flash(
            f"Cannot delete company: {e}",
            "danger"
        )

    finally:

        cursor.close()
        conn.close()


    return redirect(
        url_for("companies")
    )


# =========================================================
# JOBS
# =========================================================

@app.route("/jobs")
def jobs():

    rows = query("""
        SELECT
            j.*,
            c.Company_Name

        FROM job j

        JOIN company c
            ON j.Company_ID = c.Company_ID

        ORDER BY j.Job_ID
    """)


    companies_list = query("""
        SELECT
            Company_ID,
            Company_Name

        FROM company

        ORDER BY Company_Name
    """)


    return render_template(
        "jobs.html",
        rows=rows,
        companies=companies_list
    )


# ---------------------------------------------------------
# ADD JOB
# ---------------------------------------------------------

@app.route("/jobs/add", methods=["POST"])
def add_job():

    job_id = request.form.get(
        "Job_ID",
        ""
    ).strip()

    company_id = request.form.get(
        "Company_ID",
        ""
    ).strip()

    job_title = request.form.get(
        "Job_Title",
        ""
    ).strip()

    job_type = request.form.get(
        "Job_Type",
        ""
    ).strip()

    salary = request.form.get(
        "Salary",
        ""
    ).strip()

    posted_date = request.form.get(
        "Posted_Date",
        ""
    ).strip()


    if not valid_positive_int(job_id):

        flash(
            "Job ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("jobs")
        )


    if not valid_positive_int(company_id):

        flash(
            "Company ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("jobs")
        )


    if not job_title:

        flash(
            "Job title is required.",
            "danger"
        )

        return redirect(
            url_for("jobs")
        )


    if not valid_salary(salary):

        flash(
            "Salary must be a valid number and cannot be negative.",
            "danger"
        )

        return redirect(
            url_for("jobs")
        )


    if not valid_date(posted_date):

        flash(
            "Please enter a valid posted date.",
            "danger"
        )

        return redirect(
            url_for("jobs")
        )


    try:

        query("""
            INSERT INTO job
            (
                Job_ID,
                Company_ID,
                Job_Title,
                Job_Type,
                Salary,
                Posted_Date
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            int(job_id),
            int(company_id),
            job_title,
            job_type or None,
            float(salary),
            posted_date
        ), False)


        flash(
            "Job added successfully.",
            "success"
        )

    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("jobs")
    )


# ---------------------------------------------------------
# DELETE JOB
# ---------------------------------------------------------

@app.route(
    "/jobs/delete/<int:id>",
    methods=["POST"]
)
def delete_job(id):

    conn = get_db()

    cursor = conn.cursor()

    try:

        cursor.execute("""
            DELETE i
            FROM interview i
            JOIN application a
                ON i.Application_ID = a.Application_ID
            WHERE a.Job_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE FROM application
            WHERE Job_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE FROM job
            WHERE Job_ID = %s
        """, (id,))


        conn.commit()


        flash(
            "Job and related records deleted successfully.",
            "success"
        )

    except Error as e:

        conn.rollback()

        flash(
            f"Cannot delete job: {e}",
            "danger"
        )

    finally:

        cursor.close()
        conn.close()


    return redirect(
        url_for("jobs")
    )


# =========================================================
# APPLICANTS
# =========================================================

@app.route("/applicants")
def applicants():

    rows = query("""
        SELECT *
        FROM applicant
        ORDER BY Applicant_ID
    """)


    return render_template(
        "applicants.html",
        rows=rows
    )


# ---------------------------------------------------------
# ADD APPLICANT
# ---------------------------------------------------------

@app.route("/applicants/add", methods=["POST"])
def add_applicant():

    applicant_id = request.form.get(
        "Applicant_ID",
        ""
    ).strip()

    applicant_name = request.form.get(
        "Applicant_Name",
        ""
    ).strip()

    email = request.form.get(
        "Email",
        ""
    ).strip()

    phone = request.form.get(
        "Phone",
        ""
    ).strip()

    qualification = request.form.get(
        "Qualification",
        ""
    ).strip()

    skills = request.form.get(
        "Skills",
        ""
    ).strip()


    if not valid_positive_int(applicant_id):

        flash(
            "Applicant ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("applicants")
        )


    if not applicant_name:

        flash(
            "Applicant name is required.",
            "danger"
        )

        return redirect(
            url_for("applicants")
        )


    if not valid_phone(phone):

        flash(
            "Phone must contain 10 to 15 digits.",
            "danger"
        )

        return redirect(
            url_for("applicants")
        )


    if not valid_email(email):

        flash(
            "Please enter a valid email address.",
            "danger"
        )

        return redirect(
            url_for("applicants")
        )


    try:

        query("""
            INSERT INTO applicant
            (
                Applicant_ID,
                Applicant_Name,
                Email,
                Phone,
                Qualification,
                Skills
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            int(applicant_id),
            applicant_name,
            email or None,
            phone,
            qualification or None,
            skills or None
        ), False)


        flash(
            "Applicant added successfully.",
            "success"
        )

    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("applicants")
    )


# ---------------------------------------------------------
# DELETE APPLICANT
# ---------------------------------------------------------

@app.route(
    "/applicants/delete/<int:id>",
    methods=["POST"]
)
def delete_applicant(id):

    conn = get_db()

    cursor = conn.cursor()

    try:

        cursor.execute("""
            DELETE i
            FROM interview i
            JOIN application a
                ON i.Application_ID = a.Application_ID
            WHERE a.Applicant_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE FROM application
            WHERE Applicant_ID = %s
        """, (id,))


        cursor.execute("""
            DELETE FROM applicant
            WHERE Applicant_ID = %s
        """, (id,))


        conn.commit()


        flash(
            "Applicant and related records deleted successfully.",
            "success"
        )

    except Error as e:

        conn.rollback()

        flash(
            f"Cannot delete applicant: {e}",
            "danger"
        )

    finally:

        cursor.close()
        conn.close()


    return redirect(
        url_for("applicants")
    )


# =========================================================
# APPLICATIONS
# =========================================================

@app.route("/applications")
def applications():

    # =====================================================
    # TEMPORARY DATABASE DEBUG TEST
    # =====================================================

    print("========== FLASK DATABASE TEST ==========")

    db_test = query(
        "SELECT DATABASE() AS db"
    )

    count_test = query("""
        SELECT COUNT(*) AS total
        FROM application
    """)

    app306_test = query("""
        SELECT
            Application_ID,
            Status
        FROM application
        WHERE Application_ID = 306
    """)

    print(
        "Flask database:",
        db_test[0]["db"]
    )

    print(
        "Flask application count:",
        count_test[0]["total"]
    )

    print(
        "Flask application 306:",
        app306_test
    )

    print("=========================================")


    # =====================================================
    # GET APPLICATIONS
    # =====================================================

    rows = query("""
        SELECT
            a.*,
            j.Job_Title,
            c.Company_Name,
            ap.Applicant_Name

        FROM application a

        JOIN job j
            ON a.Job_ID = j.Job_ID

        JOIN company c
            ON j.Company_ID = c.Company_ID

        JOIN applicant ap
            ON a.Applicant_ID = ap.Applicant_ID

        ORDER BY a.Application_ID
    """)


    jobs_list = query("""
        SELECT
            Job_ID,
            Job_Title

        FROM job

        ORDER BY Job_ID
    """)


    applicants_list = query("""
        SELECT
            Applicant_ID,
            Applicant_Name

        FROM applicant

        ORDER BY Applicant_ID
    """)


    return render_template(
        "applications.html",
        rows=rows,
        jobs=jobs_list,
        applicants=applicants_list
    )


# ---------------------------------------------------------
# ADD APPLICATION - PHASE 4 TRANSACTION
# ---------------------------------------------------------

@app.route(
    "/applications/add",
    methods=["POST"]
)
def add_application():

    application_id = request.form.get(
        "Application_ID",
        ""
    ).strip()

    job_id = request.form.get(
        "Job_ID",
        ""
    ).strip()

    applicant_id = request.form.get(
        "Applicant_ID",
        ""
    ).strip()

    apply_date = request.form.get(
        "Apply_Date",
        ""
    ).strip()

    status = request.form.get(
        "Status",
        ""
    ).strip()


    allowed_status = [
        "Applied",
        "Shortlisted",
        "Selected",
        "Rejected"
    ]


    # -----------------------------------------------------
    # VALIDATION
    # -----------------------------------------------------

    if not valid_positive_int(application_id):

        flash(
            "Application ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("applications")
        )


    if not valid_positive_int(job_id):

        flash(
            "Job ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("applications")
        )


    if not valid_positive_int(applicant_id):

        flash(
            "Applicant ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("applications")
        )


    if not valid_date(apply_date):

        flash(
            "Please enter a valid application date.",
            "danger"
        )

        return redirect(
            url_for("applications")
        )


    if status not in allowed_status:

        flash(
            "Invalid application status.",
            "danger"
        )

        return redirect(
            url_for("applications")
        )


    conn = None
    cursor = None


    try:

        # -------------------------------------------------
        # ONE CONNECTION FOR COMPLETE TRANSACTION
        # -------------------------------------------------

        conn = get_db()

        cursor = conn.cursor(
            dictionary=True
        )


        # Start transaction
        conn.start_transaction()


        # -------------------------------------------------
        # CHECK DUPLICATE APPLICATION
        # -------------------------------------------------

        cursor.execute(
            """
            SELECT
                Application_ID

            FROM application

            WHERE Job_ID = %s
              AND Applicant_ID = %s

            FOR UPDATE
            """,
            (
                int(job_id),
                int(applicant_id)
            )
        )


        existing_application = cursor.fetchone()


        if existing_application:

            conn.rollback()

            flash(
                "This applicant has already applied for this job.",
                "danger"
            )

            return redirect(
                url_for("applications")
            )


        # -------------------------------------------------
        # INSERT APPLICATION
        # -------------------------------------------------

        cursor.execute(
            """
            INSERT INTO application
            (
                Application_ID,
                Job_ID,
                Applicant_ID,
                Apply_Date,
                Status
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                int(application_id),
                int(job_id),
                int(applicant_id),
                apply_date,
                "Applied"
            )
        )


        # -------------------------------------------------
        # SAVEPOINT
        # -------------------------------------------------

        cursor.execute(
            "SAVEPOINT before_status_update"
        )


        # -------------------------------------------------
        # UPDATE STATUS
        # -------------------------------------------------

        cursor.execute(
            """
            UPDATE application

            SET Status = %s

            WHERE Application_ID = %s
            """,
            (
                status,
                int(application_id)
            )
        )


        # -------------------------------------------------
        # COMMIT
        # -------------------------------------------------

        conn.commit()


        flash(
            "Application added successfully.",
            "success"
        )


    except Error as e:

        if conn is not None:

            try:
                conn.rollback()
            except Exception:
                pass


        flash(
            f"Error: {e}",
            "danger"
        )


    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


    return redirect(
        url_for("applications")
    )


# ---------------------------------------------------------
# EDIT APPLICATION STATUS
# ---------------------------------------------------------

@app.route(
    "/applications/status/<int:id>",
    methods=["POST"]
)
def update_application_status(id):

    status = request.form.get(
        "Status",
        ""
    ).strip()


    allowed_status = [
        "Applied",
        "Shortlisted",
        "Selected",
        "Rejected"
    ]


    if status not in allowed_status:

        flash(
            "Invalid application status.",
            "danger"
        )

        return redirect(
            url_for("applications")
        )


    conn = None
    cursor = None


    try:

        conn = get_db()

        cursor = conn.cursor()


        cursor.execute(
            """
            UPDATE application

            SET Status = %s

            WHERE Application_ID = %s
            """,
            (
                status,
                id
            )
        )


        conn.commit()


        flash(
            "Application status updated successfully.",
            "success"
        )


    except Error as e:

        if conn is not None:

            try:
                conn.rollback()
            except Exception:
                pass


        flash(
            f"Error: {e}",
            "danger"
        )


    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


    return redirect(
        url_for("applications")
    )


# ---------------------------------------------------------
# DELETE APPLICATION
# ---------------------------------------------------------

@app.route(
    "/applications/delete/<int:id>",
    methods=["POST"]
)
def delete_application(id):

    conn = None
    cursor = None


    try:

        conn = get_db()

        cursor = conn.cursor()


        # Delete related interviews first

        cursor.execute(
            """
            DELETE FROM interview

            WHERE Application_ID = %s
            """,
            (id,)
        )


        # Delete application

        cursor.execute(
            """
            DELETE FROM application

            WHERE Application_ID = %s
            """,
            (id,)
        )


        conn.commit()


        flash(
            "Application and related records deleted successfully.",
            "success"
        )


    except Error as e:

        if conn is not None:

            try:
                conn.rollback()
            except Exception:
                pass


        flash(
            f"Cannot delete application: {e}",
            "danger"
        )


    finally:

        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


    return redirect(
        url_for("applications")
    )


# =========================================================
# INTERVIEWS
# =========================================================

@app.route("/interviews")
def interviews():

    rows = query("""
        SELECT
            i.*,
            a.Applicant_ID,
            ap.Applicant_Name,
            j.Job_Title

        FROM interview i

        JOIN application a
            ON i.Application_ID = a.Application_ID

        JOIN applicant ap
            ON a.Applicant_ID = ap.Applicant_ID

        JOIN job j
            ON a.Job_ID = j.Job_ID

        ORDER BY i.Interview_ID
    """)


    applications_list = query("""
        SELECT
            a.Application_ID,
            ap.Applicant_Name,
            j.Job_Title

        FROM application a

        JOIN applicant ap
            ON a.Applicant_ID = ap.Applicant_ID

        JOIN job j
            ON a.Job_ID = j.Job_ID

        ORDER BY a.Application_ID
    """)


    return render_template(
        "interviews.html",
        rows=rows,
        applications=applications_list
    )


# ---------------------------------------------------------
# ADD INTERVIEW
# ---------------------------------------------------------

@app.route(
    "/interviews/add",
    methods=["POST"]
)
def add_interview():

    interview_id = request.form.get(
        "Interview_ID",
        ""
    ).strip()

    application_id = request.form.get(
        "Application_ID",
        ""
    ).strip()

    interview_date = request.form.get(
        "Interview_Date",
        ""
    ).strip()

    interview_time = request.form.get(
        "Interview_Time",
        ""
    ).strip()

    result = request.form.get(
        "Result",
        ""
    ).strip()


    allowed_results = [
        "Pending",
        "Passed",
        "Failed"
    ]


    if not valid_positive_int(interview_id):

        flash(
            "Interview ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("interviews")
        )


    if not valid_positive_int(application_id):

        flash(
            "Application ID must be a positive number.",
            "danger"
        )

        return redirect(
            url_for("interviews")
        )


    if not valid_date(interview_date):

        flash(
            "Please enter a valid interview date.",
            "danger"
        )

        return redirect(
            url_for("interviews")
        )


    if not valid_time(interview_time):

        flash(
            "Please enter a valid interview time.",
            "danger"
        )

        return redirect(
            url_for("interviews")
        )


    if result not in allowed_results:

        flash(
            "Invalid interview result.",
            "danger"
        )

        return redirect(
            url_for("interviews")
        )


    try:

        query("""
            INSERT INTO interview
            (
                Interview_ID,
                Application_ID,
                Interview_Date,
                Interview_Time,
                Result
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            int(interview_id),
            int(application_id),
            interview_date,
            interview_time,
            result
        ), False)


        flash(
            "Interview scheduled successfully.",
            "success"
        )


    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("interviews")
    )


# ---------------------------------------------------------
# EDIT INTERVIEW RESULT
# ---------------------------------------------------------

@app.route(
    "/interviews/result/<int:id>",
    methods=["POST"]
)
def update_interview_result(id):

    result = request.form.get(
        "Result",
        ""
    ).strip()


    allowed_results = [
        "Pending",
        "Passed",
        "Failed"
    ]


    if result not in allowed_results:

        flash(
            "Invalid interview result.",
            "danger"
        )

        return redirect(
            url_for("interviews")
        )


    try:

        query(
            """
            UPDATE interview

            SET Result=%s

            WHERE Interview_ID=%s
            """,
            (
                result,
                id
            ),
            False
        )


        flash(
            "Interview result updated successfully.",
            "success"
        )


    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("interviews")
    )


# ---------------------------------------------------------
# DELETE INTERVIEW
# ---------------------------------------------------------

@app.route(
    "/interviews/delete/<int:id>",
    methods=["POST"]
)
def delete_interview(id):

    try:

        query(
            """
            DELETE FROM interview

            WHERE Interview_ID=%s
            """,
            (id,),
            False
        )


        flash(
            "Interview deleted successfully.",
            "success"
        )


    except Error as e:

        flash(
            f"Cannot delete interview: {e}",
            "danger"
        )


    return redirect(
        url_for("interviews")
    )


# =========================================================
# MASTER / ADMIN
# =========================================================

@app.route("/admin")
def admin():

    rows = query("""
        SELECT
            Admin_ID,
            Admin_Name,
            Username,
            Password

        FROM admin

        ORDER BY Admin_ID
    """)


    return render_template(
        "admin.html",
        rows=rows
    )


# ---------------------------------------------------------
# ADD ADMIN
# ---------------------------------------------------------

@app.route(
    "/admin/add",
    methods=["POST"]
)
def add_admin():

    admin_name = request.form.get(
        "Admin_Name",
        ""
    ).strip()

    username = request.form.get(
        "Username",
        ""
    ).strip()

    password = request.form.get(
        "Password",
        ""
    ).strip()


    if not admin_name:

        flash(
            "Admin name is required.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )


    if not username:

        flash(
            "Username is required.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )


    if not password:

        flash(
            "Password is required.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )


    if len(password) < 4:

        flash(
            "Password must contain at least 4 characters.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )


    try:

        query("""
            INSERT INTO admin
            (
                Admin_Name,
                Username,
                Password
            )

            VALUES
            (
                %s,
                %s,
                %s
            )
        """, (
            admin_name,
            username,
            password
        ), False)


        flash(
            "Admin added successfully.",
            "success"
        )


    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("admin")
    )


# ---------------------------------------------------------
# EDIT ADMIN PAGE
# ---------------------------------------------------------

@app.route("/admin/edit/<int:id>")
def edit_admin(id):

    rows = query("""
        SELECT *
        FROM admin
        WHERE Admin_ID=%s
    """, (id,))


    if not rows:

        flash(
            "Admin not found.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )


    return render_template(
        "edit_admin.html",
        admin=rows[0]
    )


# ---------------------------------------------------------
# SAVE EDITED ADMIN
# ---------------------------------------------------------

@app.route(
    "/admin/update/<int:id>",
    methods=["POST"]
)
def update_admin(id):

    admin_name = request.form.get(
        "Admin_Name",
        ""
    ).strip()

    username = request.form.get(
        "Username",
        ""
    ).strip()

    password = request.form.get(
        "Password",
        ""
    ).strip()


    if not admin_name:

        flash(
            "Admin name is required.",
            "danger"
        )

        return redirect(
            url_for("edit_admin", id=id)
        )


    if not username:

        flash(
            "Username is required.",
            "danger"
        )

        return redirect(
            url_for("edit_admin", id=id)
        )


    if not password:

        flash(
            "Password is required.",
            "danger"
        )

        return redirect(
            url_for("edit_admin", id=id)
        )


    if len(password) < 4:

        flash(
            "Password must contain at least 4 characters.",
            "danger"
        )

        return redirect(
            url_for("edit_admin", id=id)
        )


    try:

        query("""
            UPDATE admin

            SET
                Admin_Name=%s,
                Username=%s,
                Password=%s

            WHERE Admin_ID=%s
        """, (
            admin_name,
            username,
            password,
            id
        ), False)


        flash(
            "Admin edited successfully.",
            "success"
        )


    except Error as e:

        flash(
            f"Error: {e}",
            "danger"
        )


    return redirect(
        url_for("admin")
    )


# ---------------------------------------------------------
# DELETE ADMIN
# ---------------------------------------------------------

@app.route(
    "/admin/delete/<int:id>",
    methods=["POST"]
)
def delete_admin(id):

    try:

        query(
            """
            DELETE FROM admin

            WHERE Admin_ID=%s
            """,
            (id,),
            False
        )


        flash(
            "Admin deleted successfully.",
            "success"
        )


    except Error as e:

        flash(
            f"Cannot delete admin: {e}",
            "danger"
        )


    return redirect(
        url_for("admin")
    )


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
    