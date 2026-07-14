# import time
# from functools import wraps

# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib import messages
# from django.utils import timezone
# from django.db.models import Count, Q, Avg, Sum

# from StudentManage_app.models import Student, Attendance, AttendanceSession, Department, Subject
# from Student_Results.models import StudentResult, SubjectTotalMarks, SemesterGradeSheet, ExamType


# # ============== DECORATOR ==============
# #for checking if student is logged in or not
# def student_login_required(view_func):
#     @wraps(view_func)
#     def wrapper(request, *args, **kwargs):
#         student_id = request.session.get('student_id')
        
#         if not student_id:
#             messages.error(request, "Please login as student to access this page.")
#             return redirect('student_portal_login')
        
#         try:
#             student = Student.objects.get(id=student_id, is_student_active=True)
#             request.student = student
#         except Student.DoesNotExist:
#             if 'student_id' in request.session:
#                 del request.session['student_id']
#             messages.error(request, "Session expired. Please login again.")
#             return redirect('student_portal_login')
        
#         return view_func(request, *args, **kwargs)
    
#     return wrapper


# def get_portal_student(request):
#     """Helper to get current student from portal session"""
#     student_id = request.session.get('portal_student_id')
#     if student_id:
#         try:
#             return Student.objects.get(id=student_id, is_student_active=True)
#         except Student.DoesNotExist:
#             if 'portal_student_id' in request.session:
#                 del request.session['portal_student_id']
#     return None


# # ============== AUTH ==============
# def student_portal_login(request):
#     """Student portal login - separate session from teacher portal"""
#     if request.session.get('portal_student_id'):
#         return redirect('student_portal_dashboard')
    
#     if request.method == 'POST':
#         roll_no = request.POST.get('roll_no', '').strip()
#         password = request.POST.get('password', '').strip()
        
#         if not roll_no or not password:
#             messages.error(request, 'Both Roll Number and Password are required.')
#             return render(request, 'Student_Portal/stds/login.html')
        
#         try:
#             student = Student.objects.get(roll_no=roll_no, is_student_active=True)
            
#             if student.check_password(password):
#                 request.session['portal_student_id'] = student.id
#                 request.session.modified = True
#                 request.session.set_expiry(3600)
                
#                 student.last_login = timezone.now()
#                 student.save(update_fields=['last_login'])
                
#                 messages.success(request, f'Welcome, {student.name}!')
#                 return redirect('student_portal_dashboard')
#             else:
#                 time.sleep(0.5)
#                 messages.error(request, 'Invalid password. Please try again.')
                
#         except Student.DoesNotExist:
#             time.sleep(0.5)
#             messages.error(request, 'Roll number not found.')
    
#     return render(request, 'Student_Portal/stds/login.html')


# def student_portal_logout(request):
#     """Logout from student portal only"""
#     for key in ['portal_student_id']:
#         request.session.pop(key, None)
#     messages.success(request, "You have been logged out successfully.")
#     return redirect('student_portal_login')


# # ============== DASHBOARD (Read-Only Overview) ==============
# @student_login_required
# def student_portal_dashboard(request):
#     """Dashboard showing overview from all apps"""
#     student = get_portal_student(request)
    
#     # --- From StudentManage_app ---
#     # Attendance stats
#     attendances = Attendance.objects.filter(student=student)
#     total_classes = attendances.count()
#     present_count = attendances.filter(status='Present').count()
#     absent_count = attendances.filter(status='Absent').count()
#     late_count = attendances.filter(status='Late').count()
#     attendance_pct = round((present_count / total_classes * 100), 1) if total_classes > 0 else 0
    
#     # Recent attendance (last 5)
#     recent_attendance = attendances.select_related('session', 'session__subject').order_by('-session__date')[:5]
    
#     # --- From Student_Results ---
#     # Exam results stats
#     results = StudentResult.objects.filter(student=student)
#     total_exams = results.count()
    
#     # Latest semester grade
#     latest_sheet = SemesterGradeSheet.objects.filter(student=student).order_by('-year', '-semester').first()
    
#     # Subject totals for latest semester
#     subject_totals = []
#     if latest_sheet:
#         subject_totals = SubjectTotalMarks.objects.filter(
#             student=student,
#             semester=latest_sheet.semester,
#             year=latest_sheet.year
#         ).select_related('subject')[:5]
    
