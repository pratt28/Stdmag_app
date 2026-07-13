# from django.shortcuts import render
# import csv
# import io
# from django.contrib import messages
# from django.http import HttpResponse, JsonResponse
# from django.urls import reverse
# from django.shortcuts import render, redirect, get_object_or_404
# from django.core.paginator import Paginator
# from django.utils import timezone
# from django.db import transaction
# from django.db.models import Count, Q, Avg, Max, Min
# from decimal import Decimal
# from functools import wraps

# from StudentManage_app.models import Student, Subject, Teacher, Department
# from .models import ExamType, StudentResult, SemesterGradeSheet
# from .forms import (
#     ExamTypeForm, UploadMarksForm, MarkEntryFormSet, ResultFilterForm,
#     CalculateGradesForm, PublishGradesForm
# )
# from .grading_utils import (
#     assign_grades_for_exam, calculate_sgpa, calculate_cgpa,
#     update_semester_grade_sheet, get_grade_distribution,
#     get_subject_statistics
# )


# # Helper to get current teacher from session
# def get_teacher(request):
#     teacher_id = request.session.get('teacher_id')
#     if teacher_id:
#         try:
#             return Teacher.objects.get(id=teacher_id, status=True)
#         except Teacher.DoesNotExist:
#             if 'teacher_id' in request.session:
#                 del request.session['teacher_id']
#     return None


# def teacher_login_required(view_func):
#     @wraps(view_func)
#     def wrapper(request, *args, **kwargs):
#         teacher_id = request.session.get('teacher_id')
#         if not teacher_id:
#             messages.error(request, "Please login as teacher to access this page.")
#             return redirect('teacher_login')
#         try:
#             teacher = Teacher.objects.get(id=teacher_id, status=True)
#             request.teacher = teacher
#         except Teacher.DoesNotExist:
#             if 'teacher_id' in request.session:
#                 del request.session['teacher_id']
#             messages.error(request, "Session expired. Please login again.")
#             return redirect('teacher_login')
#         return view_func(request, *args, **kwargs)
#     return wrapper


# @teacher_login_required
# def result_dashboard(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')

#     total_subjects = Subject.objects.count()
#     total_exams = ExamType.objects.count()
#     total_results = StudentResult.objects.count()
#     published_sheets = SemesterGradeSheet.objects.filter(is_published=True).count()

#     recent_results = StudentResult.objects.all().select_related(
#         'student', 'subject', 'exam_type'
#     ).order_by('-created_at')[:10]

#     subjects = Subject.objects.all()
#     pending_subjects = []
#     for subject in subjects:
#         exam_types = ExamType.objects.all()
#         for exam in exam_types:
#             entered_count = StudentResult.objects.filter(
#                 subject=subject, exam_type=exam
#             ).count()
#             total_students = Student.objects.filter(year=subject.year).count()
#             if entered_count < total_students:
#                 pending_subjects.append({
#                     'subject': subject,
#                     'exam': exam,
#                     'entered': entered_count,
#                     'total': total_students
#                 })

#     grade_dist = StudentResult.objects.all().values('grade').annotate(
#         count=Count('id')
#     ).order_by('grade')

#     context = {
#         'teacher': teacher,
#         'total_subjects': total_subjects,
#         'total_exams': total_exams,
#         'total_results': total_results,
#         'published_sheets': published_sheets,
#         'recent_results': recent_results,
#         'pending_subjects': pending_subjects[:5],
#         'grade_distribution': list(grade_dist),
#     }
#     return render(request, 'Student_Results/results/result_dashboard.html', context)


# @teacher_login_required
# def upload_marks(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     if request.method == 'POST':
#         form = UploadMarksForm(request.POST, teacher=teacher)
#         if form.is_valid():
#             request.session['upload_subject_id'] = int(form.cleaned_data['subject'])
#             request.session['upload_exam_type_id'] = form.cleaned_data['exam_type'].id
#             request.session['upload_semester'] = form.cleaned_data['semester']
#             request.session['upload_year'] = form.cleaned_data['year']
#             request.session['upload_max_marks'] = str(form.cleaned_data['max_marks'])
#             request.session['upload_exam_date'] = str(form.cleaned_data['exam_date'])
#             return redirect('enter_marks')
#     else:
#         form = UploadMarksForm(teacher=teacher)
    
#     context = {
#         'teacher': teacher,
#         'form': form,
#         'title': 'Upload Marks'
#     }
#     return render(request, 'Student_Results/results/upload_marks.html', context)


# @teacher_login_required
# def enter_marks(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')

#     subject_id = request.session.get('upload_subject_id')
#     exam_type_id = request.session.get('upload_exam_type_id')
#     semester = request.session.get('upload_semester')
#     year = request.session.get('upload_year')
#     max_marks = Decimal(request.session.get('upload_max_marks', '100'))
#     exam_date = request.session.get('upload_exam_date')

#     if not all([subject_id, exam_type_id, semester, year]):
#         messages.error(request, "Please select subject and exam details first.")
#         return redirect('upload_marks')

#     subject = get_object_or_404(Subject, id=subject_id)
#     exam_type = get_object_or_404(ExamType, id=exam_type_id)

