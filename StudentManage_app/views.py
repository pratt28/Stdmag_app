# Create your views here.
import csv
import io
from .forms import (
    StudentForm,
    DepartmentForm,
    SubjectForm, 
    SubjectSelectForm,
    AttendanceSessionForm, 
    AttendanceFilterForm, 
    LowAttendanceFilterForm, 
    QRCheckinForm,
    TeacherForm,

)

from Student_Results.models import StudentResult
from .models import ( SecurityEvent, Student, Department, Teacher,
                     Fee, Attendance,Subject, AttendanceSession, TeacherSubject)
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required,permission_required
from django.contrib.auth import authenticate, login, logout, logout as django_logout
from django.core.paginator import Paginator
from django.utils import timezone

from django.db import transaction #( teacher saves a bulk of marks in enter_marks, either all records are saved successfully or none are, preventing partial data corruption)
from django.db.models.functions import TruncMonth,TruncDate #(for monthly summary in dashboard)
from collections import defaultdict
from django.db.models import Count, Q, Sum, Case, When, FloatField, F, Avg, Max, Min ,StdDev
#(Q is used for complex quires)
from django.db.models.functions import Round

from decimal import Decimal
import json
from functools import wraps
from datetime import timedelta#(used for session expiry)
import hashlib #(Used for secure data hashing. )

import time#(to mitigate brute-force and timing attacks)(time.sleep(0.5))
import qrcode#(main library for genegrating QR codes)
import qrcode.image.svg #generate QR codes in SVG (Scalable Vector Graphics) format due can be used in different screen sizes without loosing quality.
from io import BytesIO
from django.views.decorators.cache import never_cache #(used to prevent caching in sesitive pages so that user gets the fresh page after logout)
from django.views.decorators.http import require_POST #(for security while deleting and updating records,ensure requests via post method only)

from django.core.cache import cache
from django.db.models import Prefetch
from django.db.models import Count as DBCount
from collections import Counter

from .utils import AttendanceAlertService# for sending email alerts to students with low attendance

# from .grading_utils import (
#     assign_grades_for_exam, calculate_sgpa, calculate_cgpa,
#     update_semester_grade_sheet, get_grade_distribution,
#     get_subject_statistics
# )

#=============LOGOUT(main dashboard)=======================
def custom_logout(request):
    logout(request)
    request.session.flush()
    return redirect('/accounts/login/')
#===========================================================


# ("""Helper to get current teacher from session""")
def get_teacher(request):
    teacher_id = request.session.get('teacher_id')
    if teacher_id:
        try:
            return Teacher.objects.get(id=teacher_id, status=True)
        except Teacher.DoesNotExist:
            if 'teacher_id' in request.session:
                del request.session['teacher_id']
    return None

#Helper to get current student from session
def get_student(request):
    
    student_id = request.session.get('student_id')
    if student_id:
        try:
            return Student.objects.get(id=student_id, is_student_active=True)
        except Student.DoesNotExist:
            if 'student_id' in request.session:
                del request.session['student_id']
    return None



#=============Custom decorators for teacher and student login=============
def teacher_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        teacher_id = request.session.get('teacher_id')
        
        if not teacher_id:
            messages.error(request, "Please login as teacher to access this page.")
            return redirect('teacher_login')
        
        # Verify teacher still exists and is active
        try:
            teacher = Teacher.objects.get(id=teacher_id, status=True)
            request.teacher = teacher 
        except Teacher.DoesNotExist:
            if 'teacher_id' in request.session:
                del request.session['teacher_id']
            messages.error(request, "Session expired. Please login again.")
            return redirect('teacher_login')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper




#===========================================================

# TEACHER AUTHENTICATION 
#=======================TEACHER(login&logout)====================================
def teacher_login(request):    
    # If already logged in as teacher, redirect to dashboard
    if request.session.get('teacher_id'):
        return redirect('attendance_dashboard')
    
    if request.method == 'POST':
        teacher_id = request.POST.get('teacher_id', '').strip()
        password = request.POST.get('password', '')
        
        if not teacher_id or not password:
            messages.error(request, 'Both Teacher ID and Password are required.')
            return render(request, 'StudentManage_app/attendance/teacher_login.html')
        
        try:
            teacher = Teacher.objects.get(teacher_id=teacher_id, status=True)
            
            if teacher.check_password(password):
                request.session['teacher_id'] = teacher.id
                request.session.modified = True  # Forces Django to save the session data immediately
                request.session.set_expiry(3600)  # 1 hour, will automatically logout after it
                
                messages.success(request, f'Welcome, {teacher.name}!')
                return redirect('attendance_dashboard')
            else:
                # Anti-brute force: small delay
                time.sleep(0.5)
                messages.error(request, 'Invalid password. Please try again.')
                
        except Teacher.DoesNotExist:
            # Same delay for non-existent users (timing attack prevention)
            time.sleep(0.5)
            messages.error(request, 'Teacher ID not found.')
    
    return render(request, 'StudentManage_app/attendance/teacher_login.html')



#Logout teacher(and completely clear ALL sessions)
def teacher_logout(request):
    for key in ['teacher_id', 'teacher_name', 'teacher_id_display']:
        request.session.pop(key, None)  
    django_logout(request) #(this also calls flush() internally)
    request.session.flush()#flush the session for extra safety
    
    messages.success(request, "You have been logged out successfully.")
    return redirect('teacher_login')

# =========================================================================================


# =============ADMIN DASHBOARD (using inbuilt Django Auth)======================
 
from django.core.cache import cache
from django.db.models import Count as DBCount
from django.db.models.functions import TruncMonth
import json


