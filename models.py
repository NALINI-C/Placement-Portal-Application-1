from extensions import db
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, company, student
    is_active = db.Column(db.Boolean, default=True)
    
class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    company_name = db.Column(db.String(150))
    hr_contact = db.Column(db.String(100))
    website = db.Column(db.String(200))
    industry = db.Column(db.String(100))
    approval_status = db.Column(db.String(20), default="Pending")

    user = db.relationship("User", backref="company")
    
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    full_name = db.Column(db.String(150))
    email = db.Column(db.String(150))
    skills = db.Column(db.Text)
    education = db.Column(db.String(200))
    resume = db.Column(db.String(200))

    user = db.relationship("User", backref="student")
    
class JobPosition(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"))
    title = db.Column(db.String(150))
    description = db.Column(db.Text)
    skills_required = db.Column(db.Text)
    salary_range = db.Column(db.String(100))
    deadline = db.Column(db.Date)
    status = db.Column(db.String(20), default="Pending")

    company = db.relationship("Company", backref="jobs")
    
class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"))
    job_id = db.Column(db.Integer, db.ForeignKey("job_position.id"))
    application_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Applied")

    student = db.relationship("Student", backref="applications")
    job = db.relationship("JobPosition", backref="applications")
    
class Placement(db.Model):
    id = db.Column(db.Integer, primary_key=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"),nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("job_position.id"), nullable=False)
    placed_on = db.Column(db.DateTime, default=datetime.utcnow)
    package = db.Column(db.String(100))

    student = db.relationship("Student", backref="placements")
    job = db.relationship("JobPosition", backref="placements")
    