#     students = Student.objects.filter(
#         department=subject.department,
#         year=year
#     ).order_by('roll_no')

#     existing_results = {}
#     try:
#         for r in StudentResult.objects.filter(
#             subject=subject, exam_type=exam_type, semester=semester, year=year
#         ):
#             existing_results[r.student_id] = r
#     except Exception:
#         pass

#     if request.method == 'POST':
#         formset = MarkEntryFormSet(request.POST)
#         if formset.is_valid():
#             saved_count = 0
#             for form in formset:
#                 student_id = form.cleaned_data.get('student_id')
#                 marks = form.cleaned_data.get('marks_obtained')
#                 is_absent = form.cleaned_data.get('is_absent', False)
                
#                 if is_absent:
#                     marks = Decimal('0.00')
                
#                 if marks is not None:
#                     StudentResult.objects.filter(
#                         student_id=student_id,
#                         subject=subject,
#                         exam_type=exam_type
#                     ).delete()
                    
#                     StudentResult.objects.create(
#                         student_id=student_id,
#                         subject=subject,
#                         exam_type=exam_type,
#                         marks_obtained=marks,
#                         max_marks=max_marks,
#                         semester=semester,
#                         year=year,
#                         exam_date=exam_date,
#                         created_by=teacher,
#                     )
#                     saved_count += 1
            
#             assign_grades_for_exam(subject.id, exam_type.id, semester, year)
#             messages.success(request, f"Marks saved for {saved_count} students. Grades auto-calculated!")
#             return redirect('result_list')
#     else:
#         initial_data = []
#         for student in students:
#             existing = existing_results.get(student.id)
#             initial_data.append({
#                 'student_id': student.id,
#                 'marks_obtained': existing.marks_obtained if existing else None,
#                 'is_absent': False,
#             })
#         formset = MarkEntryFormSet(initial=initial_data)

#     student_forms = list(zip(students, formset))

#     try:
#         avg_marks = StudentResult.objects.filter(
#             subject=subject, exam_type=exam_type
#         ).aggregate(avg=Avg('marks_obtained'))['avg'] or 0
#     except Exception:
#         avg_marks = 0

#     stats = {
#         'total_students': students.count(),
#         'filled_count': len(existing_results),
#         'avg_marks': avg_marks,
#     }

#     context = {
#         'teacher': teacher,
#         'subject': subject,
#         'exam_type': exam_type,
#         'semester': semester,
#         'year': year,
#         'max_marks': max_marks,
#         'formset': formset,
#         'student_forms': student_forms,
#         'stats': stats,
#         'title': f'Enter Marks - {subject.subject_name}'
#     }
#     return render(request, 'Student_Results/results/enter_marks.html', context)


# @teacher_login_required
# def result_list_view(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')

#     results = StudentResult.objects.all().select_related(
#         'student', 'subject', 'exam_type'
#     ).order_by('-created_at')

#     form = ResultFilterForm(request.GET or None)

#     if form.is_valid():
#         if form.cleaned_data.get('department'):
#             results = results.filter(student__department_id=form.cleaned_data['department'])
#         if form.cleaned_data.get('year'):
#             results = results.filter(year=form.cleaned_data['year'])
#         if form.cleaned_data.get('semester'):
#             results = results.filter(semester=form.cleaned_data['semester'])
#         if form.cleaned_data.get('subject'):
#             results = results.filter(subject=form.cleaned_data['subject'])
#         if form.cleaned_data.get('exam_type'):
#             results = results.filter(exam_type=form.cleaned_data['exam_type'])
#         if form.cleaned_data.get('grade'):
#             results = results.filter(grade=form.cleaned_data['grade'])
#         if form.cleaned_data.get('roll_number'):
#             results = results.filter(student__roll_no__icontains=form.cleaned_data['roll_number'])

#     paginator = Paginator(results, 25)
#     page = request.GET.get('page')
#     results_page = paginator.get_page(page)

#     context = {
#         'teacher': teacher,
#         'results': results_page,
#         'form': form,
#         'total_count': results.count(),
#         'title': 'Results List'
#     }
#     return render(request, 'Student_Results/results/result_list.html', context)


# @teacher_login_required
# def subject_result_detail(request, subject_id):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     subject = get_object_or_404(Subject, id=subject_id, department=teacher.department)
#     exam_type_id = request.GET.get('exam_type')
#     semester = request.GET.get('semester', '')
#     year = request.GET.get('year', '')
    
#     results = StudentResult.objects.filter(subject=subject)
#     if exam_type_id:
#         results = results.filter(exam_type_id=exam_type_id)
#     if semester:
#         results = results.filter(semester=semester)
#     if year:
#         results = results.filter(year=year)
    
#     results = results.select_related('student', 'exam_type').order_by('-percentage')
    
#     stats = get_subject_statistics(
#         subject.id, 
#         exam_type_id=int(exam_type_id) if exam_type_id else None,
#         semester=semester or None,
#         year=year or None
#     )
    
#     grade_dist = get_grade_distribution(
#         subject.id,
#         int(exam_type_id) if exam_type_id else None,
#         semester=semester or None,
#         year=year or None
#     )
    
