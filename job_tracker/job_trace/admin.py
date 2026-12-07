from django.contrib import admin
from .models import ApplicationMessage, Job, JobApplication, UserProfile


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'location', 'is_active', 'posted_date')
    list_filter = ('is_active', 'posted_date')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'title', 'location', 'school')
    list_filter = ('role',)


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'applicant', 'full_name', 'status', 'applied_at')
    list_filter = ('status', 'applied_at')


@admin.register(ApplicationMessage)
class ApplicationMessageAdmin(admin.ModelAdmin):
    list_display = ('application', 'sender', 'created_at')