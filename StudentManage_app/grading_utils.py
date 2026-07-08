# """
# Relative Grading System for Student Results
# Supports SGPA, CGPA calculation with credit-based weighting
# """
# from decimal import Decimal, ROUND_HALF_UP
# from django.db.models import Avg, Max, Min, StdDev, Count

# # Grade Point Mapping (10-point scale)
# GRADE_SCALE = {
#     'O':  {'min': 90, 'points': Decimal('10.00'), 'description': 'Outstanding'},
#     'A+': {'min': 80, 'points': Decimal('9.00'),  'description': 'Excellent'},
#     'A':  {'min': 70, 'points': Decimal('8.00'),  'description': 'Very Good'},
#     'B+': {'min': 60, 'points': Decimal('7.00'),  'description': 'Good'},
#     'B':  {'min': 50, 'points': Decimal('6.00'),  'description': 'Above Average'},
#     'C':  {'min': 40, 'points': Decimal('5.00'),  'description': 'Average'},
#     'P':  {'min': 35, 'points': Decimal('4.00'),  'description': 'Pass'},
#     'F':  {'min': 0,  'points': Decimal('0.00'),  'description': 'Fail'},
# }
# def get_absolute_grade(percentage):
#     """Get grade based on absolute percentage (fallback method)"""
#     for grade, data in sorted(GRADE_SCALE.items(), key=lambda x: x[1]['min'], reverse=True):
#         if percentage >= data['min']:
#             return grade, data['points']
#     return 'F', Decimal('0.00')

# def calculate_relative_grades(subject_id, exam_type_id, semester, year):
#     """
#     Calculate relative grades for all students in a subject.
#     Uses mean and standard deviation for relative grading.
#     """
#     from .models import StudentResult

#     results = StudentResult.objects.filter(
#         subject_id=subject_id,
#         exam_type_id=exam_type_id,
#         semester=semester,
#         year=year
#     )

#     if not results.exists():
#         return []

#     # Calculate statistics
#     stats = results.aggregate(
#         avg=Avg('percentage'),
#         max_marks=Max('percentage'),
#         min_marks=Min('percentage'),
#         std_dev=StdDev('percentage'),
#         count=Count('id')
#     )

#     avg = stats['avg'] or 0
#     std_dev = stats['std_dev'] or 0
#     count = stats['count'] or 1

#     # Relative grading thresholds (based on normal distribution)
#     thresholds = {
#         'O':  avg + (1.5 * std_dev) if std_dev else 90,
#         'A+': avg + (0.5 * std_dev) if std_dev else 80,
#         'A':  avg - (0.5 * std_dev) if std_dev else 70,
#         'B+': avg - (1.0 * std_dev) if std_dev else 60,
#         'B':  avg - (1.5 * std_dev) if std_dev else 50,
#         'C':  avg - (2.0 * std_dev) if std_dev else 40,
#         'P':  35,  # Absolute minimum pass
#     }

#     updated_results = []
#     for result in results:
#         percentage = float(result.percentage)

#         # Determine grade
#         if percentage >= thresholds['O']:
#             grade, points = 'O', Decimal('10.00')
#         elif percentage >= thresholds['A+']:
#             grade, points = 'A+', Decimal('9.00')
#         elif percentage >= thresholds['A']:
#             grade, points = 'A', Decimal('8.00')
#         elif percentage >= thresholds['B+']:
#             grade, points = 'B+', Decimal('7.00')
#         elif percentage >= thresholds['B']:
#             grade, points = 'B', Decimal('6.00')
#         elif percentage >= thresholds['C']:
#             grade, points = 'C', Decimal('5.00')
#         elif percentage >= thresholds['P']:
#             grade, points = 'P', Decimal('4.00')
#         else:
#             grade, points = 'F', Decimal('0.00')

#         result.grade = grade
#         result.grade_points = points
#         result.save(update_fields=['grade', 'grade_points'])
#         updated_results.append(result)

#     return {
#         'results': updated_results,
#         'stats': {
#             'average': round(avg, 2),
#             'std_dev': round(std_dev, 2) if std_dev else 0,
#             'highest': round(float(stats['max_marks'] or 0), 2),
#             'lowest': round(float(stats['min_marks'] or 0), 2),
#             'total_students': count,
#             'thresholds': {k: round(v, 2) for k, v in thresholds.items()}
#         }
#     }


