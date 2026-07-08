"""
Relative Grading System for Student Results
Supports SGPA, CGPA calculation with credit-based weighting
"""
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Avg, Max, Min, StdDev, Count

# Grade Point Mapping (10-point scale)
GRADE_SCALE = {
    'O':  {'min': 90, 'points': Decimal('10.00'), 'description': 'Outstanding'},
    'A+': {'min': 80, 'points': Decimal('9.00'),  'description': 'Excellent'},
    'A':  {'min': 70, 'points': Decimal('8.00'),  'description': 'Very Good'},
    'B+': {'min': 60, 'points': Decimal('7.00'),  'description': 'Good'},
    'B':  {'min': 50, 'points': Decimal('6.00'),  'description': 'Above Average'},
    'C':  {'min': 40, 'points': Decimal('5.00'),  'description': 'Average'},
    'P':  {'min': 35, 'points': Decimal('4.00'),  'description': 'Pass'},
    'F':  {'min': 0,  'points': Decimal('0.00'),  'description': 'Fail'},
}
def get_absolute_grade(percentage):
    """Get grade based on absolute percentage (fallback method)"""
    for grade, data in sorted(GRADE_SCALE.items(), key=lambda x: x[1]['min'], reverse=True):
        if percentage >= data['min']:
            return grade, data['points']
    return 'F', Decimal('0.00')

def calculate_relative_grades(subject_id, exam_type_id, semester, year):
    """
    Calculate relative grades for all students in a subject.
    Uses mean and standard deviation for relative grading.
    """
    from .models import StudentResult

    results = StudentResult.objects.filter(
        subject_id=subject_id,
        exam_type_id=exam_type_id,
        semester=semester,
        year=year
    )

    if not results.exists():
        return []

    # Calculate statistics
    stats = results.aggregate(
        avg=Avg('percentage'),
        max_marks=Max('percentage'),
        min_marks=Min('percentage'),
        std_dev=StdDev('percentage'),
        count=Count('id')
    )

    avg = stats['avg'] or 0
    std_dev = stats['std_dev'] or 0
    count = stats['count'] or 1

    # Relative grading thresholds (based on normal distribution)
    thresholds = {
        'O':  avg + (1.5 * std_dev) if std_dev else 90,
        'A+': avg + (0.5 * std_dev) if std_dev else 80,
        'A':  avg - (0.5 * std_dev) if std_dev else 70,
        'B+': avg - (1.0 * std_dev) if std_dev else 60,
        'B':  avg - (1.5 * std_dev) if std_dev else 50,
        'C':  avg - (2.0 * std_dev) if std_dev else 40,
        'P':  35,  # Absolute minimum pass
    }

    updated_results = []
    for result in results:
        percentage = float(result.percentage)

        # Determine grade
        if percentage >= thresholds['O']:
            grade, points = 'O', Decimal('10.00')
        elif percentage >= thresholds['A+']:
            grade, points = 'A+', Decimal('9.00')
        elif percentage >= thresholds['A']:
            grade, points = 'A', Decimal('8.00')
        elif percentage >= thresholds['B+']:
            grade, points = 'B+', Decimal('7.00')
        elif percentage >= thresholds['B']:
            grade, points = 'B', Decimal('6.00')
        elif percentage >= thresholds['C']:
            grade, points = 'C', Decimal('5.00')
        elif percentage >= thresholds['P']:
            grade, points = 'P', Decimal('4.00')
        else:
            grade, points = 'F', Decimal('0.00')

        result.grade = grade
        result.grade_points = points
        result.save(update_fields=['grade', 'grade_points'])
        updated_results.append(result)

    return {
        'results': updated_results,
        'stats': {
            'average': round(avg, 2),
            'std_dev': round(std_dev, 2) if std_dev else 0,
            'highest': round(float(stats['max_marks'] or 0), 2),
            'lowest': round(float(stats['min_marks'] or 0), 2),
            'total_students': count,
            'thresholds': {k: round(v, 2) for k, v in thresholds.items()}
        }
    }


def calculate_sgpa(student, semester, year):
    """
    Calculate SGPA for a student in a specific semester.
    SGPA = Sigma(Credits x Grade Points) / Sigma(Credits)
    """
    from .models import StudentResult

    results = StudentResult.objects.filter(
        student=student,
        semester=semester,
        year=year
    ).select_related('subject')

    if not results.exists():
        return Decimal('0.00'), []

    total_credits = Decimal('0.00')
    total_weighted_points = Decimal('0.00')
    subject_details = []

    for result in results:
        credits = Decimal(str(result.subject.credits))
        points = result.grade_points

        total_credits += credits
        total_weighted_points += credits * points

        subject_details.append({
            'subject': result.subject,
            'credits': credits,
            'marks': result.marks_obtained,
            'percentage': result.percentage,
            'grade': result.grade,
            'grade_points': points,
            'weighted_points': credits * points
        })

    sgpa = (total_weighted_points / total_credits).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    ) if total_credits > 0 else Decimal('0.00')

    return sgpa, {
        'total_credits': total_credits,
        'total_weighted_points': total_weighted_points,
        'subjects': subject_details
    }


def calculate_cgpa(student, up_to_semester=None, up_to_year=None):
    """
    Calculate CGPA up to a specific semester.
    CGPA = Sigma(SGPA x Credits for that semester) / Sigma(Total Credits)
    """
    from .models import SemesterGradeSheet

    sheets = SemesterGradeSheet.objects.filter(
        student=student,
        is_published=True
    )

    if up_to_semester:
        semester_order = ['1st Semester', '2nd Semester', '3rd Semester', 
                          '4th Semester', '5th Semester', '6th Semester',
                          '7th Semester', '8th Semester']
        up_to_index = semester_order.index(up_to_semester) if up_to_semester in semester_order else 999
        sheets = [s for s in sheets if semester_order.index(s.semester) <= up_to_index]

    if not sheets:
        return Decimal('0.00')

    total_credits = Decimal('0.00')
    total_weighted_sgpa = Decimal('0.00')

    for sheet in sheets:
        credits = sheet.total_credits
        total_credits += credits
        total_weighted_sgpa += credits * sheet.sgpa

    cgpa = (total_weighted_sgpa / total_credits).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    ) if total_credits > 0 else Decimal('0.00')

    return cgpa


def generate_semester_grade_sheet(student, semester, year, published_by=None):
    """
    Generate or update a semester grade sheet for a student.
    """
    sgpa, details = calculate_sgpa(student, semester, year)
    cgpa = calculate_cgpa(student, up_to_semester=semester)

    sheet, created = SemesterGradeSheet.objects.update_or_create(
        student=student,
        semester=semester,
        year=year,
        defaults={
            'total_credits': details['total_credits'],
            'total_grade_points': details['total_weighted_points'],
            'sgpa': sgpa,
            'cgpa': cgpa,
        }
    )

    if published_by:
        sheet.is_published = True
        sheet.published_by = published_by
        from django.utils import timezone
        sheet.published_at = timezone.now()
        sheet.save()

    return sheet