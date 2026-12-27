"""
URL configuration for Std_management project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # path('admin/',admin.site.urls),
    path(settings.ADMIN_URL + '', admin.site.urls),
    path('',include('StudentManage_app.urls')),
    path('results/', include('Student_Results.urls')),
    path('portal/', include('Student_Portal.urls')),
    # path('accounts/', include('django.contrib.auth.urls')),  # Login/logout
    
]

# project/urls.py
handler404 = 'StudentManage_app.views.custom_404'
handler403 = 'StudentManage_app.views.custom_403'

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )