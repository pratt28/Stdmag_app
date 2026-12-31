from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.student_portal_login, name='student_portal_login'),
    path('logout/', views.student_portal_logout, name='student_portal_logout'),
    
    # Dashboard
    path('dashboard/', views.student_portal_dashboard, name='student_portal_dashboard'),
    
    # Profile (from StudentManage_app)
    path('profile/', views.student_portal_profile, name='student_portal_profile'),
    
    # Attendance (from StudentManage_app)
    path('attendance/', views.student_portal_attendance, name='student_portal_attendance'),
    
    # Results (from Student_Results)
    path('results/', views.student_portal_results, name='student_portal_results'),
    path('grade-card/', views.student_portal_grade_card, name='student_portal_grade_card'),
    
    path('checkin/', views.student_portal_checkin, name='student_portal_checkin'),
    path('reset-device/<int:student_id>/', views.reset_student_device, name='reset_student_device'),
]