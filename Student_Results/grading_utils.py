# import math
# from decimal import Decimal, ROUND_HALF_UP
# from django.db.models import Avg, StdDev, Count, Q, Max, Min

# # Grade scale configuration
# GRADE_SCALE = [
#     ('O', Decimal('10.00'), None, 1.5),
#     ('A+', Decimal('9.00'), 0.5, 1.5),
#     ('A', Decimal('8.00'), -0.5, 0.5),
#     ('B+', Decimal('7.00'), -1.0, -0.5),
#     ('B', Decimal('6.00'), -1.5, -1.0),
#     ('C', Decimal('5.00'), -2.0, -1.5),
#     ('P', Decimal('4.00'), None, None),
#     ('F', Decimal('0.00'), None, None),
# ]

# ABSOLUTE_PASS_PERCENTAGE = Decimal('35.00')


# def round_decimal(value, places=2):
#     """Round decimal to specified places."""
#     if value is None:
#         return Decimal('0.00')
#     quantize_str = '0.' + '0' * places
#     return Decimal(str(value)).quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


# def calculate_class_statistics(subject_id, exam_type_id, semester=None, year=None):
#     """Calculate mean and standard deviation for a subject-exam combination."""
#     from .models import StudentResult

#     queryset = StudentResult.objects.filter(
#         subject_id=subject_id,
#         exam_type_id=exam_type_id
#     )

#     if semester:
#         queryset = queryset.filter(semester=semester)
#     if year:
#         queryset = queryset.filter(year=year)

#     stats = queryset.aggregate(
#         mean=Avg('percentage'),
#         std_dev=StdDev('percentage'),
#         count=Count('id')
#     )

#     if stats['count'] < 5:
#         return None, None

#     mean = round_decimal(stats['mean'])
#     std_dev = round_decimal(stats['std_dev'])

#     if std_dev < Decimal('5.00'):
#         std_dev = Decimal('5.00')

#     return mean, std_dev


# def get_relative_grade(percentage, mean, std_dev):
#     """Determine grade based on relative grading."""
#     percentage = round_decimal(percentage)

#     if percentage < ABSOLUTE_PASS_PERCENTAGE:
#         return 'F', Decimal('0.00')

#     if mean is None or std_dev is None:
#         if percentage >= Decimal('90.00'):
#             return 'O', Decimal('10.00')
#         elif percentage >= Decimal('80.00'):
#             return 'A+', Decimal('9.00')
#         elif percentage >= Decimal('70.00'):
#             return 'A', Decimal('8.00')
#         elif percentage >= Decimal('60.00'):
#             return 'B+', Decimal('7.00')
#         elif percentage >= Decimal('55.00'):
#             return 'B', Decimal('6.00')
#         elif percentage >= Decimal('50.00'):
#             return 'C', Decimal('5.00')
#         elif percentage >= Decimal('35.00'):
#             return 'P', Decimal('4.00')
#         else:
#             return 'F', Decimal('0.00')

#     mean = round_decimal(mean)
#     std_dev = round_decimal(std_dev)

#     if percentage >= (mean + Decimal('1.5') * std_dev):
#         return 'O', Decimal('10.00')
#     elif percentage >= (mean + Decimal('0.5') * std_dev):
#         return 'A+', Decimal('9.00')
#     elif percentage >= (mean - Decimal('0.5') * std_dev):
#         return 'A', Decimal('8.00')
#     elif percentage >= (mean - Decimal('1.0') * std_dev):
#         return 'B+', Decimal('7.00')
#     elif percentage >= (mean - Decimal('1.5') * std_dev):
#         return 'B', Decimal('6.00')
#     elif percentage >= (mean - Decimal('2.0') * std_dev):
#         return 'C', Decimal('5.00')
#     elif percentage >= ABSOLUTE_PASS_PERCENTAGE:
#         return 'P', Decimal('4.00')
#     else:
#         return 'F', Decimal('0.00')


# def assign_grades_for_exam(subject_id, exam_type_id, semester=None, year=None):
#     """Calculate and assign grades for all students in a subject-exam combination."""
#     from .models import StudentResult