@login_required
@permission_required('StudentManage_app.view_student', raise_exception=True)
def dashboard(request):
    CACHE_TIMEOUT = 300  # 5 minutes
    
    stats = cache.get('dashboard_stats')
    if not stats:
        
        student_stats = Student.objects.aggregate(
            total=DBCount('id'),
            total_classes=DBCount('department', distinct=True)
        )
        
        dept_stats = Department.objects.aggregate(
            total=DBCount('id'),
        )
        
        # Recent students (optimized)
        recent_students = list(
            Student.objects.select_related('department')
            .only('id', 'name', 'roll_no', 'created_at', 'department__name')
            .order_by('-created_at')[:5]
        )
        
        # ============================================
        # FIXED: Use 'students' (your actual related_name)
        # ============================================
        all_departments = list(
            Department.objects.annotate(
                student_count=DBCount('students', distinct=True),      # ✅ 'students' is correct
                subject_count=DBCount('subjects', distinct=True),
            ).order_by('-student_count', 'name')
        )
        
        # Top 5 for the list display
        top_departments = all_departments[:5]
        
        # For chart: only departments WITH students (cleaner chart)
        chart_departments = [d for d in all_departments if d.student_count > 0]
        
        # Fallback: if none have students, show all so chart isn't empty
        if not chart_departments:
            chart_departments = all_departments
        
        # Assign colors to top departments for the custom legend
        color_palette = [
            '#06b6d4', '#8b5cf6', '#ec4899', '#f43f5e',
            '#f97316', '#eab308', '#22c55e', '#6366f1',
            '#14b8a6', '#a855f7'
        ]
        for i, dept in enumerate(top_departments):
            dept.color = color_palette[i % len(color_palette)]
        
        # Year summary
        year_summary = list(
            Student.objects.values('year')
            .annotate(count=DBCount('id'))
            .order_by('year')
        )
        #22/9/26
        # Monthly summary
        # monthly_summary = list(
        #     Student.objects.annotate(
        #         month=TruncMonth('created_at')
        #     ).values('month').annotate(count=DBCount('id')).order_by('month')
        # )
        
        # monthly_labels = [item['month'].strftime('%b') for item in monthly_summary if item['month']]
        # monthly_data = [item['count'] for item in monthly_summary if item['month']]
        today = timezone.localdate()
        start_date = today - timedelta(days=29)
        daily_summary = list(
        Student.objects.filter(created_at__date__gte=start_date,created_at__date__lte=today).annotate(day=TruncDate('created_at')).values('day').annotate(count=DBCount('id')).order_by('day'))
        
        daily_count_dict = {
            item['day']: item['count']
            for item in daily_summary
            if item['day']
        }
        daily_labels = []
        daily_data = []
        
        for i in range(30):
            day = start_date + timedelta(days=i)
            daily_labels.append(day.strftime('%d %b'))
            daily_data.append(daily_count_dict.get(day, 0))
            
#-----------------------------------------------------------------------------22
        stats = {
            'total_students': student_stats['total'],
            'total_departments': dept_stats['total'],
            'total_teachers': Teacher.objects.count(),
            'total_fees': Fee.objects.count(),
            'total_attendance': Attendance.objects.count(),
            'total_results': StudentResult.objects.count(),
            'total_subjects': Subject.objects.count(),  # Simplified
            'total_users': User.objects.count(),
            'total_classes': student_stats['total_classes'],
            'departments': top_departments,
            'year_summary': year_summary,
            # 'monthly_labels': json.dumps(monthly_labels or ['No Data']),
            # 'monthly_data': json.dumps(monthly_data or [0]),
            'daily_labels': json.dumps(daily_labels),
            'daily_data': json.dumps(daily_data),
            'department_labels': json.dumps([d.name for d in chart_departments] or ['No Data']),
            'department_student_data': json.dumps([d.student_count for d in chart_departments] or [0]),
            'recent_students': recent_students,
        }
        
        cache.set('dashboard_stats', stats, CACHE_TIMEOUT)
    
    return render(request, 'dashboard.html', stats)

# =========================================================================================


# =============STUDENT CRUD ===========================
@login_required
@permission_required('StudentManage_app.view_student', raise_exception=True)
def student_list(request):
    students = Student.objects.all().order_by('-created_at')
    query = request.GET.get('q')
    year = request.GET.get('year')
    if query:
        #use Q for complex lookups and searching across multiple fields
        students = students.filter(Q(name__icontains=query) | Q(roll_no__icontains=query) | Q(department__name__icontains=query))
    if year:
        students = students.filter(year=year)
    paginator = Paginator(students, 11)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    context = {
        'page_obj': page_obj,
        'query': query,
        'year': year,
    }
    return render(request, 'StudentManage_app/list.html', context)

 
@login_required
@permission_required('StudentManage_app.add_student', raise_exception=True)
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        
        if form.is_valid():
            student=form.save()
            cache.delete('dashboard_stats')
            messages.success(
                request, 
                f"Student '{student.name}' Added successfully! Roll_no: {student.roll_no}"
            )
            return redirect('student_list')
    else:
        form = StudentForm()
    context = {'form': form}
    return render(request, 'StudentManage_app/add.html', context)

 
@login_required
@permission_required('StudentManage_app.view_student', raise_exception=True)
def student_detail(request, id):
    student = get_object_or_404(Student, id=id)
    context = {'student': student}
    return render(request, 'StudentManage_app/detail.html', context)


@login_required
@permission_required('StudentManage_app.change_student', raise_exception=True)
def edit_student(request, id):
    student = get_object_or_404(Student, id=id)
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            updated_student = form.save(commit=False)
            # Preserve existing password if not set in form
            if not updated_student.password_hash or updated_student.password_hash == '':
                updated_student.password_hash = student.password_hash
            
            updated_student.save()
            cache.delete('dashboard_stats')
            messages.success(
                request, 
                f"Student '{student.name}' Updated successfully! Roll_no: {student.roll_no}"
            )
            
            return redirect('student_list')
    else:
        messages.info(
                request, 
                f"Student '{student.name}' Roll_no: {student.roll_no}"
            )
        form = StudentForm(instance=student)
    context = {'form': form, 'student': student}
    return render(request, 'StudentManage_app/edit.html', context)
 

@login_required
@permission_required('StudentManage_app.delete_student', raise_exception=True)
def delete_student(request, id):
    student = get_object_or_404(Student, id=id)
    if request.method == 'POST':
        student.delete()
        cache.delete('dashboard_stats')
        return redirect('student_list')
    context={'student': student}
    return render(request, 'StudentManage_app/student_confirm_delete.html', context)

