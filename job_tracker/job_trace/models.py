from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class Job(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField()
    company = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    district = models.CharField(max_length=100, blank=True, default='')
    posted_date = models.DateTimeField(auto_now_add=True)
    phone_number = models.CharField(max_length=11, blank=True, null=True)
    email = models.EmailField(max_length=254, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='jobs', null=True, blank=True)

    def __str__(self):
        return f"{self.title} - {self.company}"


class UserProfile(models.Model):
    ROLE_EMPLOYER = 'employer'
    ROLE_JOB_SEEKER = 'job_seeker'
    ROLE_CHOICES = [
        (ROLE_EMPLOYER, 'Çalışan Arıyorum'),
        (ROLE_JOB_SEEKER, 'İş Arıyorum'),
    ]

    EDUCATION_CHOICES = [
        ('Lise', 'Lise'),
        ('Ön Lisans', 'Ön Lisans'),
        ('Lisans', 'Lisans'),
        ('Yüksek Lisans', 'Yüksek Lisans'),
        ('Doktora', 'Doktora'),
    ]

    COMPANY_SIZE_CHOICES = [
        ('1-10', '1-10 çalışan'),
        ('11-50', '11-50 çalışan'),
        ('51-200', '51-200 çalışan'),
        ('201-500', '201-500 çalışan'),
        ('500+', '500+ çalışan'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_JOB_SEEKER)
    phone = models.CharField(max_length=15, blank=True)
    title = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)

    # İş Arayan (Kişisel / Özgeçmiş) alanları
    school = models.CharField(max_length=150, blank=True)
    department = models.CharField(max_length=150, blank=True)
    education_level = models.CharField(max_length=30, choices=EDUCATION_CHOICES, blank=True)
    graduation_year = models.PositiveIntegerField(null=True, blank=True)

    skills = models.TextField(blank=True)
    experience_years = models.PositiveIntegerField(null=True, blank=True)
    previous_companies = models.TextField(blank=True)

    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)

    # Çalışan Arayan (Şirket) alanları
    company_name = models.CharField(max_length=150, blank=True)
    sector = models.CharField(max_length=120, blank=True)
    company_size = models.CharField(max_length=30, choices=COMPANY_SIZE_CHOICES, blank=True)
    founded_year = models.PositiveIntegerField(null=True, blank=True)
    website_url = models.URLField(blank=True)
    address = models.TextField(blank=True)

    @property
    def is_employer(self):
        return self.role == self.ROLE_EMPLOYER

    @property
    def is_job_seeker(self):
        return self.role == self.ROLE_JOB_SEEKER

    def __str__(self):
        return f"{self.user.username} Profili ({self.get_role_display()})"


class JobApplication(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_REVIEWED = 'reviewed'
    STATUS_ACCEPTED = 'accepted'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Değerlendiriliyor'),
        (STATUS_REVIEWED, 'İncelendi'),
        (STATUS_ACCEPTED, 'Olumlu'),
        (STATUS_REJECTED, 'Olumsuz'),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    cover_letter = models.TextField()
    skills = models.TextField(blank=True)
    experience_summary = models.TextField(blank=True)
    linkedin_url = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    applicant_has_unread = models.BooleanField(default=False)
    employer_has_unread = models.BooleanField(default=False)
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['job', 'applicant'], name='unique_job_application'),
        ]
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.applicant.username} -> {self.job.title} ({self.get_status_display()})"


class ApplicationMessage(models.Model):
    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='application_messages',
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.username}: {self.body[:40]}"