#     exam_types = ExamType.objects.all()
    
#     context = {
#         'teacher': teacher,
#         'subject': subject,
#         'results': results,
#         'stats': stats,
#         'grade_distribution': grade_dist,
#         'exam_types': exam_types,
#         'selected_exam': int(exam_type_id) if exam_type_id else None,
#         'selected_semester': semester,
#         'selected_year': year,
#         'title': f'{subject.subject_name} - Results'
#     }
#     return render(request, 'Student_Results/results/subject_result_detail.html', context)


# @teacher_login_required
# def calculate_semester_grades(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     if request.method == 'POST':
#         form = CalculateGradesForm(request.POST)
#         if form.is_valid():
#             semester = form.cleaned_data['semester']
#             year = form.cleaned_data['year']
            
#             teacher = get_teacher(request)
#             students = Student.objects.filter(year=year)
            
#             updated_count = 0
#             for student in students:
#                 update_semester_grade_sheet(student.id, semester, year, published_by=teacher)
#                 updated_count += 1
            
#             messages.success(
#                 request, 
#                 f"Grades calculated for {updated_count} students in {semester} {year}."
#             )
#             return redirect('semester_grade_list')
#     else:
#         form = CalculateGradesForm()
    
#     context = {
#         'teacher': teacher,
#         'form': form,
#         'title': 'Calculate Semester Grades'
#     }
#     return render(request, 'Student_Results/results/calculate_grades.html', context)


# @teacher_login_required
# def semester_grade_list(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     semester = request.GET.get('semester', '')
#     year = request.GET.get('year', '')
    
#     sheets = SemesterGradeSheet.objects.filter(
#         student__department=teacher.department
#     ).select_related('student').order_by('-year', '-semester')
    
#     if semester:
#         sheets = sheets.filter(semester=semester)
#     if year:
#         sheets = sheets.filter(year=year)
    
#     avg_sgpa = sheets.aggregate(avg=Avg('sgpa'))['avg'] or 0
#     total_students = sheets.count()
#     published_count = sheets.filter(is_published=True).count()
    
#     context = {
#         'teacher': teacher,
#         'sheets': sheets,
#         'avg_sgpa': avg_sgpa,
#         'total_students': total_students,
#         'published_count': published_count,
#         'selected_semester': semester,
#         'selected_year': year,
#         'semester_choices': Subject.SEMESTER_CHOICES,
#         'year_choices': Subject.YEAR_CHOICES,
#         'title': 'Semester Grade Sheets'
#     }
#     return render(request, 'Student_Results/results/semester_grade_list.html', context)


# @teacher_login_required
# def student_grade_card(request, student_id):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     student = get_object_or_404(Student, id=student_id, department=teacher.department)
#     semester = request.GET.get('semester')
#     year = request.GET.get('year')
    
#     results = StudentResult.objects.filter(
#         student=student,
#         grade__isnull=False
#     ).select_related('subject', 'exam_type').order_by('subject__subject_name')
    
#     if semester:
#         results = results.filter(semester=semester)
#     if year:
#         results = results.filter(year=year)
    
#     sgpa_data = calculate_sgpa(student.id, semester or '', year or '')
#     cgpa_data = calculate_cgpa(student.id)
    
#     all_sheets = SemesterGradeSheet.objects.filter(
#         student=student
#     ).order_by('-year', '-semester')
    
#     context = {
#         'teacher': teacher,
#         'student': student,
#         'results': results,
#         'sgpa': sgpa_data['sgpa'],
#         'cgpa': cgpa_data['cgpa'],
#         'total_credits': sgpa_data['total_credits'],
#         'all_sheets': all_sheets,
#         'title': f'Grade Card - {student.name}'
#     }
#     return render(request, 'Student_Results/results/student_grade_card.html', context)


# @teacher_login_required
# def exam_type_list(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     exam_types = ExamType.objects.all().order_by('name')
    
#     if request.method == 'POST':
#         form = ExamTypeForm(request.POST)
#         if form.is_valid():
#             form.save()
#             messages.success(request, "Exam type created successfully.")
#             return redirect('exam_type_list')
#     else:
#         form = ExamTypeForm()
    
#     context = {
#         'teacher': teacher,
#         'exam_types': exam_types,
#         'form': form,
#         'title': 'Exam Types'
#     }
#     return render(request, 'Student_Results/results/exam_type_list.html', context)


# @teacher_login_required
# def publish_grades(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         messages.error(request, "Teacher profile not found.")
#         return redirect('attendance_dashboard')
    
#     if request.method == 'POST':
#         form = PublishGradesForm(request.POST)
#         if form.is_valid():
#             semester = form.cleaned_data['semester']
#             year = form.cleaned_data['year']
            
#             sheets = SemesterGradeSheet.objects.filter(
#                 student__department=teacher.department,
#                 semester=semester,
#                 year=year
#             )
            
#             published_count = sheets.update(
#                 is_published=True,
#                 published_at=timezone.now(),
#                 published_by=teacher
#             )
            
#             messages.success(
#                 request,
#                 f"Grades published for {published_count} students in {semester} {year}."
#             )
#             return redirect('semester_grade_list')
#     else:
#         form = PublishGradesForm()
    
