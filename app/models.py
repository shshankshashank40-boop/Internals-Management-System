# app/models.py
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# SQLAlchemy extras
from sqlalchemy import event, func, case
from sqlalchemy.ext.hybrid import hybrid_property

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Core User and Role Models ---

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(10), nullable=False)  # 'admin', 'faculty', 'student'

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    usn = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(50))


class Faculty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    faculty_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(50))


# --- Advanced Admin Feature Models ---

class ExamSchedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_name = db.Column(db.String(100), nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
    exam_time = db.Column(db.Time, nullable=False)
    course = db.Column(db.String(50), nullable=False)
    semester = db.Column(db.String(10), nullable=False)


class SeatingArrangement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam_schedule.id'), nullable=False)
    room_number = db.Column(db.String(50), nullable=False)
    seat_number = db.Column(db.String(10), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)


class Result(db.Model):
    """
    Result model:
      - average = (internal_1 + internal_2) / 2 (requires both internals to be present)
      - total = round( average + (assignment or 0) ) stored in `total` column
      - If either internal is None -> average and total are None
    """
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam_schedule.id'))
    subject = db.Column(db.String(100), nullable=False)

    internal_1 = db.Column(db.Integer, nullable=True)
    internal_2 = db.Column(db.Integer, nullable=True)
    assignment = db.Column(db.Integer, nullable=True)

    # persisted total column for compatibility with existing code
    total = db.Column(db.Integer, nullable=True)

    def __repr__(self):
        return f"<Result id={self.id} student={self.student_id} subject={self.subject} total={self.total}>"

    @property
    def average(self):
        """Return float average of internal_1 and internal_2, or None if either missing."""
        if self.internal_1 is None or self.internal_2 is None:
            return None
        return (self.internal_1 + self.internal_2) / 2

    @hybrid_property
    def average_h(self):
        """Python-side hybrid property (returns None if either internal missing)."""
        if self.internal_1 is None or self.internal_2 is None:
            return None
        return (self.internal_1 + self.internal_2) / 2

    @average_h.expression
    def average_h(cls):
        """
        SQL expression side:
        Return NULL if either internal_1 or internal_2 is NULL, otherwise (i1 + i2)/2
        """
        return case(
            [
                (cls.internal_1 == None, None),
                (cls.internal_2 == None, None)
            ],
            else_=(cls.internal_1 + cls.internal_2) / 2
        )


# Event listener to compute total automatically before insert/update
@event.listens_for(Result, "before_insert")
@event.listens_for(Result, "before_update")
def _compute_total(mapper, connection, target):
    """
    Compute target.total as:
        total = round( average(internal_1, internal_2) + (assignment or 0) )
    If either internal is None, set total = None.
    """
    # If internals are missing, do not compute total
    if target.internal_1 is None or target.internal_2 is None:
        target.total = None
        return

    avg = (target.internal_1 + target.internal_2) / 2
    assign = target.assignment or 0
    total_value = avg + assign

    # store integer total (rounded)
    target.total = int(round(total_value))


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(500), nullable=False)
    timestamp = db.Column(db.DateTime, index=True, default=datetime.utcnow)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(200), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_code = db.Column(db.String(20), unique=True, nullable=False)
    subject_name = db.Column(db.String(100), nullable=False)
    # This links the subject to a faculty member
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'))
    faculty = db.relationship('Faculty', backref=db.backref('subjects', lazy=True))
