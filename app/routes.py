# app/routes.py
from flask import render_template, flash, redirect, url_for, request, Blueprint, send_file
from app import db
from app.forms import (
    LoginForm, RegistrationForm, MarkEntryForm, AddStudentForm, AddFacultyForm,
    NotificationForm, ExamScheduleForm, SeatingArrangementForm, AddSubjectForm
)
from app.models import (
    User, Student, Faculty, Result, ExamSchedule, Notification, SeatingArrangement,
    AuditLog, Subject
)
from flask_login import current_user, login_user, logout_user, login_required
from datetime import date, time
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch

bp = Blueprint('main', __name__)

# --- Authentication Routes ---
@bp.route('/', methods=['GET', 'POST'])
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('main.admin_dashboard'))
        elif current_user.role == 'faculty':
            return redirect(url_for('main.faculty_dashboard'))
        else:
            return redirect(url_for('main.student_dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password', 'danger')
            return redirect(url_for('main.login'))

        login_user(user, remember=bool(getattr(form, "remember", False)))
        # audit log
        audit_log = AuditLog(user_id=user.id, action=f"User '{user.username}' logged in.")
        db.session.add(audit_log)
        db.session.commit()

        if user.role == 'admin':
            return redirect(url_for('main.admin_dashboard'))
        elif user.role == 'faculty':
            return redirect(url_for('main.faculty_dashboard'))
        else:
            return redirect(url_for('main.student_dashboard'))

    return render_template('login.html', title='Sign In', form=form)


@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.login'))


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.login'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data, role=form.role.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Congratulations, you are now a registered user!', 'success')
        return redirect(url_for('main.login'))
    return render_template('register.html', title='Register', form=form)


# --- Dashboard Routes ---
@bp.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    student_form = AddStudentForm()
    faculty_form = AddFacultyForm()
    notification_form = NotificationForm()
    return render_template('admin_dashboard.html', title='Admin Dashboard',
                           student_form=student_form, faculty_form=faculty_form,
                           notification_form=notification_form)


@bp.route('/faculty/dashboard')
@login_required
def faculty_dashboard():
    if current_user.role != 'faculty':
        return redirect(url_for('main.login'))
    students = Student.query.order_by(Student.name).all()
    return render_template('faculty_dashboard.html', title='Faculty Dashboard', students=students)


@bp.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'student':
        return redirect(url_for('main.login'))
    student = Student.query.filter_by(user_id=current_user.id).first()
    results, schedules, seating = [], [], []
    if student:
        results = Result.query.filter_by(student_id=student.id).all()
        schedules = ExamSchedule.query.filter_by(course=student.department).all()
        seating = SeatingArrangement.query.filter_by(student_id=student.id).all()
    notifications = Notification.query.order_by(Notification.timestamp.desc()).all()
    return render_template('student_dashboard.html', title='Student Dashboard', results=results,
                           notifications=notifications, schedules=schedules, seating=seating)


# --- Advanced Admin Routes ---
@bp.route('/admin/exam_scheduling', methods=['GET', 'POST'])
@login_required
def exam_scheduling():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    form = ExamScheduleForm()
    form.course.choices = [(d.department, d.department) for d in Student.query.with_entities(Student.department).distinct()]
    if form.validate_on_submit():
        exam = ExamSchedule(exam_name=form.exam_name.data, exam_date=form.exam_date.data,
                            exam_time=form.exam_time.data, course=form.course.data,
                            semester=form.semester.data)
        db.session.add(exam)
        db.session.commit()
        flash('Exam scheduled successfully!', 'success')
        return redirect(url_for('main.exam_scheduling'))
    schedules = ExamSchedule.query.all()
    return render_template('admin/exam_scheduling.html', title='Exam Scheduling', form=form, schedules=schedules)


@bp.route('/admin/seating_arrangement', methods=['GET', 'POST'])
@login_required
def seating_arrangement():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    form = SeatingArrangementForm()
    form.exam.choices = [(e.id, e.exam_name) for e in ExamSchedule.query.all()]
    form.student.choices = [(s.id, s.name) for s in Student.query.all()]
    if form.validate_on_submit():
        seating = SeatingArrangement(exam_id=form.exam.data, student_id=form.student.data,
                                     room_number=form.room_number.data, seat_number=form.seat_number.data)
        db.session.add(seating)
        db.session.commit()
        flash('Seat assigned successfully!', 'success')
        return redirect(url_for('main.seating_arrangement'))
    arrangements = SeatingArrangement.query.all()
    return render_template('admin/seating_arrangement.html', title='Seating Arrangement', form=form, arrangements=arrangements)


@bp.route('/admin/audit_logs')
@login_required
def audit_logs():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).all()
    return render_template('admin/audit_logs.html', title='Audit Logs', logs=logs)


@bp.route('/admin/reports')
@login_required
def reports():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    all_results = Result.query.all()
    return render_template('admin/reports.html', title='Reports and Analytics', results=all_results)


# --- Admin Action Routes ---
@bp.route('/admin/add_student', methods=['POST'])
@login_required
def add_student():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))

    form = AddStudentForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data, role='student')
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # get user.id
        student = Student(user_id=user.id, usn=form.usn.data, name=form.name.data, department=form.department.data)
        db.session.add(student)
        db.session.commit()

        log_action = f"Admin '{current_user.username}' added new student: {form.name.data} (USN: {form.usn.data})."
        db.session.add(AuditLog(user_id=current_user.id, action=log_action))
        db.session.commit()

        flash('Student added successfully!', 'success')
    else:
        flash('Error adding student. Please check form inputs.', 'danger')

    return redirect(url_for('main.admin_dashboard'))


