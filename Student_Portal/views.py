import time
from functools import wraps
import hashlib
import uuid
import hmac
from django.db import IntegrityError

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q, Avg, Sum
from django.core.cache import cache
from django.contrib.sessions.models import Session
from django.utils import timezone

from StudentManage_app.utils import compute_device_fingerprint
from StudentManage_app.models import DeviceFingerprint, SecurityEvent, Student, Attendance, AttendanceSession, Department, Subject
from Student_Results.models import StudentResult, SubjectTotalMarks, SemesterGradeSheet, ExamType

from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from StudentManage_app.views import teacher_login_required


import secrets
from django.conf import settings

DEVICE_COOKIE = 'portal_device'

def _hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()   # 64 chars, fits your field

def _bound_device(request):
    token = request.get_signed_cookie(DEVICE_COOKIE, default=None)
    if not token:
        return None, None
    return token, DeviceFingerprint.objects.filter(fingerprint=_hash_token(token)).first()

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
# def student_portal_login(request):
#     """Student portal login - separate session from teacher portal"""
#     # Check if already logged in with VALID session
#     student = get_portal_student(request)
#     if student:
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
                # fp = request.POST.get('device_fp') or compute_device_fingerprint(request)
                token, device = _bound_device(request)
                ip = request.META.get('REMOTE_ADDR', '')
                ua = request.META.get('HTTP_USER_AGENT', '')[:250]
                # device = DeviceFingerprint.objects.filter(fingerprint=fp).first()
                if (device and device.student_id != student.id) or (not device and student.devices.exists()):
                    SecurityEvent.objects.create(event_type='multi_account_device', student=student, ip=ip, user_agent=ua,detail='Login from a device not registered to this student',)
                    
                    # SecurityEvent.objects.create(event_type='multi_account_device',student=student,ip=request.META.get('REMOTE_ADDR', ''),
                    #                              user_agent=request.META.get('HTTP_USER_AGENT', '')[:250],
                    #                              detail=f"Device of {device.student.name} used to log in as {student.name}",)
                    time.sleep(1)  # slow them down
                    messages.error(request, 'Login blocked: this device is registered to a different student account.')
                    return render(request, 'Student_Portal/stds/login.html')
                if not device:
                    token = secrets.token_urlsafe(32)
                    DeviceFingerprint.objects.create(
                        fingerprint=_hash_token(token), student=student, ip=ip, user_agent=ua)
                    SecurityEvent.objects.create(
                        event_type='new_device', student=student, ip=ip, user_agent=ua)
                    

                else:
                    device.login_count += 1
                    device.save(update_fields=['login_count', 'last_seen'])
            
                # Kick out every other active session for this student
                for s in Session.objects.filter(expire_date__gte=timezone.now()):
                    if str(s.get_decoded().get('portal_student_id')) == str(student.id):
                        s.delete()
                
                # Fresh session key — also protects against session fixation
                request.session.cycle_key()
                # Create the fresh session
                request.session['portal_student_id'] = student.id
                request.session.modified = True
                request.session.set_expiry(3600)
                
                student.last_login = timezone.now()
                student.save(update_fields=['last_login'])
                
                messages.success(request, f'Welcome, {student.name}!')
                response = redirect('student_portal_dashboard')
                response.set_signed_cookie(
                    DEVICE_COOKIE, token, max_age=60*60*24*365,
                    httponly=True, samesite='Lax', secure=not settings.DEBUG)
                return response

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
    
    # NEW: check if a check-in window is open for this student right now
    live_session = AttendanceSession.objects.filter(
        subject__department=student.department,
        subject__year=student.year,
        qr_enabled=True,
        qr_expires_at__gt=timezone.now(),
        is_completed=False,
    ).select_related('subject').first()

    already_marked_live = False
    if live_session:
        already_marked_live = Attendance.objects.filter(
            session=live_session, student=student
        ).exists()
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
        'live_session': live_session,
        'already_marked_live': already_marked_live,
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
    
    # Get selected semester from URL: ?semester=1st+Semester
    selected_semester = request.GET.get('semester', '')
    
    # Base attendance queryset
    attendances_qs = Attendance.objects.filter(
        student=student
    ).select_related('session', 'session__subject', 'marked_by')
    
    # Get all semesters this student has attendance for (for filter tabs)
    available_semesters = attendances_qs.exclude(
        session__subject__semester__isnull=True
    ).values_list(
        'session__subject__semester', flat=True
    ).distinct().order_by('session__subject__semester')
    
    # Apply semester filter if selected
    if selected_semester:
        attendances_qs = attendances_qs.filter(
            session__subject__semester=selected_semester
        )
    
    attendances = attendances_qs.order_by('-session__date', '-session__start_time')
    
    # Stats — calculated ONLY for selected semester (or all if none selected)
    total = attendances.count()
    present = attendances.filter(status='Present').count()
    absent = attendances.filter(status='Absent').count()
    late = attendances.filter(status='Late').count()
    excused = attendances.filter(status='Excused').count()
    percentage = round((present / total * 100), 1) if total > 0 else 0
    
    # Subject-wise stats — ONLY for selected semester
    # FIX: Build from the ALREADY-FILTERED attendances queryset
    subject_stats = {}
    for att in attendances:
        subj = att.session.subject if att.session else None
        subj_name = subj.subject_name if subj else 'Unknown'
        if subj_name not in subject_stats:
            subject_stats[subj_name] = {
                'total': 0, 'present': 0, 'absent': 0, 
                'late': 0, 'excused': 0, 'subject': subj
            }
        subject_stats[subj_name]['total'] += 1
        subject_stats[subj_name][att.status.lower()] += 1
    
    for stat in subject_stats.values():
        stat['percentage'] = round(
            (stat['present'] / stat['total'] * 100), 1
        ) if stat['total'] > 0 else 0
    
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
        'available_semesters': available_semesters,
        'selected_semester': selected_semester,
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
    
    # ✅ FIX: Define sheets OUTSIDE the if block so it's always available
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
        'sheets': sheets,  # ✅ Now always defined
        'selected_sheet': selected_sheet,
        'selected_semester': semester,
        'selected_year': year,
        'subject_totals': subject_totals,
        'semester_choices': Subject.SEMESTER_CHOICES,
        'year_choices': Subject.YEAR_CHOICES,
        'grade_legend': [
            ('O',  '90-100', '10'),
            ('A+', '80-89',  '9'),
            ('A',  '70-79',  '8'),
            ('B+', '60-69',  '7'),
            ('B',  '55-59',  '6'),
            ('C',  '50-54',  '5'),
            ('P',  '40-49',  '4'),
            ('F',  '<40',    '0'),
        ],
    }
    return render(request, 'Student_Portal/stds/grade_card.html', context)

