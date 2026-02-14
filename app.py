from flask import Flask, render_template, request, redirect, session
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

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

        new_student = Student(
            user_id=new_user.id,
            full_name=full_name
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

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "Username already exists"

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            password=hashed_password,
            role="company",
            is_active=False  # company needs approval
        )

        db.session.add(new_user)
        db.session.commit()

        new_company = Company(
            user_id=new_user.id,
            company_name=company_name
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
    return render_template("admin_dashboard.html")


@app.route("/student/dashboard")
def student_dashboard():
    if session.get("role") != "student":
        return "Access Denied"

    user_id = session.get("user_id")

    user = User.query.get(user_id)

    return render_template("student_dashboard.html", user=user)



@app.route("/company/dashboard")
def company_dashboard():
    if session.get("role") != "company":
        return "Access Denied"

    user_id = session.get("user_id")

    company = Company.query.filter_by(user_id=user_id).first()

    return render_template("company_dashboard.html", company=company)


# -------------------------
# ADMIN APPROVAL
# -------------------------
@app.route("/admin/companies")
def view_companies():
    if session.get("role") != "admin":
        return "Access Denied"

    companies = Company.query.filter_by(approval_status="Pending").all()
    return render_template("approve.html", companies=companies)


@app.route("/admin/approve/<int:id>")
def approve_company(id):
    if session.get("role") != "admin":
        return "Access Denied"

    # 🔴 Safer Query
    company = Company.query.get_or_404(id)
    company.approval_status = "Approved"
    db.session.commit()

    return redirect("/admin/companies")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/")
def home():
    return render_template("home.html")


# -------------------------
# RUN APP
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)