@bp.route('/admin/add_faculty', methods=['POST'])
@login_required
def add_faculty():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))

    form = AddFacultyForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data, role='faculty')
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()
        faculty = Faculty(user_id=user.id, faculty_id=form.faculty_id.data, name=form.name.data, department=form.department.data)
        db.session.add(faculty)
        db.session.commit()

        log_action = f"Admin '{current_user.username}' added new faculty: {form.name.data} (ID: {form.faculty_id.data})."
        db.session.add(AuditLog(user_id=current_user.id, action=log_action))
        db.session.commit()

        flash('Faculty member added successfully!', 'success')
    else:
        flash('Error adding faculty. Please check form inputs.', 'danger')

    return redirect(url_for('main.admin_dashboard'))


@bp.route('/admin/post_notification', methods=['POST'])
@login_required
def post_notification():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    form = NotificationForm()
    if form.validate_on_submit():
        notification = Notification(message=form.message.data)
        db.session.add(notification)
        db.session.commit()
        flash('Notification posted!', 'success')
    else:
        flash('Failed to post notification. Please check the form.', 'danger')
    return redirect(url_for('main.admin_dashboard'))


# --- Faculty Action Route: Add/Enter Marks ---
# faculty add_marks route (supports optional student_id to pre-select)
@bp.route('/faculty/add_marks', methods=['GET', 'POST'])
@bp.route('/faculty/add_marks/<int:student_id>', methods=['GET', 'POST'])
@login_required
def add_marks(student_id=None):
    if current_user.role != 'faculty':
        return redirect(url_for('main.login'))

    form = MarkEntryForm()

    # populate student choices
    form.student_id.choices = [(s.id, s.name) for s in Student.query.order_by(Student.name).all()]

    # if route includes student_id, pre-select in the form (only on GET)
    if request.method == 'GET' and student_id is not None:
        # ensure the student exists in choices, then set
        if any(sid == student_id for sid, _ in form.student_id.choices):
            form.student_id.data = student_id

    if form.validate_on_submit():
        r = Result(
            student_id=form.student_id.data,
            subject=form.subject.data,
            internal_1=form.internal_1.data,
            internal_2=form.internal_2.data,
            assignment=form.assignment.data or 0
        )
        db.session.add(r)
        db.session.commit()   # event listener will compute total

        # Audit log
        log_action = f"Faculty '{current_user.username}' entered marks for student_id {form.student_id.data}: subject={form.subject.data}."
        db.session.add(AuditLog(user_id=current_user.id, action=log_action))
        db.session.commit()

        flash('Marks saved', 'success')
        return redirect(url_for('main.faculty_dashboard'))

    return render_template('faculty/add_marks.html', title='Enter Marks', form=form)


# --- Subject Management Route ---
@bp.route('/admin/subjects', methods=['GET', 'POST'])
@login_required
def manage_subjects():
    if current_user.role != 'admin':
        return redirect(url_for('main.login'))
    form = AddSubjectForm()
    form.faculty.choices = [(f.id, f.name) for f in Faculty.query.all()]
    if form.validate_on_submit():
        subject = Subject(subject_code=form.subject_code.data, subject_name=form.subject_name.data, faculty_id=form.faculty.data)
        db.session.add(subject)
        db.session.commit()
        flash('Subject added and assigned successfully!', 'success')
        return redirect(url_for('main.manage_subjects'))
    subjects = Subject.query.all()
    return render_template('admin/subjects.html', title='Manage Subjects', form=form, subjects=subjects)


# --- Student download marks card (PDF) ---
@bp.route('/student/download_marks_card')
@login_required
def download_marks_card():
    if current_user.role != 'student':
        return redirect(url_for('main.login'))

    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('Student profile not found.', 'danger')
        return redirect(url_for('main.student_dashboard'))

    results = Result.query.filter_by(student_id=student.id).all()

    # Create PDF in memory
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Title
    p.setFont("Helvetica-Bold", 18)
    p.drawCentredString(width / 2.0, height - inch, "Internals Marks Card")

    # Student Details
    p.setFont("Helvetica", 12)
    p.drawString(inch, height - 1.5 * inch, f"Student Name: {student.name}")
    p.drawString(inch, height - 1.75 * inch, f"USN: {student.usn}")
    p.drawString(inch, height - 2.0 * inch, f"Department: {student.department}")

    # Table Header
    p.setFont("Helvetica-Bold", 10)
    y_position = height - 2.5 * inch
    p.drawString(inch, y_position, "Subject")
    p.drawString(inch * 3, y_position, "Internal 1")
    p.drawString(inch * 4.5, y_position, "Internal 2")
    p.drawString(inch * 6, y_position, "Assignment")
    p.drawString(inch * 7, y_position, "Total")
    p.line(inch, y_position - 5, width - inch, y_position - 5)

    # Table Rows
    p.setFont("Helvetica", 10)
    y_position -= 20
    for res in results:
        # Use safe string conversion and placeholder for None
        def safe(val):
            return str(val) if val is not None else "-"

        p.drawString(inch, y_position, safe(res.subject))
        p.drawString(inch * 3.25, y_position, safe(res.internal_1))
        p.drawString(inch * 4.75, y_position, safe(res.internal_2))
        p.drawString(inch * 6.25, y_position, safe(res.assignment))
        p.setFont("Helvetica-Bold", 10)
        p.drawString(inch * 7.25, y_position, safe(res.total))
        p.setFont("Helvetica", 10)
        y_position -= 20
        # simple page-break if needed
        if y_position < inch:
            p.showPage()
            y_position = height - inch

    p.showPage()
    p.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'{student.usn}_marks_card.pdf',
        mimetype='application/pdf'
    )