#===============new:session checkin================
def get_live_session_for(student):
    """Find the currently-open check-in window for this student"""
    return AttendanceSession.objects.filter(
        subject__department=student.department,
        subject__year=student.year,
        qr_enabled=True,
        qr_expires_at__gt=timezone.now(),
        is_completed=False,
    ).select_related('subject', 'teacher').first()

def personal_code(session, student):
    """
    Unique code for THIS student in THIS session window.
    Changes every time teacher regenerates the window.
    Useless to anyone else — cannot be forwarded to proxy.
    """
    raw = f"{session.qr_uuid}:{student.checkin_token}:{session.date}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]

def _attach_device_cookie(response, device_id, is_new_device):
    """Helper: stamp the signed device cookie on whatever response we return."""
    if is_new_device:
        response.set_signed_cookie(
            'device_fingerprint', device_id, max_age=60*60*24*365, httponly=True, samesite='Lax',
        )
    return response

def _hit_limit(key, limit, period):
    try:
        n = cache.incr(key)
    except ValueError:  # key doesn't exist yet
        cache.set(key, 1, period)
        n = 1
    return n > limit

@portal_login_required
def student_portal_checkin(request):
    student = request.portal_student
    session = get_live_session_for(student)
    
    if not session:
        messages.info(request, "No active check-in window right now.")
        return redirect('student_portal_dashboard')
    
    # ---------- DEVICE FINGERPRINT ----------
    # Read the signed cookie; issue a fresh one if this device has none.
    # in student_portal_checkin, after successful Attendance.objects.create:
   
        
    _, device = _bound_device(request)
    if not device or device.student_id != student.id:
        messages.error(request, "Check-in only works from your registered device.")
        return redirect('student_portal_dashboard')
    device_id = str(device.pk)
    new_device = False
        
    # ---------- RATE LIMITING (atomic, 3 axes) ----------
    ip = request.META.get('HTTP_X_FORWARDED_FOR',
         request.META.get('REMOTE_ADDR', '')).split(',')[0].strip()

    axes = [
        (f"ck:stu:{student.id}:{session.id}", 5, 60),   # per student+session
        (f"ck:sess:{session.id}", 200, 60),             # per session (flood guard)
        (f"ck:ip:{ip}", 20, 60),                        # per IP
    ]
    for key, limit, period in axes:
        if _hit_limit(key, limit, period):
            SecurityEvent.objects.create(
                event_type='rate_limit',
                student=student,
                session=session,
                ip=ip,
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:250],
            )
            messages.error(request, "Too many attempts. Wait a minute.")
            response = redirect('student_portal_dashboard')
            return _attach_device_cookie(response, device_id, new_device)
    
    
    # Already marked? Show status, block re-checkin (anti double-mark)
    existing = Attendance.objects.filter(session=session, student=student).first()
    if existing:
        messages.info(request, f"Already marked: {existing.status}")
        response = redirect('student_portal_dashboard')
        return _attach_device_cookie(response, device_id, new_device)
    
    # ---------- ANTI-PROXY: this device already checked in SOMEONE ELSE? ----------
    if device_id:
        proxy_hit = Attendance.objects.filter(
            session=session, device_id=device_id
        ).exclude(student=student).exists()

        if proxy_hit:
            messages.error(
                request,
                "Check-in blocked: this device has already recorded "
                "attendance for another student in this session."
            )
            response = redirect('student_portal_dashboard')
            return _attach_device_cookie(response, device_id, new_device)
    
    
    if request.method == 'POST':
        submitted = request.POST.get('code', '')
        
        # Verify the personal code belongs to THIS logged-in student
        if submitted != personal_code(session, student):
            # cache.set(rl_key, attempts + 1, 60)
            messages.error(request, "Invalid check-in code.")
        else:
            # Final eligibility check (defense in depth)
            if student.department != session.subject.department:
                messages.error(request, "Not eligible for this session.")
            elif student.year != session.subject.year:
                messages.error(request, "Not eligible for this session.")
            else:
                 # Audit info (Layer 3 — free, just store it)
                ip_address = ip
                user_agent = request.META.get('HTTP_USER_AGENT', '')[:250]
                # Create attendance atomically — DB unique_together blocks races
                try:
                    att = Attendance.objects.create(
                        session=session,
                        student=student,
                        status='Present',
                        checkin_method='qr_scan',
                        checked_in_at=timezone.now(),
                        device_id=device_id,
                        ip_address=ip_address,
                        user_agent=user_agent
                    )
                    
                    device.trusted = True
                    device.save(update_fields=['trusted'])
                    messages.success(
                        request,
                        f"✅ Checked in: {session.subject.subject_name} "
                        f"({session.period})"
                    )
                except IntegrityError:
                    # Another request beat us — race condition handled
                    messages.info(request, "Already marked.")
                response = redirect('student_portal_dashboard')
                return _attach_device_cookie(response, device_id, new_device)
            

    context = {
        'session': session,
        'code': personal_code(session, student),
        'expires_in': max(0, int(
            (session.qr_expires_at - timezone.now()).total_seconds() / 60
        )),
        'already_marked': bool(existing),
    }
    response = render(request, 'Student_Portal/stds/checkin.html', context)
    return _attach_device_cookie(response, device_id, new_device)


from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from Student_Results.views import teacher_login_required


@require_POST
@teacher_login_required
def reset_student_device(request, student_id):
    teacher = request.teacher
    student = get_object_or_404(Student, id=student_id)

    if not teacher.is_teacher_admin and student.department != teacher.department:
        messages.error(request, "You can only reset students in your department.")
    else:
        deleted, _ = DeviceFingerprint.objects.filter(student=student).delete()
        if deleted:
            SecurityEvent.objects.create(
                event_type='device_reset', student=student,
                ip=request.META.get('REMOTE_ADDR', ''),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:250],
                detail=f"Reset by {teacher.name} (teacher id {teacher.id})",
            )
            messages.success(request, f"Device reset for {student.name}.")
        else:
            messages.info(request, f"{student.name} has no registered device.")

    back = request.META.get('HTTP_REFERER', '')
    if url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        return redirect(back)
    return redirect('attendance_dashboard')