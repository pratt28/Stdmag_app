# import logging
# from django.conf import settings
# from django.core.mail import send_mail
# from django.template.loader import render_to_string
# from django.utils.html import strip_tags
# from .models import AlertLog

# logger = logging.getLogger(__name__)
# class AttendanceAlertService:
    
#     def send_alert(self, student, stats, subject_obj=None):  # <-- Renamed parameter
#         """Send email alert to student."""
        
#         if not student.email:
#             return {'success': False, 'message': f'{student.name} has no email'}
        
#         try:
#             email_subject = "Attendance Alert - Below Required Threshold"  # <-- Different name!
            
#             # Create email content
#             html = render_to_string('StudentManage_app/alerts/email_alert.html', {
#                 'student': student,
#                 'stats': stats,
#                 'subject': subject_obj,  # <-- Pass the Subject object, not the string
#             })
#             plain = strip_tags(html)
            
#             # SEND THE EMAIL
#             send_mail(
#                 subject=email_subject,  # <-- Use the string here
#                 message=plain,
#                 from_email=settings.DEFAULT_FROM_EMAIL,
#                 recipient_list=[student.email],
#                 html_message=html,
#                 fail_silently=False,
#             )
            
#             # Save to database
#             AlertLog.objects.create(
#                 student=student,
#                 status='sent',
#                 subject=email_subject,  # <-- Use the string here too
#                 message=plain[:500]
#             )
            
#             return {'success': True, 'message': f'Email sent to {student.email}'}
            
#         except Exception as e:
#             AlertLog.objects.create(
#                 student=student,
#                 status='failed',
#                 subject='Attendance Alert',
#                 error_message=str(e)[:500]
#             )
#             return {'success': False, 'message': str(e)}


import logging
import os
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from .models import AlertLog

logger = logging.getLogger(__name__)

class AttendanceAlertService:
    
    def send_alert(self, student, stats, subject_obj=None):
        """Send email alert to student."""
        
        if not student.email:
            return {'success': False, 'message': f'{student.name} has no email'}
        
        email_subject = "Attendance Alert - Below Required Threshold"
        
        try:
            # Create email content (unchanged)
            html = render_to_string('StudentManage_app/alerts/email_alert.html', {
                'student': student,
                'stats': stats,
                'subject': subject_obj,
            })
            plain = strip_tags(html)
            
            # SEND VIA SENDGRID API (no SMTP ports involved)
            message = Mail(
                from_email=os.environ.get('DEFAULT_FROM_EMAIL'),
                to_emails=student.email,
                subject=email_subject,
                plain_text_content=plain,
                html_content=html,
            )
            sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
            sg.send(message)
            
            # Save to database
            AlertLog.objects.create(
                student=student,
                status='sent',
                subject=email_subject,
                message=plain[:500]
            )
            
            return {'success': True, 'message': f'Email sent to {student.email}'}
            
        except Exception as e:
            AlertLog.objects.create(
                student=student,
                status='failed',
                subject='Attendance Alert',
                error_message=str(e)[:500]
            )
            return {'success': False, 'message': str(e)}