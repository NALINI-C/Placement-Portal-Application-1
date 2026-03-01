from flask import Flask, render_template, request, redirect, session
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date
from datetime import datetime
import os
app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = os.path.join("static", "resumes")
# Create folder if missing
if not os.path.exists(app.config["UPLOAD_FOLDER"]):
    os.makedirs(app.config["UPLOAD_FOLDER"])
app.config["UPLOAD_FOLDER"] = "static/resumes"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///placement.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "supersecretkey"


db.init_app(app)

from models import *


# -------------------------
# STUDENT REGISTRATION
# -------------------------
@app.route("/register/student", methods=["GET", "POST"])
def register_student():
    if request.method == "POST":
        full_name = request.form.get("full_name")
        username = request.form.get("username")
        password = request.form.get("password")
        email = request.form.get("email")
        resume_file = request.files.get("resume")

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "Username already exists"

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            password=hashed_password,
            role="student",
            is_active=True
        )
        db.session.add(new_user)
        db.session.commit()

        resume_path = None
        if resume_file and resume_file.filename:
            filename = resume_file.filename
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            resume_file.save(save_path)
            resume_path = save_path

        new_student = Student(
            user_id=new_user.id,
            full_name=full_name,
            email=email,
            resume=resume_path
        )

        db.session.add(new_student)
        db.session.commit()

        return redirect("/login")

    return render_template("student_register.html")


# -------------------------
# COMPANY REGISTRATION
# -------------------------
@app.route("/register/company", methods=["GET", "POST"])
def register_company():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        company_name = request.form.get("company_name")
        industry = request.form.get("industry")

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "Username already exists"

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            password=hashed_password,
            role="company",
            is_active=False
        )

        db.session.add(new_user)
        db.session.commit()

        new_company = Company(
            user_id=new_user.id,
            company_name=company_name,
            industry=industry
        )

        db.session.add(new_company)
        db.session.commit()

        return redirect("/login")

    return render_template("company_register.html")


# -------------------------
# LOGIN
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            if not user.is_active:
                return "Your account has been deactivated."
            # Check company approval
            if user.role == "company":
                company = Company.query.filter_by(user_id=user.id).first()
                if company.approval_status != "Approved":
                    return "Company not approved yet"

            session["user_id"] = user.id
            session["role"] = user.role

            if user.role == "admin":
                return redirect("/admin/dashboard")
            elif user.role == "student":
                return redirect("/student/dashboard")
            elif user.role == "company":
                return redirect("/company/dashboard")

        return "Invalid credentials"

    return render_template("login.html")


# -------------------------
# DASHBOARDS
# -------------------------
@app.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return "Access Denied"

    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_jobs = JobPosition.query.count()
    total_applications = Application.query.count()

    return render_template("admin_dashboard.html",
                           total_students=total_students,
                           total_companies=total_companies,
                           total_jobs=total_jobs,
                           total_applications=total_applications)

@app.route("/admin/all_applications")
def all_applications():
    if session.get("role") != "admin":
        return "Access Denied"

    today = date.today()

    upcoming_applications = Application.query.join(JobPosition)\
        .filter(JobPosition.deadline >= today).all()

    past_applications = Application.query.join(JobPosition)\
        .filter(JobPosition.deadline < today).all()

    return render_template("all_applications.html",
                           upcoming_applications=upcoming_applications,
                           past_applications=past_applications)
    
@app.route("/admin/update_application/<int:app_id>/<string:new_status>")
def update_application(app_id, new_status):
    if session.get("role") != "admin":
        return "Access Denied"

    application = Application.query.get(app_id)

    if application and new_status in ["Shortlisted","Interview","Selected","Rejected","Placed"]:
        application.status = new_status
        db.session.commit()

    return redirect("/admin/all_applications")

@app.route("/admin/all_jobs")
def all_jobs():
    if session.get("role") != "admin":
        return "Access Denied"

    today = date.today()

    upcoming_jobs = JobPosition.query.filter(
        JobPosition.deadline >= today
    ).all()

    past_jobs = JobPosition.query.filter(
        JobPosition.deadline < today
    ).all()
    
    jobs = JobPosition.query.all()
    return render_template("all_jobs.html", jobs=jobs, upcoming_jobs=upcoming_jobs,
                           past_jobs=past_jobs)


