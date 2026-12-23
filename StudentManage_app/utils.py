import os
import logging
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from .models import AlertLog
  
import hashlib


logger = logging.getLogger(__name__)


class AttendanceAlertService:

    def send_alert(self, student, stats, subject_obj=None):
        """Send email alert to student via SMTP (Brevo)."""

        if not student.email:
            return {'success': False, 'message': f'{student.name} has no email'}

        email_subject = "Attendance Alert - 75%"

        try:
            # Build email content (same template as before)
            html = render_to_string('StudentManage_app/alerts/email_alert.html', {
                'student': student,
                'stats': stats,
                'subject': subject_obj,
            })
            plain = strip_tags(html)

            # SEND VIA SMTP using settings.py (Brevo)
            email = EmailMultiAlternatives(
                subject=email_subject,
                body=plain,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[student.email],
            )
            email.attach_alternative(html, "text/html")
            email.send(fail_silently=False)

            # Save to database
            AlertLog.objects.create(
                student=student,
                status='sent',
                subject=email_subject,
                message=plain[:500]
            )

            return {'success': True, 'message': f'Email sent to {student.email}'}

        except Exception as e:
            logger.exception("Failed to send attendance alert")
            AlertLog.objects.create(
                student=student,
                status='failed',
                subject=email_subject,
                error_message=str(e)[:500]
            )
            return {'success': False, 'message': str(e)}
      
def compute_device_fingerprint(request):
    # Deliberately does NOT include the cookie. Cookies can be cleared;
    # UA + Accept-Language survive incognito/cookie wipes.
    ua = request.META.get('HTTP_USER_AGENT', '')
    al = request.META.get('HTTP_ACCEPT_LANGUAGE', '')
    return hashlib.sha256(f"{ua}|{al}".encode()).hexdigest()