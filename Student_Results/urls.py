from django.urls import path
from . import views

urlpatterns = [
    path('', views.result_dashboard, name='result_dashboard'),
    path('exam-types/', views.exam_type_list, name='exam_type_list'),
    path('upload/', views.upload_marks, name='upload_marks'),
    path('enter/', views.enter_marks, name='enter_marks'),
    path('list/', views.result_list_view, name='result_list'),
    path('subject/<int:subject_id>/', views.subject_result_detail, name='subject_result_detail'),
    path('calculate/', views.calculate_semester_grades, name='calculate_semester_grades'),
    path('semester-grades/', views.semester_grade_list, name='semester_grade_list'),
    path('student/<int:student_id>/grade-card/', views.student_grade_card, name='student_grade_card'),
    path('publish/', views.publish_grades, name='publish_grades'),
    path('export/csv/', views.export_results_csv, name='export_results_csv'),
    path('ajax/students/', views.get_students_ajax, name='get_students_ajax'),
    path('my-grade-card/', views.student_grade_card_view, name='student_grade_card_view'),
]