@app.route("/student/profile", methods=["GET", "POST"])
def update_profile():
    if session.get("role") != "student":
        return "Access Denied"

    student = Student.query.filter_by(user_id=session["user_id"]).first()

    if request.method == "POST":
        student.education = request.form.get("education")
        student.skills = request.form.get("skills")

        resume_file = request.files.get("resume")
        if resume_file and resume_file.filename:
            filename = resume_file.filename
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            resume_file.save(save_path)
            student.resume = save_path

        db.session.commit()
        return redirect("/student/dashboard")

    return render_template("update_profile.html", student=student)



@app.route("/company/dashboard")
def company_dashboard():
    if session.get("role") != "company":
        return "Access Denied"

    user_id = session.get("user_id")
    company = Company.query.filter_by(user_id=user_id).first()

    jobs = JobPosition.query.filter_by(company_id=company.id).all()

    total_jobs = len(jobs)
    total_applications = Application.query.join(JobPosition).filter(
        JobPosition.company_id == company.id
    ).count()

    return render_template("company_dashboard.html",
                           company=company,
                           jobs=jobs,
                           total_jobs=total_jobs,
                           total_applications=total_applications)


@app.route("/company/update_job/<int:job_id>/<string:new_status>")
def company_update_job(job_id, new_status):
    if session.get("role") != "company":
        return "Access Denied"

    job = JobPosition.query.get(job_id)

    if job and new_status in ["Approved", "Closed"]:
        job.status = new_status
        db.session.commit()

    return redirect("/company/my_jobs")



@app.route("/company/job_applications/<int:job_id>")
def company_job_applications(job_id):
    if session.get("role") != "company":
        return "Access Denied"

    job = JobPosition.query.get_or_404(job_id)

    applications = Application.query.filter_by(job_id=job.id).all()

    return render_template("manage_applications.html",
                           job=job,
                           applications=applications)
    
    
@app.route("/company/update_application/<int:app_id>/<string:new_status>")
def company_update_application(app_id, new_status):
    if session.get("role") != "company":
        return "Access Denied"

    application = Application.query.get(app_id)

    if application and new_status in ["Shortlisted","Interview","Selected","Rejected"]:
        application.status = new_status
        db.session.commit()

    return redirect(request.referrer)
    

@app.route("/admin/manage_jobs")
def manage_jobs():
    if session.get("role") != "admin":
        return "Access Denied"

    jobs = JobPosition.query.filter_by(status="Pending").all()
    return render_template("manage_jobs.html", jobs=jobs)


# -------------------------
# ADMIN APPROVAL
# -------------------------
@app.route("/admin/companies")
def view_companies():
    if session.get("role") != "admin":
        return "Access Denied"

    companies = Company.query.filter_by(approval_status="Pending").all()
    return render_template("approve.html", companies=companies)

@app.route("/admin/approve_job/<int:id>")
def approve_job(id):
    if session.get("role") != "admin":
        return "Access Denied"

    job = JobPosition.query.get_or_404(id)
    job.status = "Approved"
    db.session.commit()

    return redirect("/admin/manage_jobs")

@app.route("/admin/reject_job/<int:id>")
def reject_job(id):
    if session.get("role") != "admin":
        return "Access Denied"

    job = JobPosition.query.get_or_404(id)
    job.status = "Rejected"
    db.session.commit()

    return redirect("/admin/manage_jobs")


@app.route("/admin/approve_company/<int:id>")
def approve_company(id):
    if session.get("role") != "admin":
        return "Access Denied"

    company = Company.query.get_or_404(id)

    company.approval_status = "Approved"
    company.user.is_active = True

    db.session.commit()

    return redirect("/admin/all_companies")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/")
def home():
    return render_template("home.html")

@app.route("/admin/reject_company/<int:id>")
def reject_company(id):
    if session.get("role") != "admin":
        return "Access Denied"

    company = Company.query.get_or_404(id)
    company.approval_status = "Rejected"
    db.session.commit()

    return redirect("/admin/companies")

@app.route("/company/create_job", methods=["GET", "POST"])
def create_job():
    if session.get("role") != "company":
        return "Access Denied"

    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        skills_required = request.form.get("skills_required")
        salary_range = request.form.get("salary_range")

        deadline_str = request.form["deadline"]
        deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()

        company = Company.query.filter_by(
            user_id=session.get("user_id")
        ).first()
        if company.approval_status != "Approved":
            return "Company not approved by admin yet."

        new_job = JobPosition(
            title=title,
            description=description,
            skills_required=skills_required,
            salary_range=salary_range,
            deadline=deadline,
            company_id=company.id,
            status="Pending"
        )

        db.session.add(new_job)
        db.session.commit()

        return redirect("/company/my_jobs")

    return render_template("create_job.html")

