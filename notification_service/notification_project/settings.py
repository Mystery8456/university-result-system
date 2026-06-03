import os
SECRET_KEY = 'dummy'
DEBUG = False
ALLOWED_HOSTS = ["*"]
INSTALLED_APPS = ['rest_framework', 'notify']
ROOT_URLCONF = 'notification_project.urls'
WSGI_APPLICATION = 'notification_project.wsgi.application'
DATABASES = {}