#     mean, std_dev = calculate_class_statistics(subject_id, exam_type_id, semester, year)

#     queryset = StudentResult.objects.filter(
#         subject_id=subject_id,
#         exam_type_id=exam_type_id
#     )

#     if semester:
#         queryset = queryset.filter(semester=semester)
#     if year:
#         queryset = queryset.filter(year=year)

#     updated_count = 0
#     for result in queryset:
#         grade, grade_points = get_relative_grade(result.percentage, mean, std_dev)
#         result.grade = grade
#         result.grade_points = grade_points
#         result.save(update_fields=['grade', 'grade_points'])
#         updated_count += 1

#     return updated_count, mean, std_dev


# def calculate_sgpa(student_id, semester, year):
#     """Calculate SGPA for a student in a specific semester and year."""
#     from .models import StudentResult

#     results = StudentResult.objects.filter(
#         student_id=student_id,
#         semester=semester,
#         year=year,
#         grade__isnull=False
#     ).select_related('subject')

#     total_credits = Decimal('0.00')
#     total_weighted_points = Decimal('0.00')

#     for result in results:
#         credits = Decimal(str(result.subject.credits or 0))
#         grade_points = result.grade_points or Decimal('0.00')
#         total_credits += credits
#         total_weighted_points += credits * grade_points

#     if total_credits > 0:
#         sgpa = total_weighted_points / total_credits
#         sgpa = round_decimal(sgpa)
#     else:
#         sgpa = Decimal('0.00')

#     return {
#         'sgpa': sgpa,
#         'total_credits': total_credits,
#         'total_grade_points': total_weighted_points,
#         'subject_count': results.count()
#     }


# def calculate_cgpa(student_id):
#     """Calculate CGPA across all published semesters."""
#     from .models import StudentResult

#     results = StudentResult.objects.filter(
#         student_id=student_id,
#         grade__isnull=False
#     ).select_related('subject')

#     total_credits = Decimal('0.00')
#     total_weighted_points = Decimal('0.00')

#     for result in results:
#         credits = Decimal(str(result.subject.credits or 0))
#         grade_points = result.grade_points or Decimal('0.00')
#         total_credits += credits
#         total_weighted_points += credits * grade_points

#     if total_credits > 0:
#         cgpa = total_weighted_points / total_credits
#         cgpa = round_decimal(cgpa)
#     else:
#         cgpa = Decimal('0.00')

#     return {
#         'cgpa': cgpa,
#         'total_credits': total_credits,
#         'total_grade_points': total_weighted_points,
#         'semester_count': results.values('semester', 'year').distinct().count()
#     }


# def update_semester_grade_sheet(student_id, semester, year, published_by=None):
#     """Update or create SemesterGradeSheet with calculated SGPA and CGPA."""
#     from .models import SemesterGradeSheet

#     sgpa_data = calculate_sgpa(student_id, semester, year)
#     cgpa_data = calculate_cgpa(student_id)

#     grade_sheet, created = SemesterGradeSheet.objects.update_or_create(
#         student_id=student_id,
#         semester=semester,
#         year=year,
#         defaults={
#             'total_credits': sgpa_data['total_credits'],
#             'total_grade_points': sgpa_data['total_grade_points'],
#             'sgpa': sgpa_data['sgpa'],
#             'cgpa': cgpa_data['cgpa'],
#         }
#     )

#     return grade_sheet


# def get_grade_distribution(subject_id, exam_type_id, semester=None, year=None):
#     """Get count of students per grade for a subject-exam combination."""
#     from .models import StudentResult
#     from django.db.models import Count

#     queryset = StudentResult.objects.filter(
#         subject_id=subject_id,
#         exam_type_id=exam_type_id
#     )

#     if semester:
#         queryset = queryset.filter(semester=semester)
#     if year:
#         queryset = queryset.filter(year=year)

#     distribution = queryset.values('grade').annotate(
#         count=Count('id')
#     ).order_by('grade')

#     return {item['grade']: item['count'] for item in distribution}