#     context = {
#         'student': student,
#         # Attendance
#         'total_classes': total_classes,
#         'present_count': present_count,
#         'absent_count': absent_count,
#         'late_count': late_count,
#         'attendance_pct': attendance_pct,
#         'recent_attendance': recent_attendance,
#         # Results
#         'total_exams': total_exams,
#         'latest_sheet': latest_sheet,
#         'subject_totals': subject_totals,
#     }
#     return render(request, 'Student_Portal/stds/dashboard.html', context)


# # ============== PROFILE (From StudentManage_app) ==============
# @student_login_required
# def student_portal_profile(request):
#     """Student profile - read-only view of student details"""
#     student = get_portal_student(request)
    
#     # Get department HOD
#     hod_name = student.department.hod_name if student.department else "Not Assigned"
    
#     context = {
#         'student': student,
#         'hod_name': hod_name,
#     }
#     return render(request, 'Student_Portal/stds/profile.html', context)


# # ============== ATTENDANCE (From StudentManage_app) ==============
# @student_login_required
# def student_portal_attendance(request):
#     """Student attendance - read-only view from Attendance model"""
#     student = get_portal_student(request)
    
#     # All attendance records
#     attendances = Attendance.objects.filter(
#         student=student
#     ).select_related('session', 'session__subject', 'marked_by').order_by('-session__date', '-session__start_time')
    
#     # Stats
#     total = attendances.count()
#     present = attendances.filter(status='Present').count()
#     absent = attendances.filter(status='Absent').count()
#     late = attendances.filter(status='Late').count()
#     excused = attendances.filter(status='Excused').count()
#     percentage = round((present / total * 100), 1) if total > 0 else 0
    
#     # Subject-wise breakdown
#     subject_stats = {}
#     for att in attendances:
#         subj = att.session.subject if att.session else None
#         subj_name = subj.subject_name if subj else 'Unknown'
#         if subj_name not in subject_stats:
#             subject_stats[subj_name] = {'total': 0, 'present': 0, 'absent': 0, 'late': 0, 'excused': 0, 'subject': subj}
#         subject_stats[subj_name]['total'] += 1
#         subject_stats[subj_name][att.status.lower()] += 1
    
#     # Calculate per-subject percentage
#     for stat in subject_stats.values():
#         stat['percentage'] = round((stat['present'] / stat['total'] * 100), 1) if stat['total'] > 0 else 0
    
#     context = {
#         'student': student,
#         'attendances': attendances,
#         'stats': {
#             'total': total,
#             'present': present,
#             'absent': absent,
#             'late': late,
#             'excused': excused,
#             'percentage': percentage,
#         },
#         'subject_stats': subject_stats.values(),
#     }
#     return render(request, 'Student_Portal/stds/attendance.html', context)


# # ============== RESULTS (From Student_Results) ==============
# @student_login_required
# def student_portal_results(request):
#     """Subject-wise exam results - read-only from StudentResult model"""
#     student = get_portal_student(request)
    
#     # Get all results grouped by subject
#     results = StudentResult.objects.filter(
#         student=student
#     ).select_related('subject', 'exam_type').order_by('subject__subject_name', 'exam_type__order')
    
#     # Group by subject
#     subject_data = {}
#     for r in results:
#         subj_name = r.subject.subject_name
#         if subj_name not in subject_data:
#             subject_data[subj_name] = {
#                 'subject': r.subject,
#                 'exams': [],
#                 'total_weighted': 0,
#                 'total_max': 0,
#             }
#         subject_data[subj_name]['exams'].append(r)
#         subject_data[subj_name]['total_weighted'] += float(r.weighted_marks or 0)
#         subject_data[subj_name]['total_max'] += float(r.weighted_max or 0)
    
#     # Calculate overall percentage per subject
#     for data in subject_data.values():
#         data['overall_percentage'] = round((data['total_weighted'] / data['total_max'] * 100), 1) if data['total_max'] > 0 else 0
    
#     context = {
#         'student': student,
#         'subject_data': subject_data.values(),
#     }
#     return render(request, 'Student_Portal/stds/results.html', context)


# # ============== GRADE CARD (From Student_Results) ==============
# @student_login_required
# def student_portal_grade_card(request):
#     """Semester grade card - read-only from SemesterGradeSheet & SubjectTotalMarks"""
#     student = get_portal_student(request)
    
#     semester = request.GET.get('semester', '')
#     year = request.GET.get('year', '')
    
