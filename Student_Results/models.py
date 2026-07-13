# from django.db import models
# from django.utils import timezone
# from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
# from StudentManage_app.models import Student, Subject, Teacher

# class ExamType(models.Model):
#     name = models.CharField(max_length=50)
#     code = models.CharField(max_length=20, unique=True)
#     weightage = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    
#     class Meta:
#         ordering = ['name']
    
#     def __str__(self):
#         return f"{self.name} ({self.weightage}%)"
    
    
    


# class StudentResult(models.Model):
#     student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='student_results')
#     subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='subject_results')
#     exam_type = models.ForeignKey(ExamType, on_delete=models.CASCADE, related_name='exam_results')
#     marks_obtained = models.DecimalField(max_digits=5, decimal_places=2,null=True, blank=True, default=Decimal('0.00'))
#     max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('100.00'))
#     percentage = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00')) 
#     grade = models.CharField(max_length=5, blank=True, null=True)
#     grade_points = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))  
#     exam_date = models.DateField(null=True, blank=True)
#     semester = models.CharField(max_length=20, choices=Subject.SEMESTER_CHOICES, null=True, blank=True)
#     year = models.CharField(max_length=20, choices=Subject.YEAR_CHOICES, null=True, blank=True)
#     created_by = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         unique_together = ['student', 'subject', 'exam_type']
#         ordering = ['-exam_date', 'subject__subject_name']
    
   
#     def save(self, *args, **kwargs):
#         from decimal import Decimal, ROUND_HALF_UP
        
#         # Ensure marks_obtained is valid
#         if self.marks_obtained is None or self.marks_obtained == '':
#             self.marks_obtained = Decimal('0.00')
        
#         # Ensure max_marks is valid
#         # if self.max_marks is None or self.max_marks == '' or self.max_marks == 0:
#         #     self.max_marks = Decimal('30.00')
        
#         # Calculate percentage and ROUND to 2 decimal places
#         try:
#             raw_pct = (Decimal(str(self.marks_obtained)) / Decimal(str(self.max_marks))) * 100
#             # Round to 2 decimal places to avoid float precision issues
#             self.percentage = raw_pct.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
#         except (InvalidOperation, ZeroDivisionError):
#             self.percentage = Decimal('0.00')
        
#         # Ensure grade_points is valid
#         if self.grade_points is None or self.grade_points == '':
#             self.grade_points = Decimal('0.00')
        
#         # Ensure grade is valid
#         if not self.grade:
#             self.grade = 'F'
        
#         super().save(*args, **kwargs)   



# class SemesterGradeSheet(models.Model):
#     student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='semester_sheets')
#     semester = models.CharField(max_length=20, choices=Subject.SEMESTER_CHOICES)
#     year = models.CharField(max_length=20, choices=Subject.YEAR_CHOICES)
#     total_credits = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
#     total_grade_points = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
#     sgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0.00)
#     cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0.00)
#     is_published = models.BooleanField(default=False)
#     published_at = models.DateTimeField(null=True, blank=True)
#     published_by = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         unique_together = ['student', 'semester', 'year']
#         ordering = ['-year', '-semester']

from django.db import models
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from StudentManage_app.models import Student, Subject, Teacher


class ExamType(models.Model):
    """Exam types with their weightage in total marks (out of 100)"""
    name = models.CharField(max_length=50)
    code = models.CharField(max_length=20, unique=True)
    raw_max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=100.00,
        help_text="Maximum marks for this exam type (e.g., 60 for End Sem)")
    weightage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00,
        help_text="Weightage contribution to total 100 (e.g., 60 for End Sem)")
    order = models.PositiveIntegerField(default=0, help_text="Display order")
    
    class Meta:
        ordering = ['order', 'name']
    
    def __str__(self):
        return f"{self.name} (Raw: {self.raw_max_marks}, Weight: {self.weightage})"