# def get_subject_statistics(subject_id, exam_type_id=None, semester=None, year=None):
#     """Get comprehensive statistics for a subject."""
#     from .models import StudentResult
#     from django.db.models import Avg, Max, Min, Count

#     queryset = StudentResult.objects.filter(subject_id=subject_id)

#     if exam_type_id:
#         queryset = queryset.filter(exam_type_id=exam_type_id)
#     if semester:
#         queryset = queryset.filter(semester=semester)
#     if year:
#         queryset = queryset.filter(year=year)

#     stats = queryset.aggregate(
#         avg_marks=Avg('marks_obtained'),
#         avg_percentage=Avg('percentage'),
#         max_marks=Max('marks_obtained'),
#         min_marks=Min('marks_obtained'),
#         total_students=Count('id', distinct=True),
#         pass_count=Count('id', filter=Q(percentage__gte=ABSOLUTE_PASS_PERCENTAGE))
#     )

#     total = stats['total_students'] or 0
#     passed = stats['pass_count'] or 0

#     stats['pass_percentage'] = round_decimal((Decimal(str(passed)) / Decimal(str(total))) * 100) if total > 0 else Decimal('0.00')
#     stats['fail_count'] = total - passed

#     return stats


import math
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Avg, StdDev, Count, Q, Max, Min, Sum

GRADE_SCALE = [
    ('O', Decimal('10.00'), None, Decimal('1.5')),
    ('A+', Decimal('9.00'), Decimal('0.5'), Decimal('1.5')),
    ('A', Decimal('8.00'), Decimal('-0.5'), Decimal('0.5')),
    ('B+', Decimal('7.00'), Decimal('-1.0'), Decimal('-0.5')),
    ('B', Decimal('6.00'), Decimal('-1.5'), Decimal('-1.0')),
    ('C', Decimal('5.00'), Decimal('-2.0'), Decimal('-1.5')),
    ('P', Decimal('4.00'), None, None),
    ('F', Decimal('0.00'), None, None),
]

ABSOLUTE_PASS_PERCENTAGE = Decimal('40.00')


def round_decimal(value, places=2):
    if value is None:
        return Decimal('0.00')
    quantize_str = '0.' + '0' * places
    return Decimal(str(value)).quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def get_grade_from_percentage(percentage):
    """Absolute grading for subject totals (out of 100)"""
    percentage = round_decimal(percentage)
    
    if percentage >= Decimal('90.00'):
        return 'O', Decimal('10.00')
    elif percentage >= Decimal('80.00'):
        return 'A+', Decimal('9.00')
    elif percentage >= Decimal('70.00'):
        return 'A', Decimal('8.00')
    elif percentage >= Decimal('60.00'):
        return 'B+', Decimal('7.00')
    elif percentage >= Decimal('55.00'):
        return 'B', Decimal('6.00')
    elif percentage >= Decimal('50.00'):
        return 'C', Decimal('5.00')
    elif percentage >= ABSOLUTE_PASS_PERCENTAGE:
        return 'P', Decimal('4.00')
    else:
        return 'F', Decimal('0.00')


def calculate_class_statistics(subject_id, exam_type_id, semester=None, year=None):
    from .models import StudentResult
    queryset = StudentResult.objects.filter(subject_id=subject_id, exam_type_id=exam_type_id)
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    stats = queryset.aggregate(mean=Avg('percentage'), std_dev=StdDev('percentage'), count=Count('id'))
    if stats['count'] < 5:
        return None, None
    mean = round_decimal(stats['mean'])
    std_dev = round_decimal(stats['std_dev'])
    if std_dev < Decimal('5.00'):
        std_dev = Decimal('5.00')
    return mean, std_dev