#     context = {
#         'teacher': teacher,
#         'form': form,
#         'title': 'Publish Grades'
#     }
#     return render(request, 'Student_Results/results/publish_grades.html', context)


# @teacher_login_required
# def export_results_csv(request):
#     teacher = get_teacher(request)
#     if not teacher:
#         return HttpResponse("Unauthorized", status=403)
    
#     results = StudentResult.objects.filter(
#         subject__department=teacher.department
#     ).select_related('student', 'subject', 'exam_type')
    
#     response = HttpResponse(content_type='text/csv')
#     response['Content-Disposition'] = 'attachment; filename="results.csv"'
    
#     writer = csv.writer(response)
#     writer.writerow([
#         'Roll Number', 'Student Name', 'Subject', 'Exam Type',
#         'Marks Obtained', 'Max Marks', 'Percentage', 'Grade',
#         'Grade Points', 'Semester', 'Year', 'Exam Date'
#     ])
    
#     for r in results:
#         writer.writerow([
#             r.student.roll_no,
#             r.student.name,
#             r.subject.subject_name,
#             r.exam_type.name,
#             r.marks_obtained,
#             r.max_marks,
#             r.percentage,
#             r.grade,
#             r.grade_points,
#             r.semester,
#             r.year,
#             r.exam_date
#         ])
    
#     return response


# def get_students_ajax(request):
#     department_id = request.GET.get('department')
#     year = request.GET.get('year')
    
#     students = Student.objects.filter(
#         department_id=department_id,
#         year=year
#     ).values('id', 'name', 'roll_no').order_by('roll_no')
    
#     return JsonResponse({'students': list(students)})
# # Create your views here.





from django.shortcuts import render
import csv
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.utils import timezone
from django.db import transaction
from django.db.models import Count, Q, Avg, Max, Min
from decimal import Decimal
from functools import wraps

from StudentManage_app.models import Student, Subject, Teacher, Department, TeacherSubject
from .models import ExamType, StudentResult, SemesterGradeSheet, SubjectTotalMarks
from .forms import (
    ExamTypeForm, UploadMarksForm, MarkEntryFormSet, ResultFilterForm,
    CalculateGradesForm, PublishGradesForm
)
from .grading_utils import (
    assign_grades_for_exam, calculate_sgpa, calculate_cgpa,
    update_semester_grade_sheet, get_grade_distribution,
    get_subject_statistics, get_subject_total_statistics,
    update_subject_total_marks, get_grade_from_percentage
)


def get_teacher(request):
    teacher_id = request.session.get('teacher_id')
    if teacher_id:
        try:
            return Teacher.objects.get(id=teacher_id, status=True)
        except Teacher.DoesNotExist:
            if 'teacher_id' in request.session:
                del request.session['teacher_id']
    return None


def teacher_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        teacher_id = request.session.get('teacher_id')
        if not teacher_id:
            messages.error(request, "Please login as teacher to access this page.")
            return redirect('teacher_login')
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


def can_teacher_access_subject(teacher, subject):
    if teacher.is_teacher_admin:
        return True
    return TeacherSubject.objects.filter(teacher=teacher, subject=subject, is_active=True).exists()


def get_teacher_subjects(teacher):
    if teacher.is_teacher_admin:
        return Subject.objects.all().order_by('department__name', 'year', 'semester', 'subject_name')
    assigned_ids = TeacherSubject.objects.filter(teacher=teacher, is_active=True).values_list('subject_id', flat=True)
    return Subject.objects.filter(id__in=assigned_ids).order_by('department__name', 'year', 'semester', 'subject_name')


# ==================== DASHBOARD ====================