#     # All semester sheets for this student
#     sheets = SemesterGradeSheet.objects.filter(student=student).order_by('-year', '-semester')
    
#     # Selected semester
#     selected_sheet = None
#     subject_totals = []
    
#     if semester and year:
#         selected_sheet = sheets.filter(semester=semester, year=year).first()
#         if selected_sheet:
#             subject_totals = SubjectTotalMarks.objects.filter(
#                 student=student,
#                 semester=semester,
#                 year=year
#             ).select_related('subject')
    
#     context = {
#         'student': student,
#         'sheets': sheets,
#         'selected_sheet': selected_sheet,
#         'selected_semester': semester,
#         'selected_year': year,
#         'subject_totals': subject_totals,
#         'semester_choices': Subject.SEMESTER_CHOICES,
#         'year_choices': Subject.YEAR_CHOICES,
#     }
#     return render(request, 'Student_Portal/stds/grade_card.html', context)



import time
from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q, Avg, Sum

from StudentManage_app.models import Student, Attendance, AttendanceSession, Department, Subject
from Student_Results.models import StudentResult, SubjectTotalMarks, SemesterGradeSheet, ExamType


# ============== DECORATOR ==============
def portal_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        student_id = request.session.get('portal_student_id')
        
        if not student_id:
            messages.error(request, "Please login to access the Student Portal.")
            return redirect('student_portal_login')
        
        try:
            student = Student.objects.get(id=student_id, is_student_active=True)
            request.portal_student = student
        except Student.DoesNotExist:
            # Clear invalid session
            request.session.pop('portal_student_id', None)
            request.session.modified = True
            messages.error(request, "Session expired. Please login again.")
            return redirect('student_portal_login')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


def get_portal_student(request):
    """Helper to get current student from portal session"""
    student_id = request.session.get('portal_student_id')
    if student_id:
        try:
            return Student.objects.get(id=student_id, is_student_active=True)
        except Student.DoesNotExist:
            request.session.pop('portal_student_id', None)
            request.session.modified = True
    return None


# ============== AUTH ==============
def student_portal_login(request):
    """Student portal login - separate session from teacher portal"""
    # Check if already logged in with VALID session
    student = get_portal_student(request)
    if student:
        return redirect('student_portal_dashboard')
    
    if request.method == 'POST':
        roll_no = request.POST.get('roll_no', '').strip()
        password = request.POST.get('password', '').strip()
        
        if not roll_no or not password:
            messages.error(request, 'Both Roll Number and Password are required.')
            return render(request, 'Student_Portal/stds/login.html')
        
        try:
            student = Student.objects.get(roll_no=roll_no, is_student_active=True)
            
            if student.check_password(password):
                request.session['portal_student_id'] = student.id
                request.session.modified = True
                request.session.set_expiry(3600)
                
                student.last_login = timezone.now()
                student.save(update_fields=['last_login'])
                
                messages.success(request, f'Welcome, {student.name}!')
                return redirect('student_portal_dashboard')
            else:
                time.sleep(0.5)
                messages.error(request, 'Invalid password. Please try again.')
                
        except Student.DoesNotExist:
            time.sleep(0.5)
            messages.error(request, 'Roll number not found.')
    
    return render(request, 'Student_Portal/stds/login.html')


def student_portal_logout(request):
    """Logout from student portal only"""
    request.session.pop('portal_student_id', None)
    request.session.modified = True
    messages.success(request, "You have been logged out successfully.")
    return redirect('student_portal_login')


# ============== DASHBOARD ==============
@portal_login_required
def student_portal_dashboard(request):
    """Dashboard showing overview from all apps"""
    student = request.portal_student
    
    # Attendance stats
    attendances = Attendance.objects.filter(student=student)
    total_classes = attendances.count()
    present_count = attendances.filter(status='Present').count()
    absent_count = attendances.filter(status='Absent').count()
    late_count = attendances.filter(status='Late').count()
    attendance_pct = round((present_count / total_classes * 100), 1) if total_classes > 0 else 0
    
    recent_attendance = attendances.select_related('session', 'session__subject').order_by('-session__date')[:5]
    
    # Results stats
    results = StudentResult.objects.filter(student=student)
    total_exams = results.count()
    
    latest_sheet = SemesterGradeSheet.objects.filter(student=student).order_by('-year', '-semester').first()
    
    subject_totals = []
    if latest_sheet:
        subject_totals = SubjectTotalMarks.objects.filter(
            student=student,
            semester=latest_sheet.semester,
            year=latest_sheet.year
        ).select_related('subject')[:5]
    
    context = {
        'student': student,
        'total_classes': total_classes,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'attendance_pct': attendance_pct,
        'recent_attendance': recent_attendance,
        'total_exams': total_exams,
        'latest_sheet': latest_sheet,
        'subject_totals': subject_totals,
    }
    return render(request, 'Student_Portal/stds/dashboard.html', context)