def get_relative_grade(percentage, mean, std_dev):
    """Relative grading for individual exams"""
    percentage = round_decimal(percentage)
    if percentage < ABSOLUTE_PASS_PERCENTAGE:
        return 'F', Decimal('0.00')
    if mean is None or std_dev is None:
        return get_grade_from_percentage(percentage)
    
    mean = round_decimal(mean)
    std_dev = round_decimal(std_dev)
    
    if percentage >= (mean + Decimal('1.5') * std_dev):
        return 'O', Decimal('10.00')
    elif percentage >= (mean + Decimal('0.5') * std_dev):
        return 'A+', Decimal('9.00')
    elif percentage >= (mean - Decimal('0.5') * std_dev):
        return 'A', Decimal('8.00')
    elif percentage >= (mean - Decimal('1.0') * std_dev):
        return 'B+', Decimal('7.00')
    elif percentage >= (mean - Decimal('1.5') * std_dev):
        return 'B', Decimal('6.00')
    elif percentage >= (mean - Decimal('2.0') * std_dev):
        return 'C', Decimal('5.00')
    elif percentage >= ABSOLUTE_PASS_PERCENTAGE:
        return 'P', Decimal('4.00')
    else:
        return 'F', Decimal('0.00')


def assign_grades_for_exam(subject_id, exam_type_id, semester=None, year=None):
    from .models import StudentResult
    mean, std_dev = calculate_class_statistics(subject_id, exam_type_id, semester, year)
    queryset = StudentResult.objects.filter(subject_id=subject_id, exam_type_id=exam_type_id)
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    
    updated_count = 0
    for result in queryset:
        grade, grade_points = get_relative_grade(result.percentage, mean, std_dev)
        result.grade = grade
        result.grade_points = grade_points
        result.save(update_fields=['grade', 'grade_points'])
        updated_count += 1
    return updated_count, mean, std_dev


def calculate_subject_grade(student_id, subject_id, semester, year):
    """Calculate overall grade for a student in a subject"""
    from .models import StudentResult
    
    results = StudentResult.objects.filter(
        student_id=student_id, subject_id=subject_id, semester=semester, year=year
    )
    
    total_weighted = Decimal('0.00')
    total_max = Decimal('0.00')
    
    for result in results:
        total_weighted += result.weighted_marks or Decimal('0.00')
        total_max += result.weighted_max or Decimal('0.00')
    
    if total_max > 0:
        percentage = (total_weighted / total_max) * 100
        percentage = round_decimal(percentage)
    else:
        percentage = Decimal('0.00')
    
    grade, grade_points = get_grade_from_percentage(percentage)
    
    return {
        'grade': grade,
        'grade_points': grade_points,
        'total_weighted': total_weighted,
        'total_max': total_max,
        'percentage': percentage,
        'exams_count': results.count()
    }


def update_subject_total_marks(student_id, subject_id, semester, year):
    from .models import SubjectTotalMarks, StudentResult
    
    result_data = calculate_subject_grade(student_id, subject_id, semester, year)
    
    total_marks, created = SubjectTotalMarks.objects.update_or_create(
        student_id=student_id,
        subject_id=subject_id,
        semester=semester,
        year=year,
        defaults={
            'total_weighted_marks': result_data['total_weighted'],
            'total_max_marks': result_data['total_max'],
            'overall_percentage': result_data['percentage'],
            'grade': result_data['grade'],
            'grade_points': result_data['grade_points'],
            'exams_entered': StudentResult.objects.filter(
                student_id=student_id, subject_id=subject_id, semester=semester, year=year, marks_obtained__gt=0
            ).count(),
            'total_exams': 4,
            'is_complete': result_data['exams_count'] >= 4
        }
    )
    return total_marks


def calculate_sgpa(student_id, semester, year):
    from .models import SubjectTotalMarks
    
    subject_totals = SubjectTotalMarks.objects.filter(
        student_id=student_id, semester=semester, year=year
    ).select_related('subject')
    
    total_credits = Decimal('0.00')
    total_weighted_points = Decimal('0.00')
    
    for st in subject_totals:
        credits = Decimal(str(st.subject.credits or 0))
        grade_points = st.grade_points or Decimal('0.00')
        total_credits += credits
        total_weighted_points += credits * grade_points
    
    if total_credits > 0:
        sgpa = total_weighted_points / total_credits
        sgpa = round_decimal(sgpa)
    else:
        sgpa = Decimal('0.00')
    
    return {
        'sgpa': sgpa,
        'total_credits': total_credits,
        'total_grade_points': total_weighted_points,
        'subject_count': subject_totals.count(),
        'subjects': subject_totals
    }