# ====================================================================================================================



# ========DEPARTMENT CRUD (Admin)=====================================
@login_required
@permission_required('StudentManage_app.view_department', raise_exception=True)
def department_list(request):
    departments = Department.objects.select_related('hod').all()
    hod_count = departments.filter(hod__isnull=False).count()
    context= {
        'departments': departments,
        'hod_count': hod_count
    }
    return render(request, 'StudentManage_app/Dept/departments.html', context)

@login_required
@permission_required('StudentManage_app.add_department', raise_exception=True)
def add_department(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        
        if form.is_valid():
            department=form.save()
            cache.delete('dashboard_stats')
            messages.success(
                request, 
                f"Department '{department.name}' Created successfully! "
            )
            return redirect('department_list')
    else:
        form = DepartmentForm()
    context = {'form': form}
    return render(request, 'StudentManage_app/Dept/add_department.html', context)

 
@login_required
@permission_required('StudentManage_app.view_department', raise_exception=True)
def department_detail(request, id):
    department = get_object_or_404(Department, id=id)
    context = {'department': department}
    return render(request, 'StudentManage_app/Dept/department_detail.html', context)

 
@login_required
@permission_required('StudentManage_app.change_department', raise_exception=True)
def edit_department(request, id):
    department = get_object_or_404(Department, id=id)
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        
        if form.is_valid():
            form.save()
            cache.delete('dashboard_stats')
            messages.success(
                request, 
                f"Department '{department.name}' Updated successfully! "
            )
            return redirect('department_list')
    else:
        form = DepartmentForm(instance=department)
    context = {'form': form, 'department': department}
    return render(request, 'StudentManage_app/Dept/edit_department.html', context)


@login_required
@permission_required('StudentManage_app.delete_department', raise_exception=True)
def delete_department(request, id):
    department = get_object_or_404(Department, id=id)
    if request.method == 'POST':
        department.delete()
        cache.delete('dashboard_stats')
        return redirect('department_list')
    context={'department': department}
    return render(request, 'StudentManage_app/Dept/department_confirm_delete.html', context)


# =============================================================================================


# ===================SUBJECT CRUD========================================

@login_required
@permission_required('StudentManage_app.add_subject', raise_exception=True)
def subject_create(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        
        if form.is_valid():
            subject=form.save()
            cache.delete('dashboard_stats')
            messages.success(
                request, 
                f"Subject '{subject.subject_name}' Created successfully! "
            )
            return redirect('subject_list')
    else:
        form = SubjectForm()
    return render(request, 'StudentManage_app/sub/subject_form.html', {'form': form})


@login_required
@permission_required('StudentManage_app.view_subject', raise_exception=True)
def subject_list(request):
    
    departments = Department.objects.annotate(
        subject_count=Count('subjects'),
        total_credits=Sum('subjects__credits'),
    ).order_by('name')
    context = {'departments': departments}
    return render(request, 'StudentManage_app/sub/subject_list.html', context)

 
@login_required
@permission_required('StudentManage_app.view_subject', raise_exception=True)
def subject_select(request):
    if request.method == 'POST':
        form = SubjectSelectForm(request.POST)
        if form.is_valid():
            subject = form.cleaned_data['subject']
            return redirect('subject_detail', id=subject.id)
    else:
        form = SubjectSelectForm()
    
    return render(request, 'StudentManage_app/sub/subject_select.html', {
        'form': form,
        'subjects': Subject.objects.all().order_by('subject_name')
    })


@login_required
@permission_required('StudentManage_app.view_subject', raise_exception=True)
def subject_department_list(request, department_id):
    department = get_object_or_404(Department, id=department_id)
    subjects = Subject.objects.filter(department=department).order_by('year', 'semester', 'subject_name')
    grouped_subjects = defaultdict(list)
    for subject in subjects:
        key = (subject.year, subject.semester)
        grouped_subjects[key].append(subject)
    grouped_data = []
    for key, subjects in grouped_subjects.items():
        total_credits = sum(subject.credits for subject in subjects)
        grouped_data.append({
            'year': key[0],
            'semester': key[1],
            'subjects': subjects,
            'total_credits': float(total_credits),
        })
    context = {
        'department': department,
        'grouped_data': grouped_data,
    }
    return render(request, 'StudentManage_app/sub/subject_department_list.html', context)


@login_required
@permission_required('StudentManage_app.view_subject', raise_exception=True)
def subject_detail(request, id):
    subject = get_object_or_404(Subject, id=id)
    return render(request, 'StudentManage_app/sub/subject_detail.html', {'subject': subject})


@login_required
@permission_required('StudentManage_app.change_subject', raise_exception=True)
def subject_update(request, id):
    subject = get_object_or_404(Subject, id=id)
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        
        if form.is_valid():
            subject=form.save()
            messages.success(
                request, 
                f"Subject '{subject.subject_name}' Updated successfully! "
            )
            cache.delete('dashboard_stats')
            return redirect('subject_list')
    else:
        form = SubjectForm(instance=subject)
    return render(request, 'StudentManage_app/sub/subject_form.html', {'form': form})


@login_required
@permission_required('StudentManage_app.delete_subject', raise_exception=True)
def subject_delete(request, id):
    subject = get_object_or_404(Subject, id=id)
    if request.method == 'POST':
        subject.delete()
        cache.delete('dashboard_stats')
        return redirect('subject_list')
    return render(request, 'StudentManage_app/sub/subject_confirm_delete.html', {'subject': subject})


# ========================================================================================================================



# =======TEACHER CRUD (Admin)============================
@login_required
@permission_required('StudentManage_app.view_teacher', raise_exception=True)
def teacher_list(request):
    teachers = Teacher.objects.all()
    return render(request, "StudentManage_app/tech/teachers.html", {"teachers": teachers})

@login_required
@permission_required('StudentManage_app.add_teacher', raise_exception=True)
def add_teacher(request):
    """Create new teacher using Django form validation."""
    if request.method == 'POST':
        form = TeacherForm(request.POST)
        if form.is_valid():
            teacher = form.save()
            cache.delete('dashboard_stats')
            messages.success(
                request, 
                f"Teacher '{teacher.name}' created successfully! Login ID: {teacher.teacher_id}"
            )
            return redirect('teacher_list')
        else:
            # Form errors are automatically available in template
            messages.error(request, "Please correct the errors below.")
    else:
        form = TeacherForm()
    
    return render(request, 'StudentManage_app/tech/add_teacher.html', {
        'form': form,
        'is_edit': False,
    })

 
@login_required
@permission_required('StudentManage_app.view_teacher', raise_exception=True)
def teacher_detail(request, id):
    teacher = get_object_or_404(Teacher, id=id)
    context = {
        'teacher': teacher,
        'department': teacher.headed_departments.first()
    }
    return render(request, 'StudentManage_app/tech/teacher_detail.html', context)


@login_required
@permission_required('StudentManage_app.change_teacher', raise_exception=True)
def edit_teacher(request, id):
    """Edit existing teacher using Django form."""
    teacher = get_object_or_404(Teacher, id=id)
    
    if request.method == 'POST':
        form = TeacherForm(request.POST, instance=teacher)
        if form.is_valid():
            teacher = form.save()
            cache.delete('dashboard_stats')
            messages.success(request, f"Teacher '{teacher.name}' updated successfully!")
            return redirect('teacher_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = TeacherForm(instance=teacher)
    
    return render(request, 'StudentManage_app/tech/add_teacher.html', {
        'form': form,
        'teacher': teacher,
        'is_edit': True,
    })
    
    
@login_required
@permission_required('StudentManage_app.delete_teacher', raise_exception=True)
def delete_teacher(request, id):
    teacher = get_object_or_404(Teacher, id=id)
    if request.method == 'POST':
        teacher.delete()
        cache.delete('dashboard_stats')
        return redirect('teacher_list')
    return render(request, 'StudentManage_app/tech/teacher_confirm_delete.html', {'teacher': teacher})

# =====================================================================================================



# =========ATTENDANCE (Teacher Portal)===================================
@teacher_login_required
def attendance_dashboard(request):
    teacher = get_teacher(request)
    # today = timezone.now().date() this gives time (-5.30hrs)
    today = timezone.localdate() #gives the correct local time
    # Teacher's stats
    my_sessions_today = AttendanceSession.objects.filter(teacher=teacher, date=today).count()
    my_total_sessions = AttendanceSession.objects.filter(teacher=teacher).count()
    recent_sessions = AttendanceSession.objects.filter(teacher=teacher ).select_related('subject').order_by('-date', '-start_time')[:10]
        
    # Global stats
    total_students = Student.objects.filter(attendances__session__teacher=teacher).distinct().count()
    today_records = Attendance.objects.filter(session__teacher=teacher,session__date=today)
    present_today = today_records.filter(status='Present').count()
    absent_today = today_records.filter(status='Absent').count()
    late_today = today_records.filter(status='Late').count()
    
      # Added this section:
    students = Student.objects.filter(attendances__session__teacher=teacher).distinct().select_related('department').prefetch_related('attendances')

    students_list = []
    for student in students:
        student_attendances = student.attendances.filter(session__teacher=teacher)
        total = student_attendances.count()
        present = student_attendances.filter(status='Present').count()
        absent = student_attendances.filter(status='Absent').count()
        late = student_attendances.filter(status='Late').count()
        percentage = round((present / total * 100), 1) if total > 0 else 0
    
        students_list.append({
            'student': student,
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'percentage': percentage,
        })
    
    context = {
        'teacher': teacher,
        'my_sessions_today': my_sessions_today,
        'my_total_sessions': my_total_sessions,
        'total_students': total_students,
        'present_today': present_today,
        'absent_today': absent_today,
        'late_today': late_today,
        'recent_sessions': recent_sessions,
        'students_list': students_list,
    }
    
    return render(request, 'StudentManage_app/attendance/dashboard.html', context)


@teacher_login_required
def session_create(request):
    teacher = get_teacher(request)
    if request.method == 'POST':
        form = AttendanceSessionForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            if AttendanceSession.objects.filter(
                subject=data['subject'], teacher=teacher, 
                date=data['date'], period=data['period']
            ).exists():
                messages.error(request, "A session already exists for this subject, date and period.")
                return redirect('session_create')
            
            session = form.save(commit=False)
            session.teacher = teacher
            session.status = 'scheduled'
            session.save()
            
            messages.success(request, "Attendance session created successfully!")
            cache.delete('dashboard_stats')
            return redirect('take_attendance', session_id=session.id)
    else:
        form = AttendanceSessionForm()
    
    # Group subjects for template - CONVERT ALL TO REGULAR DICTS
    subjects_grouped = {}
    for subject in Subject.objects.select_related('department').order_by('department__name', 'year', 'semester', 'subject_name'):
        dept_name = subject.department.name
        year_sem = f"{subject.get_year_display()}, {subject.get_semester_display()}"
        
        if dept_name not in subjects_grouped:
            subjects_grouped[dept_name] = {}
        if year_sem not in subjects_grouped[dept_name]:
            subjects_grouped[dept_name][year_sem] = []
        
        subjects_grouped[dept_name][year_sem].append(subject)
    
    context = {
        'form': form,
        'teacher': teacher,
        'subjects_grouped': subjects_grouped,
    }
    return render(request, 'StudentManage_app/attendance/session_form.html', context)


@teacher_login_required
def session_list(request):
    teacher = get_teacher(request)
    
    sessions = AttendanceSession.objects.filter(
        teacher=teacher
    ).select_related('subject').annotate(
        attendance_rate=Round(Case(
            When(total_students__gt=0, then=F('present_count') * 100.0 / F('total_students')),
            default=0,
            output_field=FloatField()
        ))
    ).order_by('-date', '-start_time')
    
    # Filters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    subject_id = request.GET.get('subject')
    status_filter = request.GET.get('status')
    
    if date_from:
        sessions = sessions.filter(date__gte=date_from)
    if date_to:
        sessions = sessions.filter(date__lte=date_to)
    if subject_id:
        sessions = sessions.filter(subject_id=subject_id)
    if status_filter:
        sessions = sessions.filter(status=status_filter)
    
    # Stats
    total_sessions = sessions.count()
    today_sessions = sessions.filter(date=timezone.localdate()).count()
    completed_sessions = sessions.filter(is_completed=True).count()
    
    subjects = Subject.objects.all()
    context={
        'teacher': teacher,
        'sessions': sessions,
        'subjects': subjects,
        'total_sessions': total_sessions,
        'today_sessions': today_sessions,
        'completed_sessions': completed_sessions,
    }
    return render(request, 'StudentManage_app/attendance/session_list.html', context)


@teacher_login_required
def session_detail(request, session_id):
    """Session detail with full analytics"""
    session = get_object_or_404(
        AttendanceSession.objects.select_related('subject', 'teacher'), 
        id=session_id
    )
    teacher = get_teacher(request)
    
    if session.teacher != teacher and not teacher.is_teacher_admin:
        messages.error(request, "You can only view your own sessions.")
        return redirect('session_list')
    
    records = session.records.select_related('student').order_by('student__roll_no')
    
    # Devices used by 2+ different students in this session → proxy suspects
    shared_devices = set(
        Attendance.objects.filter(session=session)
        .exclude(device_id='')
        .values('device_id')
        .annotate(n=Count('student', distinct=True))
        .filter(n__gte=2)
        .values_list('device_id', flat=True)
    )
    # device_counts = Counter(r.device_id for r in records if r.device_id)
    device_counts = Counter(records.filter(checkin_method='qr_scan').exclude(device_id='').values_list('device_id', flat=True))
    flagged_devices = {dev for dev, count in device_counts.items() if count > 1}
    
    for r in records:
        r.is_flagged = r.device_id in flagged_devices
    
    # Stats — FIXED: all four counts
    total = records.count()
    present = records.filter(status='Present').count()
    absent = records.filter(status='Absent').count()
    late = records.filter(status='Late').count()
    excused = records.filter(status='Excused').count()
    
    # Check-in methods breakdown
    qr_checkins = records.filter(checkin_method='qr_scan').count()
    manual_checkins = records.filter(checkin_method='manual').count()
    
    context = {
        'session': session,
        'records': records,
        'teacher': teacher,
        'has_proxy_flags': bool(flagged_devices),
        'shared_devices': shared_devices,
        'stats': {
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'excused': excused,
            'percentage': round((present / total * 100), 1) if total else 0,
            'qr_checkins': qr_checkins,
            'manual_checkins': manual_checkins,
            
        }
    }
    return render(request, 'StudentManage_app/attendance/session_detail.html', context)

# ============ ATTENDANCE TAKING ============

@teacher_login_required
def take_attendance(request, session_id):
    """Take attendance — manual or prepare for QR"""
    session = get_object_or_404(AttendanceSession, id=session_id)
    teacher = get_teacher(request)
    
    if session.teacher != teacher and not teacher.is_teacher_admin:
        messages.error(request, "You can only take attendance for your own sessions.")
        return redirect('session_list')
    
    if session.is_completed:
        messages.warning(request, "This session is already completed.")
        return redirect('session_detail', session_id=session.id)
    
    # Get eligible students
    students = Student.objects.filter(
        department=session.subject.department,
        year=session.subject.year
    ).order_by('roll_no')
    
    if request.method == 'POST':
        present_count = absent_count = late_count = excused_count = 0
        
        with transaction.atomic():
            for student in students:
                status = request.POST.get(f'student_{student.id}', 'Absent')
                remark = request.POST.get(f'remark_{student.id}', '')
                
                Attendance.objects.update_or_create(
                    session=session,
                    student=student,
                    defaults={
                        'status': status, 
                        'remarks': remark,
                        'marked_by': teacher,
                        'checkin_method': 'manual'
                    }
                )
                
                if status == 'Present':
                    present_count += 1
                elif status == 'Absent':
                    absent_count += 1
                elif status == 'Late':
                    late_count += 1
                elif status == 'Excused':
                    excused_count += 1
            
            session.is_completed = True
            session.status = 'completed'
            session.total_students = students.count()
            session.present_count = present_count
            session.absent_count = absent_count
            session.late_count = late_count
            session.excused_count = excused_count
            session.save()
        
        messages.success(
            request, 
            f"Attendance saved! Present: {present_count}, Absent: {absent_count}, "
            f"Late: {late_count}, Excused: {excused_count}"
        )
        return redirect('session_detail', session_id=session.id)
    
    existing_records = {rec.student_id: rec for rec in session.records.all()}
    
    context = {
        'session': session,
        'students': students,
        'existing_records': existing_records,
        'status_choices': Attendance.STATUS_CHOICES,
        'teacher': teacher,
    }
    return render(request, 'StudentManage_app/attendance/take_attendance.html', context)


@teacher_login_required
def edit_attendance(request, session_id):
    session = get_object_or_404(AttendanceSession, id=session_id)
    teacher = get_teacher(request)
    
    if session.teacher != teacher and not teacher.is_teacher_admin:
        messages.error(request, "You can only edit your own sessions.")
        return redirect('session_list')
    
    if request.method == 'POST':
        present_count = absent_count = late_count = excused_count = 0
        
        with transaction.atomic():
            for record in session.records.all():
                new_status = request.POST.get(f'student_{record.student.id}', record.status)
                new_remark = request.POST.get(f'remark_{record.student.id}', record.remarks or '')
                
                record.status = new_status
                record.remarks = new_remark
                record.marked_by = teacher
                record.save()
                
                if new_status == 'Present':
                    present_count += 1
                elif new_status == 'Absent':
                    absent_count += 1
                elif new_status == 'Late':
                    late_count += 1
                elif new_status == 'Excused':
                    excused_count += 1
            
            session.present_count = present_count
            session.absent_count = absent_count
            session.late_count = late_count
            session.excused_count = excused_count
            session.save()
        
        messages.success(request, "Attendance updated successfully!")
        return redirect('session_detail', session_id=session.id)
    
    records = session.records.select_related('student').order_by('student__roll_no')
    context = {
        'session': session,
        'records': records,
        'status_choices': Attendance.STATUS_CHOICES,
        'teacher': teacher,
    }
    return render(request, 'StudentManage_app/attendance/edit_attendance.html', context)

# @teacher_login_required
# def session_security_events(request, session_id):
#     session = get_object_or_404(AttendanceSession, id=session_id)
#     events = SecurityEvent.objects.filter(session=session).select_related('student')[:50]
#     return render(request, 'StudentManage_app/attendance/security_events.html',
#                   {'session': session, 'events': events})
@teacher_login_required
def session_security_events(request, session_id):
    session = get_object_or_404(AttendanceSession, id=session_id)
    # Teachers can only see their own sessions (admins see all)
    if request.teacher != session.teacher and not request.teacher.is_teacher_admin:
        messages.error(request, "You can only view security events for your own sessions.")
        return redirect('session_list')
    # events = SecurityEvent.objects.filter(session=session).select_related('student')[:50]
    events = SecurityEvent.objects.filter(Q(session=session) | Q(session__isnull=True)).select_related('student').order_by('-created_at')[:50]
    return render(request, 'StudentManage_app/attendance/security_events.html',
                  {'teacher': request.teacher, 'session': session, 'events': events})
    
    
    
# ============ QR CODE SYSTEM ============(new added)
@teacher_login_required
def generate_qr(request, session_id):
    """Generate QR code for student self check-in"""
    session = get_object_or_404(AttendanceSession, id=session_id)
    teacher = get_teacher(request)
    
    if session.teacher != teacher:
        messages.error(request, "You can only generate QR for your own sessions.")
        return redirect('session_list')
    
    if session.is_completed:
        messages.warning(request, "Cannot generate QR for completed session.")
        return redirect('session_detail', session_id=session.id)
    
    # Generate/refresh QR
    session.regenerate_qr(minutes_valid=15)
    session.status = 'ongoing'
    session.save(update_fields=['status'])
    
    # Build QR URL
    qr_url = request.build_absolute_uri(
        reverse('qr_checkin', kwargs={'qr_uuid': session.qr_uuid})
    )
    
    # Generate QR image as SVG
    qr_svg = None
    try:
        import qrcode
        import qrcode.image.svg
        from io import BytesIO
        
        print("=" * 50)
        print("Generating QR for URL:", qr_url)
        
        factory = qrcode.image.svg.SvgImage
        qr = qrcode.make(qr_url, image_factory=factory)
        buffer = BytesIO()
        qr.save(buffer)
        qr_svg = buffer.getvalue().decode('utf-8')
        
        print("QR SVG LENGTH:", len(qr_svg))
        print("QR SVG START:", qr_svg[:200])
        print("=" * 50)
        
    except Exception as e:
        print("QR GENERATION ERROR:", str(e))
        import traceback
        traceback.print_exc()
    
    messages.success(request, f"QR Code generated! Valid for 15 minutes.")
    
    context = {
        'session': session,
        'qr_svg': qr_svg,
        'qr_url': qr_url,
        'expires_at': session.qr_expires_at,
        'is_valid': session.is_qr_valid,
    }
    return render(request, 'StudentManage_app/attendance/qr_display.html', context)

@teacher_login_required
def qr_display(request, session_id):
    """Display QR code for students to scan"""
    session = get_object_or_404(AttendanceSession, id=session_id)
    teacher = get_teacher(request)
    
    if session.teacher != teacher:
        messages.error(request, "Access denied.")
        return redirect('session_list')
    
    qr_url = request.build_absolute_uri(
        reverse('qr_checkin', kwargs={'qr_uuid': session.qr_uuid})
    )
    
    # Generate SVG QR
    factory = qrcode.image.svg.SvgImage
    qr = qrcode.make(qr_url, image_factory=factory)
    buffer = BytesIO()
    qr.save(buffer)
    qr_svg = buffer.getvalue().decode('utf-8')
    
    context = {
        'session': session,
        'qr_svg': qr_svg,
        'qr_url': qr_url,
        'expires_at': session.qr_expires_at,
        'is_valid': session.is_qr_valid,
    }
    return render(request, 'StudentManage_app/attendance/qr_display.html', context)


def qr_checkin(request, qr_uuid):
    """Student QR check-in page - NO LOGIN REQUIRED"""
    session = get_object_or_404(AttendanceSession, qr_uuid=qr_uuid)
    
    # Check if QR is enabled and not expired
    if not session.qr_enabled or not session.is_qr_valid:
        return render(request, 'StudentManage_app/attendance/qr_expired.html', {
            'message': 'This QR code has expired or been disabled.'
        })
    
    # Calculate remaining time
    expires_in = int((session.qr_expires_at - timezone.now()).total_seconds() / 60)
    
    if request.method == 'POST':
        form = QRCheckinForm(request.POST)
        if form.is_valid():
            roll_no = form.cleaned_data['roll_no']
            student_name = form.cleaned_data['student_name']
            
            try:
                student = Student.objects.get(roll_no=roll_no)
                
                # ✅ FIX: Validate via session.subject (department & year)
                if student.department != session.subject.department:
                    messages.error(request, 
                        f'You are not eligible for this session. '
                        f'This session is for {session.subject.department.name} department only.')
                    return render(request, 'StudentManage_app/attendance/qr_checkin.html', {
                        'session': session,
                        'form': form,
                        'expires_in': max(0, expires_in),
                    })
                
                if student.year != session.subject.year:
                    messages.error(request, 
                        f'You are not eligible for this session. '
                        f'This session is for {session.subject.year} year only.')
                    return render(request, 'StudentManage_app/attendance/qr_checkin.html', {
                        'session': session,
                        'form': form,
                        'expires_in': max(0, expires_in),
                    })
                
                # Verify name matches (optional security)
                if student.name.lower().strip() != student_name.lower().strip():
                    messages.error(request, 'Name does not match our records.')
                else:
                    # Check if already marked
                    existing = Attendance.objects.filter(session=session, student=student).first()
                    if existing:
                        return redirect(reverse('qr_success', kwargs={
                            'attendance_id': existing.id
                        }))
                    else:
                        # Mark attendance
                        attendance = Attendance.objects.create(
                            session=session,
                            student=student,
                            status='Present',
                            checkin_method='qr_scan'
                        )
                        return redirect(reverse('qr_success', kwargs={
                            'attendance_id': attendance.id
                        }))
                        
            except Student.DoesNotExist:
                messages.error(request, 'Student not found. Please check your roll number.')
    else:
        form = QRCheckinForm()
    
    return render(request, 'StudentManage_app/attendance/qr_checkin.html', {
        'session': session,
        'form': form,
        'expires_in': max(0, expires_in),
    })

def qr_success(request, attendance_id):
    """Success page after QR check-in"""
    attendance = get_object_or_404(Attendance, id=attendance_id)
    session = attendance.session
    student = attendance.student
    
    return render(request, 'StudentManage_app/attendance/qr_success.html', {
        'session': session,
        'student': student,
        'marked_at': timezone.now(),
    })

# ======================== REPORTS ========================

@teacher_login_required
def attendance_report(request):
    teacher = get_teacher(request)
    form = AttendanceFilterForm(request.GET or None)
    
    records = Attendance.objects.select_related(
        'student', 'session', 'session__subject'
    ).filter(session__teacher=teacher).order_by('-session__date', '-session__start_time')
    
     
    # Apply filters directly from GET parameters
    subject_search = request.GET.get('subject', '').strip()
    student_search = request.GET.get('student', '').strip()
    status = request.GET.get('status', '')
    checkin_method = request.GET.get('checkin_method', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Apply filters from form
    if form.is_valid():
        data = form.cleaned_data
        # if data.get('subject'):
        #     records = records.filter(session__subject=data['subject'])
        
        if data.get('subject'):
            records = records.filter(
                session__subject__subject_name__icontains=data['subject']
            )
            
        if data.get('student'):
            search_term = data['student']
            records = records.filter(
                Q(student__name__icontains=search_term) |
                Q(student__roll_no__icontains=search_term)
            )
        
        # if data.get('student'):
        #     records = records.filter(student=data['student'])
        if data.get('date_from'):
            records = records.filter(session__date__gte=data['date_from'])
        if data.get('date_to'):
            records = records.filter(session__date__lte=data['date_to'])
        if data.get('status'):
            records = records.filter(status=data['status'])
        if data.get('checkin_method'):
            records = records.filter(checkin_method=data['checkin_method'])
    
    # Summary stats
    total_records = records.count()
    present_count = records.filter(status='Present').count()
    absent_count = records.filter(status='Absent').count()
    late_count = records.filter(status='Late').count()
    qr_count = records.filter(checkin_method='qr_scan').count()
    
    # Pagination
    paginator = Paginator(records, 15)  # 15 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'form': form,
        'records': page_obj,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'qr_adoption': round((qr_count / total_records * 100), 1) if total_records else 0,
        'is_paginated': page_obj.has_other_pages(),
        'teacher': teacher,
    }
    return render(request, 'StudentManage_app/attendance/attendance_report.html', context)


#Individual student attendance analytics
@teacher_login_required
def student_attendance_detail(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    teacher = get_teacher(request)

    attendances = student.attendances.select_related(
        'session', 'session__subject'
    ).filter(session__teacher=teacher).order_by('-session__date')

    total = attendances.count()
    present = attendances.filter(status='Present').count()
    absent = attendances.filter(status='Absent').count()
    late = attendances.filter(status='Late').count()
    excused = attendances.filter(status='Excused').count()

    # Determine which semesters based on year
    # 1st Year -> Sem 1 & 2, 2nd Year -> Sem 3 & 4, etc.
    year_num = 0
    if student.year:
        year_str = str(student.year).lower()
        if '1' in year_str or 'first' in year_str:
            year_num = 1
        elif '2' in year_str or 'second' in year_str:
            year_num = 2
        elif '3' in year_str or 'third' in year_str:
            year_num = 3
        elif '4' in year_str or 'fourth' in year_str:
            year_num = 4

    sem1_num = (year_num - 1) * 2 + 1  # e.g., 2nd year -> 3
    sem2_num = (year_num - 1) * 2 + 2  # e.g., 2nd year -> 4

    sem1_label = f"{sem1_num}{'st' if sem1_num == 1 else 'nd' if sem1_num == 2 else 'rd' if sem1_num == 3 else 'th'} Semester"
    sem2_label = f"{sem2_num}{'st' if sem2_num == 1 else 'nd' if sem2_num == 2 else 'rd' if sem2_num == 3 else 'th'} Semester"

    # Subject-wise breakdown - SPLIT BY SEMESTER
    subjects = Subject.objects.filter(department=student.department, year=student.year)

    semester_1_stats = []
    semester_2_stats = []

    for subject in subjects:
        sub_total = attendances.filter(session__subject=subject).count()
        sub_present = attendances.filter(session__subject=subject, status='Present').count()
        sub_late = attendances.filter(session__subject=subject, status='Late').count()
        sub_percentage = (sub_present / sub_total * 100) if sub_total > 0 else 0

        subject_data = {
            'name': subject.subject_name,
            'total': sub_total,
            'present': sub_present,
            'late': sub_late,
            'percentage': round(sub_percentage, 1)
        }

        # Split based on semester field
        if hasattr(subject, 'semester'):
            sem_val = subject.semester
            # Handle both int and string semester values
            if isinstance(sem_val, str):
                sem_val = int(''.join(filter(str.isdigit, sem_val))) if any(c.isdigit() for c in sem_val) else 0

            if sem_val == sem1_num:
                semester_1_stats.append(subject_data)
            elif sem_val == sem2_num:
                semester_2_stats.append(subject_data)
            else:
                # Fallback: if semester doesn't match expected, put in sem 1
                semester_1_stats.append(subject_data)
        else:
            # If no semester field, try to infer from subject name/code
            sem_in_name = ''.join(filter(str.isdigit, subject.subject_name))
            if sem_in_name:
                sem_in_name = int(sem_in_name)
                if sem_in_name == sem1_num:
                    semester_1_stats.append(subject_data)
                elif sem_in_name == sem2_num:
                    semester_2_stats.append(subject_data)
                else:
                    semester_1_stats.append(subject_data)
            else:
                semester_1_stats.append(subject_data)

    context = {
        'student': student,
        'attendances': attendances,
        'teacher': teacher,
        'stats': {
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'excused': excused,
            'percentage': round((present / total * 100), 1) if total else 0
        },
        'semester_1_stats': semester_1_stats,
        'semester_2_stats': semester_2_stats,
        'sem1_label': sem1_label,
        'sem2_label': sem2_label,
        'sem1_num': sem1_num,
        'sem2_num': sem2_num,
    }
    return render(request, 'StudentManage_app/attendance/student_detail.html', context)


@teacher_login_required
def low_attendance_report(request):
    teacher = get_teacher(request)
    
    form = LowAttendanceFilterForm(request.GET or None)
    threshold = 75
    
    if form.is_valid():
        threshold = form.cleaned_data.get('threshold', 75)
    
    # Get all students with attendance data for this teacher
    all_students = Student.objects.filter(
        attendances__session__teacher=teacher
    ).annotate(
        total=Count('attendances', distinct=True),
        present=Count('attendances', filter=Q(attendances__status='Present'), distinct=True),
        absent=Count('attendances', filter=Q(attendances__status='Absent'), distinct=True),
        late=Count('attendances', filter=Q(attendances__status='Late'), distinct=True),
        excused=Count('attendances', filter=Q(attendances__status='Excused'), distinct=True)
    ).annotate(
        percentage=Case(
            When(total__gt=0, then=F('present') * 100.0 / F('total')),
            default=0,
            output_field=FloatField()
        )
    )
    
    # Filter low attendance
    low_students = all_students.filter(percentage__lt=threshold).order_by('percentage')
    
    # Stats for all students
    total_students = all_students.count()
    at_risk_count = low_students.count()
    critical_count = all_students.filter(percentage__lt=50).count()
    avg_attendance = all_students.aggregate(avg=Avg('percentage'))['avg'] or 0
    
    # Paginate
    paginator = Paginator(low_students, 20)
    page = request.GET.get('page')
    page_obj = paginator.get_page(page)
    
    # Build student data
    low_attendance_students = [
        {
            'student': student,
            'total': student.total,
            'present': student.present,
            'absent': student.absent,
            'late': student.late,
            'excused': student.excused,
            'percentage': round(student.percentage, 1),
            'last_absent': Attendance.objects.filter(
                student=student, status='Absent'
            ).order_by('-session__date').first()
        }
        for student in page_obj
    ]
    
    context = {
        'form': form,
        'students': low_attendance_students,
        'page_obj': page_obj,
        'threshold': threshold,
        'teacher': teacher,
        'total_students': total_students,
        'at_risk_count': at_risk_count,
        'critical_count': critical_count,
        'avg_attendance': round(avg_attendance, 1),
    }
    return render(request, 'StudentManage_app/attendance/low_attendance.html', context)



@teacher_login_required
@require_POST
def send_attendance_alert(request, student_id):
    """Send alert when teacher clicks the bell icon."""
    
    student = get_object_or_404(Student, id=student_id)
    teacher = get_teacher(request)
    
    # Get attendance stats
    attendances = student.attendances.filter(session__teacher=teacher)
    total = attendances.count()
    present = attendances.filter(status='Present').count()
    absent = attendances.filter(status='Absent').count()
    late = attendances.filter(status='Late').count()
    percentage = round((present / total * 100), 1) if total else 0
    
    # Get the subject with LOWEST attendance (the problematic one)
    from django.db.models import Count, Q
    subject_stats = []
    for subject in Subject.objects.filter(sessions__teacher=teacher).distinct():
        sub_attendances = attendances.filter(session__subject=subject)
        sub_total = sub_attendances.count()
        if sub_total > 0:
            sub_present = sub_attendances.filter(status='Present').count()
            sub_percentage = round((sub_present / sub_total * 100), 1)
            subject_stats.append({
                'subject': subject,
                'percentage': sub_percentage
            })
    
    # Find the subject with lowest attendance
    low_subject = None
    if subject_stats:
        low_subject = min(subject_stats, key=lambda x: x['percentage'])['subject']
    
    stats = {
        'total': total,
        'present': present,
        'absent': absent,
        'late': late,
        'percentage': percentage,
    }
    
    # Send email WITH subject data
    service = AttendanceAlertService()
    result = service.send_alert(student, stats, low_subject)  # <-- PASS SUBJECT HERE
    
    # Show message on page
    if result['success']:
        messages.success(request, f"Alert sent to {student.name}")
    else:
        messages.error(request, f"Failed: {result['message']}")
    
    return JsonResponse(result)
# ============================================================
# FEES
# ============================================================

def fee_list(request):
    fees = Fee.objects.all()
    return render(request, 'StudentManage_app/fees.html', {'fees': fees})


def user_list(request):
    users = User.objects.all()
    return render(request, 'StudentManage_app/users.html', {'users': users})


def profile(request):
    return render(request, 'StudentManage_app/profile.html')


from django.shortcuts import render

def custom_404(request, exception):
    if request.path.startswith('/portal/'):
        return render(request, 'Student_Portal/404.html', status=404)   # student portal page
    return render(request, '404.html', status=404)            # your existing admin page

def custom_403(request, exception=None):
    if request.path.startswith('/portal/'):
        return render(request, 'Student_Portal/403.html', status=403)   # student portal page
    return render(request, '403.html', status=403)            # your existing admin pages