# ============== PROFILE ==============
@portal_login_required
def student_portal_profile(request):
    student = request.portal_student
    hod_name = student.department.hod_name if student.department else "Not Assigned"
    
    context = {
        'student': student,
        'hod_name': hod_name,
    }
    return render(request, 'Student_Portal/stds/profile.html', context)


# ============== ATTENDANCE ==============
@portal_login_required
def student_portal_attendance(request):
    student = request.portal_student
    
    attendances = Attendance.objects.filter(
        student=student
    ).select_related('session', 'session__subject', 'marked_by').order_by('-session__date', '-session__start_time')
    
    total = attendances.count()
    present = attendances.filter(status='Present').count()
    absent = attendances.filter(status='Absent').count()
    late = attendances.filter(status='Late').count()
    excused = attendances.filter(status='Excused').count()
    percentage = round((present / total * 100), 1) if total > 0 else 0
    
    subject_stats = {}
    for att in attendances:
        subj = att.session.subject if att.session else None
        subj_name = subj.subject_name if subj else 'Unknown'
        if subj_name not in subject_stats:
            subject_stats[subj_name] = {'total': 0, 'present': 0, 'absent': 0, 'late': 0, 'excused': 0, 'subject': subj}
        subject_stats[subj_name]['total'] += 1
        subject_stats[subj_name][att.status.lower()] += 1
    
    for stat in subject_stats.values():
        stat['percentage'] = round((stat['present'] / stat['total'] * 100), 1) if stat['total'] > 0 else 0
    
    context = {
        'student': student,
        'attendances': attendances,
        'stats': {
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'excused': excused,
            'percentage': percentage,
        },
        'subject_stats': subject_stats.values(),
    }
    return render(request, 'Student_Portal/stds/attendance.html', context)


# ============== RESULTS ==============
@portal_login_required
def student_portal_results(request):
    student = request.portal_student
    
    results = StudentResult.objects.filter(
        student=student
    ).select_related('subject', 'exam_type').order_by('subject__subject_name', 'exam_type__order')
    
    subject_data = {}
    for r in results:
        subj_name = r.subject.subject_name
        if subj_name not in subject_data:
            subject_data[subj_name] = {
                'subject': r.subject,
                'exams': [],
                'total_weighted': 0,
                'total_max': 0,
            }
        subject_data[subj_name]['exams'].append(r)
        subject_data[subj_name]['total_weighted'] += float(r.weighted_marks or 0)
        subject_data[subj_name]['total_max'] += float(r.weighted_max or 0)
    
    for data in subject_data.values():
        data['overall_percentage'] = round((data['total_weighted'] / data['total_max'] * 100), 1) if data['total_max'] > 0 else 0
    
    context = {
        'student': student,
        'subject_data': subject_data.values(),
    }
    return render(request, 'Student_Portal/stds/results.html', context)


# ============== GRADE CARD ==============
@portal_login_required
def student_portal_grade_card(request):
    student = request.portal_student
    
    semester = request.GET.get('semester', '')
    year = request.GET.get('year', '')
    
    sheets = SemesterGradeSheet.objects.filter(student=student).order_by('-year', '-semester')
    
    selected_sheet = None
    subject_totals = []
    
    if semester and year:
        selected_sheet = sheets.filter(semester=semester, year=year).first()
        if selected_sheet:
            subject_totals = SubjectTotalMarks.objects.filter(
                student=student,
                semester=semester,
                year=year
            ).select_related('subject')
    
    context = {
        'student': student,
        'sheets': sheets,
        'selected_sheet': selected_sheet,
        'selected_semester': semester,
        'selected_year': year,
        'subject_totals': subject_totals,
        'semester_choices': Subject.SEMESTER_CHOICES,
        'year_choices': Subject.YEAR_CHOICES,
    }
    return render(request, 'Student_Portal/stds/grade_card.html', context)