# def calculate_sgpa(student, semester, year):
#     """
#     Calculate SGPA for a student in a specific semester.
#     SGPA = Sigma(Credits x Grade Points) / Sigma(Credits)
#     """
#     from .models import StudentResult

#     results = StudentResult.objects.filter(
#         student=student,
#         semester=semester,
#         year=year
#     ).select_related('subject')

#     if not results.exists():
#         return Decimal('0.00'), []

#     total_credits = Decimal('0.00')
#     total_weighted_points = Decimal('0.00')
#     subject_details = []

#     for result in results:
#         credits = Decimal(str(result.subject.credits))
#         points = result.grade_points

#         total_credits += credits
#         total_weighted_points += credits * points

#         subject_details.append({
#             'subject': result.subject,
#             'credits': credits,
#             'marks': result.marks_obtained,
#             'percentage': result.percentage,
#             'grade': result.grade,
#             'grade_points': points,
#             'weighted_points': credits * points
#         })

#     sgpa = (total_weighted_points / total_credits).quantize(
#         Decimal('0.01'), rounding=ROUND_HALF_UP
#     ) if total_credits > 0 else Decimal('0.00')

#     return sgpa, {
#         'total_credits': total_credits,
#         'total_weighted_points': total_weighted_points,
#         'subjects': subject_details
#     }


# def calculate_cgpa(student, up_to_semester=None, up_to_year=None):
#     """
#     Calculate CGPA up to a specific semester.
#     CGPA = Sigma(SGPA x Credits for that semester) / Sigma(Total Credits)
#     """
#     from .models import SemesterGradeSheet

#     sheets = SemesterGradeSheet.objects.filter(
#         student=student,
#         is_published=True
#     )

#     if up_to_semester:
#         semester_order = ['1st Semester', '2nd Semester', '3rd Semester', 
#                           '4th Semester', '5th Semester', '6th Semester',
#                           '7th Semester', '8th Semester']
#         up_to_index = semester_order.index(up_to_semester) if up_to_semester in semester_order else 999
#         sheets = [s for s in sheets if semester_order.index(s.semester) <= up_to_index]

#     if not sheets:
#         return Decimal('0.00')

#     total_credits = Decimal('0.00')
#     total_weighted_sgpa = Decimal('0.00')

#     for sheet in sheets:
#         credits = sheet.total_credits
#         total_credits += credits
#         total_weighted_sgpa += credits * sheet.sgpa

#     cgpa = (total_weighted_sgpa / total_credits).quantize(
#         Decimal('0.01'), rounding=ROUND_HALF_UP
#     ) if total_credits > 0 else Decimal('0.00')

#     return cgpa


# def generate_semester_grade_sheet(student, semester, year, published_by=None):
#     """
#     Generate or update a semester grade sheet for a student.
#     """
#     sgpa, details = calculate_sgpa(student, semester, year)
#     cgpa = calculate_cgpa(student, up_to_semester=semester)

#     sheet, created = SemesterGradeSheet.objects.update_or_create(
#         student=student,
#         semester=semester,
#         year=year,
#         defaults={
#             'total_credits': details['total_credits'],
#             'total_grade_points': details['total_weighted_points'],
#             'sgpa': sgpa,
#             'cgpa': cgpa,
#         }
#     )

#     if published_by:
#         sheet.is_published = True
#         sheet.published_by = published_by
#         from django.utils import timezone
#         sheet.published_at = timezone.now()
#         sheet.save()

#     return sheet


import math
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Avg, StdDev, Count, Q ,Max ,Min

# Grade scale configuration
GRADE_SCALE = [
    ('O', Decimal('10.00'), None, 1.5),      # >= mean + 1.5σ
    ('A+', Decimal('9.00'), 0.5, 1.5),       # >= mean + 0.5σ
    ('A', Decimal('8.00'), -0.5, 0.5),       # >= mean - 0.5σ
    ('B+', Decimal('7.00'), -1.0, -0.5),     # >= mean - 1.0σ
    ('B', Decimal('6.00'), -1.5, -1.0),      # >= mean - 1.5σ
    ('C', Decimal('5.00'), -2.0, -1.5),      # >= mean - 2.0σ
    ('P', Decimal('4.00'), None, None),      # >= 35%
    ('F', Decimal('0.00'), None, None),        # < 35%
]

ABSOLUTE_PASS_PERCENTAGE = Decimal('35.00')