def calculate_cgpa(student_id):
    from .models import SubjectTotalMarks
    
    all_totals = SubjectTotalMarks.objects.filter(student_id=student_id).select_related('subject')
    
    total_credits = Decimal('0.00')
    total_weighted_points = Decimal('0.00')
    
    for st in all_totals:
        credits = Decimal(str(st.subject.credits or 0))
        grade_points = st.grade_points or Decimal('0.00')
        total_credits += credits
        total_weighted_points += credits * grade_points
    
    if total_credits > 0:
        cgpa = total_weighted_points / total_credits
        cgpa = round_decimal(cgpa)
    else:
        cgpa = Decimal('0.00')
    
    return {
        'cgpa': cgpa,
        'total_credits': total_credits,
        'total_grade_points': total_weighted_points,
        'semester_count': all_totals.values('semester', 'year').distinct().count(),
        'subjects': all_totals
    }


def update_semester_grade_sheet(student_id, semester, year, published_by=None):
    from .models import SemesterGradeSheet
    
    sgpa_data = calculate_sgpa(student_id, semester, year)
    cgpa_data = calculate_cgpa(student_id)
    
    grade_sheet, created = SemesterGradeSheet.objects.update_or_create(
        student_id=student_id,
        semester=semester,
        year=year,
        defaults={
            'total_credits': sgpa_data['total_credits'],
            'total_grade_points': sgpa_data['total_grade_points'],
            'sgpa': sgpa_data['sgpa'],
            'cgpa': cgpa_data['cgpa'],
        }
    )
    return grade_sheet


def get_grade_distribution(subject_id, exam_type_id=None, semester=None, year=None):
    from .models import StudentResult
    queryset = StudentResult.objects.filter(subject_id=subject_id)
    if exam_type_id:
        queryset = queryset.filter(exam_type_id=exam_type_id)
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    distribution = queryset.values('grade').annotate(count=Count('id')).order_by('grade')
    return {item['grade']: item['count'] for item in distribution}


def get_subject_statistics(subject_id, exam_type_id=None, semester=None, year=None):
    from .models import StudentResult
    queryset = StudentResult.objects.filter(subject_id=subject_id)
    if exam_type_id:
        queryset = queryset.filter(exam_type_id=exam_type_id)
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    
    stats = queryset.aggregate(
        avg_marks=Avg('marks_obtained'),
        avg_percentage=Avg('percentage'),
        avg_weighted=Avg('weighted_marks'),
        max_marks=Max('marks_obtained'),
        min_marks=Min('marks_obtained'),
        total_students=Count('id', distinct=True),
        pass_count=Count('id', filter=Q(percentage__gte=ABSOLUTE_PASS_PERCENTAGE))
    )
    
    total = stats['total_students'] or 0
    passed = stats['pass_count'] or 0
    stats['pass_percentage'] = round_decimal((Decimal(str(passed)) / Decimal(str(total))) * 100) if total > 0 else Decimal('0.00')
    stats['fail_count'] = total - passed
    return stats


def get_subject_total_statistics(subject_id, semester=None, year=None):
    from .models import SubjectTotalMarks
    queryset = SubjectTotalMarks.objects.filter(subject_id=subject_id)
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    
    stats = queryset.aggregate(
        avg_total=Avg('total_weighted_marks'),
        avg_percentage=Avg('overall_percentage'),
        max_total=Max('total_weighted_marks'),
        min_total=Min('total_weighted_marks'),
        total_students=Count('id', distinct=True),
        pass_count=Count('id', filter=Q(overall_percentage__gte=ABSOLUTE_PASS_PERCENTAGE))
    )
    
    total = stats['total_students'] or 0
    passed = stats['pass_count'] or 0
    stats['pass_percentage'] = round_decimal((Decimal(str(passed)) / Decimal(str(total))) * 100) if total > 0 else Decimal('0.00')
    stats['fail_count'] = total - passed
    return stats