@teacher_login_required
def result_dashboard(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')

    teacher_subjects = get_teacher_subjects(teacher)
    total_subjects = teacher_subjects.count()
    total_exams = ExamType.objects.count()
    my_results = StudentResult.objects.filter(created_by=teacher)
    total_results = my_results.count()
    
    published_sheets = SemesterGradeSheet.objects.filter(
        is_published=True, student__department=teacher.department
    ).count()

    recent_results = StudentResult.objects.filter(
        subject__in=teacher_subjects
    ).select_related('student', 'subject', 'exam_type').order_by('-created_at')[:10]

    pending_subjects = []
    exam_types = ExamType.objects.all()
    for subject in teacher_subjects:
        for exam in exam_types:
            entered_count = StudentResult.objects.filter(subject=subject, exam_type=exam).count()
            total_students = Student.objects.filter(department=subject.department, year=subject.year).count()
            if entered_count < total_students:
                pending_subjects.append({
                    'subject': subject, 'exam': exam,
                    'entered': entered_count, 'total': total_students
                })

    grade_dist = StudentResult.objects.filter(
        subject__in=teacher_subjects
    ).values('grade').annotate(count=Count('id')).order_by('grade')

    context = {
        'teacher': teacher, 'total_subjects': total_subjects,
        'total_exams': total_exams, 'total_results': total_results,
        'published_sheets': published_sheets, 'recent_results': recent_results,
        'pending_subjects': pending_subjects[:5],
        'grade_distribution': list(grade_dist),
    }
    return render(request, 'Student_Results/results/result_dashboard.html', context)


# ==================== UPLOAD & ENTER MARKS ====================

@teacher_login_required
def upload_marks(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    if request.method == 'POST':
        form = UploadMarksForm(request.POST, teacher=teacher)
        if form.is_valid():
            subject = form.cleaned_data['subject']
            if not can_teacher_access_subject(teacher, subject):
                messages.error(request, "You are not assigned to this subject.")
                return redirect('upload_marks')
            
            request.session['upload_subject_id'] = subject.id
            request.session['upload_exam_type_id'] = form.cleaned_data['exam_type'].id
            request.session['upload_semester'] = form.cleaned_data['semester']
            request.session['upload_year'] = form.cleaned_data['year']
            request.session['upload_exam_date'] = str(form.cleaned_data['exam_date']) if form.cleaned_data['exam_date'] else None
            return redirect('enter_marks')
    else:
        form = UploadMarksForm(teacher=teacher)
    
    context = {'teacher': teacher, 'form': form, 'title': 'Upload Marks'}
    return render(request, 'Student_Results/results/upload_marks.html', context)


@teacher_login_required
def enter_marks(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')

    subject_id = request.session.get('upload_subject_id')
    exam_type_id = request.session.get('upload_exam_type_id')
    semester = request.session.get('upload_semester')
    year = request.session.get('upload_year')
    exam_date = request.session.get('upload_exam_date')

    if not all([subject_id, exam_type_id, semester, year]):
        messages.error(request, "Please select subject and exam details first.")
        return redirect('upload_marks')

    subject = get_object_or_404(Subject, id=subject_id)
    exam_type = get_object_or_404(ExamType, id=exam_type_id)
    
    if not can_teacher_access_subject(teacher, subject):
        messages.error(request, "You are not assigned to this subject.")
        return redirect('upload_marks')

    students = Student.objects.filter(
        department=subject.department, year=subject.year
    ).order_by('roll_no')

    existing_results = {}
    for r in StudentResult.objects.filter(
        subject=subject, exam_type=exam_type, semester=semester, year=year
    ):
        existing_results[r.student_id] = r

    if request.method == 'POST':
        formset = MarkEntryFormSet(request.POST)
        if formset.is_valid():
            saved_count = 0
            with transaction.atomic():
                for form in formset:
                    student_id = form.cleaned_data.get('student_id')
                    marks = form.cleaned_data.get('marks_obtained')
                    is_absent = form.cleaned_data.get('is_absent', False)
                    
                    if is_absent:
                        marks = Decimal('0.00')
                    
                    if marks is not None or is_absent:
                        StudentResult.objects.filter(
                            student_id=student_id, subject=subject, exam_type=exam_type
                        ).delete()
                        
                        StudentResult.objects.create(
                            student_id=student_id, subject=subject, exam_type=exam_type,
                            marks_obtained=marks or Decimal('0.00'),
                            raw_max_marks=exam_type.raw_max_marks,
                            semester=semester, year=year, exam_date=exam_date,
                            is_absent=is_absent, created_by=teacher,
                        )
                        saved_count += 1
            
            assign_grades_for_exam(subject.id, exam_type.id, semester, year)
            
            for student in students:
                update_subject_total_marks(student.id, subject.id, semester, year)
            
            messages.success(request, f"Marks saved for {saved_count} students in {subject.subject_name} - {exam_type.name}. Grades auto-calculated!")
            return redirect('result_list')
    else:
        initial_data = []
        for student in students:
            existing = existing_results.get(student.id)
            initial_data.append({
                'student_id': student.id,
                'marks_obtained': existing.marks_obtained if existing else None,
                'is_absent': existing.is_absent if existing else False,
            })
        formset = MarkEntryFormSet(initial=initial_data)

    student_forms = list(zip(students, formset))

    try:
        avg_marks = StudentResult.objects.filter(
            subject=subject, exam_type=exam_type, semester=semester, year=year
        ).aggregate(avg=Avg('marks_obtained'))['avg'] or 0
    except Exception:
        avg_marks = 0

    stats = {
        'total_students': students.count(),
        'filled_count': len(existing_results),
        'avg_marks': round(avg_marks, 2),
    }

    context = {
        'teacher': teacher, 'subject': subject, 'exam_type': exam_type,
        'semester': semester, 'year': year,
        'max_marks': exam_type.raw_max_marks,
        'formset': formset, 'student_forms': student_forms,
        'stats': stats,
        'title': f'Enter Marks - {subject.subject_name} ({exam_type.name})'
    }
    return render(request, 'Student_Results/results/enter_marks.html', context)


# ==================== RESULT LIST & SUBJECT DETAIL ====================

@teacher_login_required
def result_list_view(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')

    teacher_subjects = get_teacher_subjects(teacher)
    results = StudentResult.objects.filter(
        subject__in=teacher_subjects
    ).select_related('student', 'subject', 'exam_type').order_by('-created_at')

    form = ResultFilterForm(request.GET or None)
    if form.is_valid():
        if form.cleaned_data.get('department'):
            results = results.filter(student__department_id=form.cleaned_data['department'])
        if form.cleaned_data.get('year'):
            results = results.filter(year=form.cleaned_data['year'])
        if form.cleaned_data.get('semester'):
            results = results.filter(semester=form.cleaned_data['semester'])
        if form.cleaned_data.get('subject'):
            results = results.filter(subject=form.cleaned_data['subject'])
        if form.cleaned_data.get('exam_type'):
            results = results.filter(exam_type=form.cleaned_data['exam_type'])
        if form.cleaned_data.get('grade'):
            results = results.filter(grade=form.cleaned_data['grade'])
        if form.cleaned_data.get('roll_number'):
            results = results.filter(student__roll_no__icontains=form.cleaned_data['roll_number'])

    paginator = Paginator(results, 25)
    page = request.GET.get('page')
    results_page = paginator.get_page(page)

    context = {
        'teacher': teacher, 'results': results_page,
        'form': form, 'total_count': results.count(), 'title': 'Results List'
    }
    return render(request, 'Student_Results/results/result_list.html', context)


@teacher_login_required
def subject_result_detail(request, subject_id):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    subject = get_object_or_404(Subject, id=subject_id)
    if not can_teacher_access_subject(teacher, subject):
        messages.error(request, "You are not assigned to this subject.")
        return redirect('result_dashboard')
    
    exam_type_id = request.GET.get('exam_type')
    semester = request.GET.get('semester', '')
    year = request.GET.get('year', '')
    
    results = StudentResult.objects.filter(subject=subject)
    if exam_type_id:
        results = results.filter(exam_type_id=exam_type_id)
    if semester:
        results = results.filter(semester=semester)
    if year:
        results = results.filter(year=year)
    results = results.select_related('student', 'exam_type').order_by('-percentage')
    
    subject_totals = SubjectTotalMarks.objects.filter(subject=subject).select_related('student').order_by('-overall_percentage')
    if semester:
        subject_totals = subject_totals.filter(semester=semester)
    if year:
        subject_totals = subject_totals.filter(year=year)
    
    stats = get_subject_statistics(subject.id, int(exam_type_id) if exam_type_id else None, semester or None, year or None)
    total_stats = get_subject_total_statistics(subject.id, semester or None, year or None)
    grade_dist = get_grade_distribution(subject.id, int(exam_type_id) if exam_type_id else None, semester or None, year or None)
    exam_types = ExamType.objects.all()
    
    context = {
        'teacher': teacher, 'subject': subject, 'results': results,
        'subject_totals': subject_totals, 'stats': stats,
        'total_stats': total_stats, 'grade_distribution': grade_dist,
        'exam_types': exam_types, 'selected_exam': int(exam_type_id) if exam_type_id else None,
        'selected_semester': semester, 'selected_year': year,
        'title': f'{subject.subject_name} - Results'
    }
    return render(request, 'Student_Results/results/subject_result_detail.html', context)


# ==================== CALCULATE & PUBLISH ====================

@teacher_login_required
def calculate_semester_grades(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    if request.method == 'POST':
        form = CalculateGradesForm(request.POST)
        if form.is_valid():
            semester = form.cleaned_data['semester']
            year = form.cleaned_data['year']
            department = form.cleaned_data.get('department')
            
            students_query = Student.objects.filter(year=year)
            if department:
                students_query = students_query.filter(department=department)
            elif not teacher.is_teacher_admin:
                students_query = students_query.filter(department=teacher.department)
            
            updated_count = 0
            for student in students_query:
                subject_totals = SubjectTotalMarks.objects.filter(student=student, semester=semester, year=year)
                for st in subject_totals:
                    update_subject_total_marks(student.id, st.subject.id, semester, year)
                update_semester_grade_sheet(student.id, semester, year, published_by=teacher)
                updated_count += 1
            
            messages.success(request, f"Semester grades calculated for {updated_count} students in {semester} {year}.")
            return redirect('semester_grade_list')
    else:
        form = CalculateGradesForm()
    
    context = {'teacher': teacher, 'form': form, 'title': 'Calculate Semester Grades'}
    return render(request, 'Student_Results/results/calculate_grades.html', context)


@teacher_login_required
def semester_grade_list(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    semester = request.GET.get('semester', '')
    year = request.GET.get('year', '')
    
    sheets = SemesterGradeSheet.objects.all().select_related('student').order_by('-year', '-semester')
    if not teacher.is_teacher_admin:
        sheets = sheets.filter(student__department=teacher.department)
    if semester:
        sheets = sheets.filter(semester=semester)
    if year:
        sheets = sheets.filter(year=year)
    
    from django.db.models import Prefetch
    subject_totals_qs = SubjectTotalMarks.objects.all()
    if semester:
        subject_totals_qs = subject_totals_qs.filter(semester=semester)
    if year:
        subject_totals_qs = subject_totals_qs.filter(year=year)
    
    # Attach grades to each sheet
    for sheet in sheets:
        # Get the most common grade from subject totals for this student/semester/year
        st_grades = SubjectTotalMarks.objects.filter(
            student=sheet.student,
            semester=sheet.semester,
            year=sheet.year
        ).values_list('grade', flat=True)
        # Store as a list on the sheet object (dynamic attribute)
        sheet.subject_grades = list(st_grades)
        # Calculate overall semester grade from average of subject grades
        if st_grades:
            grade_points_map = {'O': 10, 'A+': 9, 'A': 8, 'B+': 7, 'B': 6, 'C': 5, 'P': 4, 'F': 0}
            total_gp = sum(grade_points_map.get(g, 0) for g in st_grades)
            avg_gp = total_gp / len(st_grades)
            # Map back to grade
            if avg_gp >= 9.5: sheet.semester_grade = 'O'
            elif avg_gp >= 8.5: sheet.semester_grade = 'A+'
            elif avg_gp >= 7.5: sheet.semester_grade = 'A'
            elif avg_gp >= 6.5: sheet.semester_grade = 'B+'
            elif avg_gp >= 5.5: sheet.semester_grade = 'B'
            elif avg_gp >= 4.5: sheet.semester_grade = 'C'
            elif avg_gp >= 4.0: sheet.semester_grade = 'P'
            else: sheet.semester_grade = 'F'
        else:
            sheet.semester_grade = None
    avg_sgpa = sheets.aggregate(avg=Avg('sgpa'))['avg'] or 0
    total_students = sheets.count()
    published_count = sheets.filter(is_published=True).count()
    
    context = {
        'teacher': teacher, 'sheets': sheets,
        'avg_sgpa': avg_sgpa, 'total_students': total_students,
        'published_count': published_count,
        'selected_semester': semester, 'selected_year': year,
        'semester_choices': Subject.SEMESTER_CHOICES,
        'year_choices': Subject.YEAR_CHOICES,
        'title': 'Semester Grade Sheets'
    }
    return render(request, 'Student_Results/results/semester_grade_list.html', context)


@teacher_login_required
def student_grade_card(request, student_id):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    student = get_object_or_404(Student, id=student_id)
    if not teacher.is_teacher_admin and student.department != teacher.department:
        messages.error(request, "You can only view grade cards for students in your department.")
        return redirect('semester_grade_list')
    
    semester = request.GET.get('semester')
    year = request.GET.get('year')
    
    results = StudentResult.objects.filter(student=student).select_related('subject', 'exam_type').order_by('subject__subject_name', 'exam_type__order')
    if semester:
        results = results.filter(semester=semester)
    if year:
        results = results.filter(year=year)
    
    subject_totals = SubjectTotalMarks.objects.filter(student=student).select_related('subject').order_by('subject__subject_name')
    if semester:
        subject_totals = subject_totals.filter(semester=semester)
    if year:
        subject_totals = subject_totals.filter(year=year)
    
    sgpa_data = calculate_sgpa(student.id, semester or '', year or '')
    cgpa_data = calculate_cgpa(student.id)
    all_sheets = SemesterGradeSheet.objects.filter(student=student).order_by('-year', '-semester')
    
    context = {
        'teacher': teacher, 'student': student, 'results': results,
        'subject_totals': subject_totals,
        'sgpa': sgpa_data['sgpa'], 'cgpa': cgpa_data['cgpa'],
        'total_credits': sgpa_data['total_credits'],
        'all_sheets': all_sheets,
        'title': f'Grade Card - {student.name}'
    }
    return render(request, 'Student_Results/results/student_grade_card.html', context)


# ==================== EXAM TYPES & PUBLISH ====================

@teacher_login_required
def exam_type_list(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    exam_types = ExamType.objects.all().order_by('order')
    total_weightage = sum(et.weightage for et in exam_types)
    if request.method == 'POST':
        form = ExamTypeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Exam type created successfully.")
            return redirect('exam_type_list')
    else:
        form = ExamTypeForm()
    
    context = {'teacher': teacher, 'exam_types': exam_types, 'form': form, 'title': 'Exam Types' ,'total_weightage': total_weightage,}
    return render(request, 'Student_Results/results/exam_type_list.html', context)


@teacher_login_required
def publish_grades(request):
    teacher = get_teacher(request)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('attendance_dashboard')
    
    if request.method == 'POST':
        form = PublishGradesForm(request.POST)
        if form.is_valid():
            semester = form.cleaned_data['semester']
            year = form.cleaned_data['year']
            department = form.cleaned_data.get('department')
            
            sheets = SemesterGradeSheet.objects.filter(semester=semester, year=year)
            if department:
                sheets = sheets.filter(student__department=department)
            elif not teacher.is_teacher_admin:
                sheets = sheets.filter(student__department=teacher.department)
            
            published_count = sheets.update(
                is_published=True, published_at=timezone.now(), published_by=teacher
            )
            
            messages.success(request, f"Grades published for {published_count} students in {semester} {year}.")
            return redirect('semester_grade_list')
    else:
        form = PublishGradesForm()
    
    context = {'teacher': teacher, 'form': form, 'title': 'Publish Grades'}
    return render(request, 'Student_Results/results/publish_grades.html', context)


@teacher_login_required
def export_results_csv(request):
    teacher = get_teacher(request)
    if not teacher:
        return HttpResponse("Unauthorized", status=403)
    
    teacher_subjects = get_teacher_subjects(teacher)
    results = StudentResult.objects.filter(subject__in=teacher_subjects).select_related('student', 'subject', 'exam_type')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="results.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Roll Number', 'Student Name', 'Department', 'Subject', 'Exam Type',
        'Raw Marks', 'Max Raw Marks', 'Weighted Marks', 'Max Weighted',
        'Percentage', 'Grade', 'Grade Points', 'Semester', 'Year', 'Exam Date'
    ])
    
    for r in results:
        writer.writerow([
            r.student.roll_no, r.student.name,
            r.student.department.name if r.student.department else '',
            r.subject.subject_name, r.exam_type.name,
            r.marks_obtained, r.raw_max_marks, r.weighted_marks, r.weighted_max,
            r.percentage, r.grade, r.grade_points,
            r.semester, r.year, r.exam_date
        ])
    
    return response


def get_students_ajax(request):
    department_id = request.GET.get('department')
    year = request.GET.get('year')
    students = Student.objects.filter(
        department_id=department_id, year=year
    ).values('id', 'name', 'roll_no').order_by('roll_no')
    return JsonResponse({'students': list(students)})


# ==================== STUDENT SELF-VIEW ====================

def student_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        student_id = request.session.get('student_id')
        if not student_id:
            messages.error(request, "Please login as student to access this page.")
            return redirect('student_login')
        try:
            student = Student.objects.get(id=student_id, is_student_active=True)
            request.student = student
        except Student.DoesNotExist:
            if 'student_id' in request.session:
                del request.session['student_id']
            messages.error(request, "Session expired. Please login again.")
            return redirect('student_login')
        return view_func(request, *args, **kwargs)
    return wrapper

@student_login_required
def student_grade_card_view(request):
    student = request.student
    semester = request.GET.get('semester')
    year = request.GET.get('year')
    
    # Get all exam results for this student
    results = StudentResult.objects.filter(student=student).select_related('subject', 'exam_type').order_by('subject__subject_name', 'exam_type__order')
    if semester:
        results = results.filter(semester=semester)
    if year:
        results = results.filter(year=year)
    
    # Build a lookup dictionary: {subject_id: {exam_code: weighted_marks}}
    results_dict = {}
    for r in results:
        if r.subject_id not in results_dict:
            results_dict[r.subject_id] = {}
        results_dict[r.subject_id][r.exam_type.code] = r.weighted_marks
    
    # Get subject totals
    subject_totals = SubjectTotalMarks.objects.filter(student=student).select_related('subject').order_by('subject__subject_name')
    if semester:
        subject_totals = subject_totals.filter(semester=semester)
    if year:
        subject_totals = subject_totals.filter(year=year)
    
    # Pre-process subject data for template
    subject_data = []
    total_weighted_sum = Decimal('0.00')
    total_max_sum = Decimal('0.00')
    total_gp_sum = Decimal('0.00')
    
    for st in subject_totals:
        subject_id = st.subject_id
        subject_results = results_dict.get(subject_id, {})
        
        data = {
            'subject_name': st.subject.subject_name,
            'subject_code': st.subject.subject_code,
            'credits': st.subject.credits,
            'end_sem': subject_results.get('END_SEM'),
            'mid_sem': subject_results.get('MID_SEM'),
            'assignment': subject_results.get('ASSIGN'),
            'quiz': subject_results.get('QUIZ'),
            'total_weighted': st.total_weighted_marks,
            'total_max': st.total_max_marks,
            'percentage': st.overall_percentage,
            'grade': st.grade,
            'grade_points': st.grade_points,
            'exams_entered': st.exams_entered,
            'total_exams': st.total_exams,
            'is_complete': st.is_complete,
        }
        subject_data.append(data)
        
        total_weighted_sum += st.total_weighted_marks
        total_max_sum += st.total_max_marks
        total_gp_sum += st.grade_points
    
    # Calculate SGPA and CGPA
    sgpa_data = calculate_sgpa(student.id, semester or '', year or '')
    cgpa_data = calculate_cgpa(student.id)
    all_sheets = SemesterGradeSheet.objects.filter(student=student).order_by('-year', '-semester')
    
    current_sheet = SemesterGradeSheet.objects.filter(
        student=student, semester=semester or '', year=year or ''
    ).first()
    is_published = current_sheet.is_published if current_sheet else False
    
    context = {
        'student': student,
        'results': results,
        'subject_totals': subject_totals,
        'subject_data': subject_data,
        'total_weighted_sum': total_weighted_sum,
        'total_max_sum': total_max_sum,
        'total_gp_sum': total_gp_sum,
        'sgpa': sgpa_data['sgpa'],
        'cgpa': cgpa_data['cgpa'],
        'total_credits': sgpa_data['total_credits'],
        'all_sheets': all_sheets,
        'is_published': is_published,
        'selected_semester': semester or '',
        'selected_year': year or '',
        'semester_choices': Subject.SEMESTER_CHOICES,
        'year_choices': Subject.YEAR_CHOICES,
        'title': 'My Grade Card'
    }
    return render(request, 'Student_Results/results/student_grade_card_view.html', context)