def round_decimal(value, places=2):
    """Round decimal to specified places."""
    if value is None:
        return Decimal('0.00')
    quantize_str = '0.' + '0' * places
    return Decimal(str(value)).quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_class_statistics(subject_id, exam_type_id, semester=None, year=None):
    """
    Calculate mean and standard deviation for a subject-exam combination.
    Returns (mean, std_dev) or (None, None) if insufficient data.
    """
    from .models import StudentResult
    
    queryset = StudentResult.objects.filter(
        subject_id=subject_id,
        exam_type_id=exam_type_id
    )
    
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    
    stats = queryset.aggregate(
        mean=Avg('percentage'),
        std_dev=StdDev('percentage'),
        count=Count('id')
    )
    
    if stats['count'] < 5:
        return None, None
    
    mean = round_decimal(stats['mean'])
    std_dev = round_decimal(stats['std_dev'])
    
    # Minimum std_dev to prevent extreme grade boundaries
    if std_dev < Decimal('5.00'):
        std_dev = Decimal('5.00')
    
    return mean, std_dev


def get_relative_grade(percentage, mean, std_dev):
    """
    Determine grade based on relative grading (mean & std deviation).
    Falls back to absolute grading if mean/std_dev not available.
    """
    percentage = round_decimal(percentage)
    
    # Absolute fail check
    if percentage < ABSOLUTE_PASS_PERCENTAGE:
        return 'F', Decimal('0.00')
    
    if mean is None or std_dev is None:
        # Fallback absolute grading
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
        elif percentage >= Decimal('35.00'):
            return 'P', Decimal('4.00')
        else:
            return 'F', Decimal('0.00')
    
    mean = round_decimal(mean)
    std_dev = round_decimal(std_dev)
    
    # Relative grading based on class performance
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
    """
    Calculate and assign grades for all students in a subject-exam combination.
    """
    from .models import StudentResult
    
    mean, std_dev = calculate_class_statistics(subject_id, exam_type_id, semester, year)
    
    queryset = StudentResult.objects.filter(
        subject_id=subject_id,
        exam_type_id=exam_type_id
    )
    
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


def calculate_sgpa(student_id, semester, year):
    """
    Calculate SGPA for a student in a specific semester and year.
    SGPA = Σ(Credits × Grade Points) / Σ(Credits)
    """
    from .models import StudentResult
    
    results = StudentResult.objects.filter(
        student_id=student_id,
        semester=semester,
        year=year,
        grade__isnull=False
    ).select_related('subject')
    
    total_credits = Decimal('0.00')
    total_weighted_points = Decimal('0.00')
    
    for result in results:
        credits = Decimal(str(result.subject.credits or 0))
        grade_points = result.grade_points or Decimal('0.00')
        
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
        'subject_count': results.count()
    }


def calculate_cgpa(student_id):
    """
    Calculate CGPA across all published semesters.
    CGPA = Σ(All Credits × Grade Points) / Σ(All Credits)
    """
    from .models import StudentResult
    
    results = StudentResult.objects.filter(
        student_id=student_id,
        grade__isnull=False
    ).select_related('subject')
    
    total_credits = Decimal('0.00')
    total_weighted_points = Decimal('0.00')
    
    for result in results:
        credits = Decimal(str(result.subject.credits or 0))
        grade_points = result.grade_points or Decimal('0.00')
        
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
        'semester_count': results.values('semester', 'year').distinct().count()
    }


def update_semester_grade_sheet(student_id, semester, year, published_by=None):
    """
    Update or create SemesterGradeSheet with calculated SGPA and CGPA.
    """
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


def get_grade_distribution(subject_id, exam_type_id, semester=None, year=None):
    """
    Get count of students per grade for a subject-exam combination.
    """
    from .models import StudentResult
    from django.db.models import Count
    
    queryset = StudentResult.objects.filter(
        subject_id=subject_id,
        exam_type_id=exam_type_id
    )
    
    if semester:
        queryset = queryset.filter(semester=semester)
    if year:
        queryset = queryset.filter(year=year)
    
    distribution = queryset.values('grade').annotate(
        count=Count('id')
    ).order_by('grade')
    
    return {item['grade']: item['count'] for item in distribution}


def get_subject_statistics(subject_id, exam_type_id=None, semester=None, year=None):
    """
    Get comprehensive statistics for a subject.
    """
    from .models import StudentResult
    from django.db.models import Avg, Max, Min, Count
    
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