@app.route("/admin/update_job_status/<int:job_id>/<string:new_status>")
def update_job_status(job_id, new_status):
    if session.get("role") != "admin":
        return "Access Denied"

    job = JobPosition.query.get(job_id)

    if job and new_status in ["Approved", "Rejected", "Pending"]:
        job.status = new_status
        db.session.commit()

    return redirect("/admin/all_jobs")

@app.route("/company/my_jobs")
def my_jobs():
    if session.get("role") != "company":
        return "Access Denied"

    user_id = session.get("user_id")
    company = Company.query.filter_by(user_id=user_id).first()

    jobs = JobPosition.query.filter_by(company_id=company.id).all()

    return render_template("my_jobs.html", jobs=jobs)

@app.route("/student/dashboard")
def student_dashboard():
    if session.get("role") != "student":
        return "Access Denied"

    student = Student.query.filter_by(user_id=session["user_id"]).first()

    # All applications of this student
    applications = Application.query.filter_by(student_id=student.id).all()

    # Notifications = status changed from default "Applied"
    notifications = [
        app for app in applications
        if app.status != "Applied"
    ]

    return render_template(
        "student_dashboard.html",
        student=student,
        notifications=notifications,
        applications=applications
    )


@app.route("/student/jobs", methods=["GET", "POST"])
def student_jobs():
    if session.get("role") != "student":
        return "Access Denied"

    search = request.form.get("search")

    if search:
        jobs = JobPosition.query.join(Company).filter(
            JobPosition.status == "Approved",
            (
                JobPosition.title.ilike(f"%{search}%") |
                JobPosition.skills_required.ilike(f"%{search}%") |
                Company.company_name.ilike(f"%{search}%")
            )
        ).all()
    else:
        jobs = JobPosition.query.filter_by(status="Approved").all()

    return render_template("student_jobs.html", jobs=jobs)

@app.route("/student/applications")
def my_applications():
    if session.get("role") != "student":
        return "Access Denied"

    student = Student.query.filter_by(user_id=session["user_id"]).first()
    applications = Application.query.filter_by(student_id=student.id).all()

    return render_template("my_applications.html", applications=applications)


@app.route("/student/apply/<int:id>")
def apply_job(id):
    if session.get("role") != "student":
        return "Access Denied"
    user_id = session.get("user_id")
    student = Student.query.filter_by(user_id=user_id).first()
    # Check job exists and is approved
    job = JobPosition.query.filter_by(id=id, status="Approved").first()
    if not job:
        return "Job not available."
    # Prevent duplicate application
    existing_application = Application.query.filter_by(
        student_id=student.id,
        job_id=id
    ).first()

    if existing_application:
        return "You already applied for this job."

    new_application = Application(
        student_id=student.id,
        job_id=id,
        status="Applied"
    )

    db.session.add(new_application)
    db.session.commit()

    return redirect("/student/applications")


@app.route("/admin/applications")
def view_applications():
    if session.get("role") != "admin":
        return "Access Denied"

    today = date.today()

    upcoming = Application.query.join(JobPosition).filter(
        JobPosition.deadline >= today
    ).all()

    past = Application.query.join(JobPosition).filter(
        JobPosition.deadline < today
    ).all()

    return render_template("manage_applications.html",
                           upcoming=upcoming,
                           past=past)

@app.route("/admin/students", methods=["GET", "POST"])
def manage_students():
    if session.get("role") != "admin":
        return "Access Denied"

    search = request.form.get("search")

    if search:
        students = Student.query.filter(
            (Student.full_name.ilike(f"%{search}%")) |
            (Student.email.ilike(f"%{search}%")) |
            (Student.id == search)
        ).all()
    else:
        students = Student.query.all()

    return render_template("manage_students.html", students=students)

@app.route("/admin/all_companies", methods=["GET", "POST"])
def all_companies():
    if session.get("role") != "admin":
        return "Access Denied"

    search = request.form.get("search")

    if search:
        companies = Company.query.filter(
            (Company.company_name.ilike(f"%{search}%")) |
            (Company.industry.ilike(f"%{search}%"))
        ).all()
    else:
        companies = Company.query.all()

    return render_template("all_companies.html", companies=companies)

@app.route("/admin/toggle_user/<int:id>")
def toggle_user(id):
    if session.get("role") != "admin":
        return "Access Denied"

    user = User.query.get_or_404(id)
    user.is_active = not user.is_active
    db.session.commit()

    return redirect(request.referrer)


# -------------------------
# RUN APP
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)