class StudentResult(models.Model):
    """
    Stores marks for a student in a subject for a specific exam type.
    Raw marks are converted to weighted marks automatically.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='student_results')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='subject_results')
    exam_type = models.ForeignKey(ExamType, on_delete=models.CASCADE, related_name='exam_results')
    
    # Raw marks entered by teacher
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, default=Decimal('0.00'))
    raw_max_marks = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('100.00'))
    
    # Weighted marks (auto-calculated)
    weighted_marks = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'),
        help_text="Marks after applying weightage")
    weighted_max = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('100.00'),
        help_text="Maximum weighted marks for this exam type")
    
    # Percentage based on raw marks
    percentage = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    
    # Grade and grade points (auto-calculated)
    grade = models.CharField(max_length=5, blank=True, null=True)
    grade_points = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    
    # Metadata
    exam_date = models.DateField(null=True, blank=True)
    semester = models.CharField(max_length=20, choices=Subject.SEMESTER_CHOICES, null=True, blank=True)
    year = models.CharField(max_length=20, choices=Subject.YEAR_CHOICES, null=True, blank=True)
    is_absent = models.BooleanField(default=False, help_text="Mark if student was absent")
    created_by = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'subject', 'exam_type']
        ordering = ['subject__subject_name', 'exam_type__order', '-created_at']
    
    def calculate_weighted_marks(self):
        """Convert raw marks to weighted marks based on exam type weightage"""
        if self.is_absent or self.marks_obtained is None:
            return Decimal('0.00')
        
        try:
            raw_max = Decimal(str(self.raw_max_marks))
            weightage = Decimal(str(self.exam_type.weightage))
            
            if raw_max > 0:
                weighted = (Decimal(str(self.marks_obtained)) / raw_max) * weightage
                return weighted.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except (InvalidOperation, ZeroDivisionError):
            pass
        return Decimal('0.00')
    
    def calculate_percentage(self):
        """Calculate percentage based on raw marks"""
        if self.is_absent or self.marks_obtained is None:
            return Decimal('0.00')
        
        try:
            raw_max = Decimal(str(self.raw_max_marks))
            if raw_max > 0:
                pct = (Decimal(str(self.marks_obtained)) / raw_max) * 100
                return pct.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except (InvalidOperation, ZeroDivisionError):
            pass
        return Decimal('0.00')
    
    def save(self, *args, **kwargs):
        if self.raw_max_marks is None or self.raw_max_marks == 0:
            self.raw_max_marks = self.exam_type.raw_max_marks if self.exam_type else Decimal('100.00')
        
        if self.exam_type:
            self.weighted_max = self.exam_type.weightage
        
        self.weighted_marks = self.calculate_weighted_marks()
        self.percentage = self.calculate_percentage()
        
        if self.is_absent:
            self.marks_obtained = Decimal('0.00')
            self.weighted_marks = Decimal('0.00')
            self.percentage = Decimal('0.00')
        
        super().save(*args, **kwargs)


class SubjectTotalMarks(models.Model):
    """
    Aggregated total marks for a student in a subject across all exam types.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='subject_totals')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='student_totals')
    semester = models.CharField(max_length=20, choices=Subject.SEMESTER_CHOICES)
    year = models.CharField(max_length=20, choices=Subject.YEAR_CHOICES)
    
    total_weighted_marks = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    total_max_marks = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('100.00'))
    overall_percentage = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    
    grade = models.CharField(max_length=5, blank=True, null=True)
    grade_points = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    
    exams_entered = models.PositiveIntegerField(default=0)
    total_exams = models.PositiveIntegerField(default=4)
    is_complete = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'subject', 'semester', 'year']
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.student.name} - {self.subject.subject_name}: {self.total_weighted_marks}/{self.total_max_marks}"


class SemesterGradeSheet(models.Model):
    """Semester-wise grade sheet with SGPA and CGPA"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='semester_sheets')
    semester = models.CharField(max_length=20, choices=Subject.SEMESTER_CHOICES)
    year = models.CharField(max_length=20, choices=Subject.YEAR_CHOICES)
    
    total_credits = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    total_grade_points = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    
    sgpa = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'semester', 'year']
        ordering = ['-year', '-semester']
    
    def __str__(self):
        return f"{self.student.name} - {self.semester} {self.year}: SGPA={self.sgpa}, CGPA={self.cgpa}"