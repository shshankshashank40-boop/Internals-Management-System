# app/forms.py
from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SubmitField, SelectField, IntegerField
)
from wtforms.fields import DateField, TimeField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, NumberRange, Optional
from app.models import User, Student

# ----------------------
# Authentication / User
# ----------------------
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField('Repeat Password', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Role', choices=[('student', 'Student'), ('faculty', 'Faculty'), ('admin', 'Admin')], validators=[DataRequired()])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('Please use a different username.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('Please use a different email address.')

# ----------------------
# Admin forms
# ----------------------
class AddStudentForm(FlaskForm):
    usn = StringField('USN', validators=[DataRequired()])
    name = StringField('Full Name', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    username = StringField('Username for Login', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Add Student')

class AddFacultyForm(FlaskForm):
    faculty_id = StringField('Faculty ID', validators=[DataRequired()])
    name = StringField('Full Name', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    username = StringField('Username for Login', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Add Faculty')

class NotificationForm(FlaskForm):
    message = StringField('Notification Message', validators=[DataRequired()])
    submit = SubmitField('Post Notification')

class AddSubjectForm(FlaskForm):
    subject_code = StringField('Subject Code', validators=[DataRequired()])
    subject_name = StringField('Subject Name', validators=[DataRequired()])
    faculty = SelectField('Assign to Faculty', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Add Subject')

# ----------------------
# Exam / Seating forms
# ----------------------
class ExamScheduleForm(FlaskForm):
    exam_name = StringField('Exam Name', validators=[DataRequired()])
    exam_date = DateField('Date (YYYY-MM-DD)', format='%Y-%m-%d', validators=[DataRequired()])
    exam_time = TimeField('Time (HH:MM)', format='%H:%M', validators=[DataRequired()])
    course = SelectField('Course/Department', validators=[DataRequired()])  # populate choices in route
    semester = StringField('Semester', validators=[DataRequired()])
    submit = SubmitField('Schedule Exam')

class SeatingArrangementForm(FlaskForm):
    exam = SelectField('Select Exam', coerce=int, validators=[DataRequired()])
    student = SelectField('Select Student', coerce=int, validators=[DataRequired()])
    room_number = StringField('Room Number', validators=[DataRequired()])
    seat_number = StringField('Seat Number', validators=[DataRequired()])
    submit = SubmitField('Assign Seat')

# ----------------------
# Marks / Faculty forms
# ----------------------
class MarkEntryForm(FlaskForm):
    """
    Used by faculty to enter internals + assignment for a student.
    Routes will populate `student_id.choices` dynamically.
    """
    student_id = SelectField('Student', coerce=int, validators=[DataRequired()])
    subject = StringField('Subject', validators=[DataRequired()])
    internal_1 = IntegerField('Internal 1', validators=[DataRequired(), NumberRange(min=0, max=100)])
    internal_2 = IntegerField('Internal 2', validators=[DataRequired(), NumberRange(min=0, max=100)])
    assignment = IntegerField('Assignment', validators=[Optional(), NumberRange(min=0, max=100)], default=0)
    submit = SubmitField('Save Marks')

# Legacy / simple mark form (if used elsewhere)
class SimpleMarkForm(FlaskForm):
    # kept for compatibility with older templates if any
    subject = StringField('Subject', validators=[DataRequired()])
    marks = IntegerField('Marks', validators=[DataRequired()])
    submit = SubmitField('Submit Marks')
