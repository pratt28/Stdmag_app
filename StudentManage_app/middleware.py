from .models import Teacher
from django.contrib import messages
from django.shortcuts import redirect
class TeacherAuthMiddleware:
    """Simple middleware — just attaches teacher to request, NO redirects"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        teacher_id = request.session.get('teacher_id')
        if teacher_id:
            try:
                request.teacher = Teacher.objects.get(id=teacher_id)
                request.is_teacher = True
            except Teacher.DoesNotExist:
                request.teacher = None
                request.is_teacher = False
                if 'teacher_id' in request.session:
                    del request.session['teacher_id']
        else:
            request.teacher = None
            request.is_teacher = False
        
        # Let the decorator handle access control — NO redirects here
        response = self.get_response(request)
        return response


class DisableCacheMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Disable cache for ALL pages (login, dashboard, everything)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        
        return response
    

# class SecurityHeadersMiddleware:
#     def __init__(self, get_response):
#         self.get_response = get_response

#     def __call__(self, request):
#         response = self.get_response(request)

#         # Block camera/mic/GPS — your site doesn't need them
#         response.headers["Permissions-Policy"] = (
#             "camera=(), microphone=(), geolocation=()"
#         )

#         # XSS protection — only allow content from your site + Cloudinary
#         response.headers["Content-Security-Policy"] = (
#             "default-src 'self'; "
#             "script-src 'self'; "
#             "style-src 'self' 'unsafe-inline'; "
#             "img-src 'self' data: res.cloudinary.com; "
#             "font-src 'self'"
#         )

#         return response

class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Block camera/mic/GPS — your site doesn't need them
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )

        # Allow your site + external CDNs (Tailwind, Google Fonts, jQuery, Chart.js)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com https://code.jquery.com https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.tailwindcss.com; "
            "img-src 'self' data: res.cloudinary.com; "
            "font-src 'self' https://fonts.gstatic.com"
        )

        return response