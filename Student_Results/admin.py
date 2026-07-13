# from django.contrib import admin
# from .models import ExamType, StudentResult, SemesterGradeSheet

# @admin.register(ExamType)
# class ExamTypeAdmin(admin.ModelAdmin):
#     list_display = ['name', 'code', 'weightage']
#     search_fields = ['name', 'code']
#     ordering = ['name']

# @admin.register(StudentResult)
# class StudentResultAdmin(admin.ModelAdmin):
#     list_display = ['student', 'subject', 'exam_type', 'marks_obtained', 'max_marks', 'percentage', 'grade', 'grade_points', 'semester', 'year']
#     list_filter = ['grade', 'semester', 'year', 'exam_type', 'subject__department']
#     search_fields = ['student__name', 'student__roll_no', 'subject__subject_name']
#     ordering = ['-created_at']

# @admin.register(SemesterGradeSheet)
# class SemesterGradeSheetAdmin(admin.ModelAdmin):
#     list_display = ['student', 'semester', 'year', 'sgpa', 'cgpa', 'total_credits', 'is_published']
#     list_filter = ['is_published', 'semester', 'year']
#     search_fields = ['student__name', 'student__roll_no']
#     ordering = ['-year', '-semester']



from django.contrib import admin
from .models import ExamType, StudentResult, SubjectTotalMarks, SemesterGradeSheet


@admin.register(ExamType)
class ExamTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'raw_max_marks', 'weightage', 'order']
    list_editable = ['raw_max_marks', 'weightage', 'order']
    search_fields = ['name', 'code']
    ordering = ['order']


@admin.register(StudentResult)
class StudentResultAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'subject', 'exam_type', 'marks_obtained',
        'raw_max_marks', 'weighted_marks', 'weighted_max',
        'percentage', 'grade', 'grade_points', 'semester', 'year'
    ]
    list_filter = ['semester', 'year', 'grade', 'exam_type', 'subject__department']
    search_fields = ['student__name', 'student__roll_no', 'subject__subject_name']
    readonly_fields = ['weighted_marks', 'weighted_max', 'percentage', 'grade', 'grade_points', 'created_at', 'updated_at']


@admin.register(SubjectTotalMarks)
class SubjectTotalMarksAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'subject', 'total_weighted_marks',
        'total_max_marks', 'overall_percentage', 'grade',
        'grade_points', 'exams_entered', 'is_complete'
    ]
    list_filter = ['semester', 'year', 'grade', 'is_complete']
    search_fields = ['student__name', 'student__roll_no', 'subject__subject_name']
    readonly_fields = ['total_weighted_marks', 'total_max_marks', 'overall_percentage', 'grade', 'grade_points']


@admin.register(SemesterGradeSheet)
class SemesterGradeSheetAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'semester', 'year', 'sgpa', 'cgpa',
        'total_credits', 'is_published', 'published_at'
    ]
    list_filter = ['semester', 'year', 'is_published']
    search_fields = ['student__name', 'student__roll_no']
    readonly_fields = ['sgpa', 'cgpa', 'total_credits', 'total_grade_points', 'created_at', 'updated_at']
