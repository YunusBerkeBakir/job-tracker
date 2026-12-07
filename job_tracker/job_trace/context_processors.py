from .models import JobApplication, UserProfile


def user_profile_context(request):
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
        except UserProfile.DoesNotExist:
            profile = UserProfile.objects.create(user=request.user)
        interaction_count = 0
        employer_interaction_count = 0
        if profile.is_job_seeker:
            interaction_count = JobApplication.objects.filter(
                applicant=request.user,
                applicant_has_unread=True,
            ).count()
        elif profile.is_employer:
            employer_interaction_count = JobApplication.objects.filter(
                job__author=request.user,
                employer_has_unread=True,
            ).count()
        return {
            'user_profile': profile,
            'application_interaction_count': interaction_count,
            'employer_interaction_count': employer_interaction_count,
        }
    return {
        'user_profile': None,
        'application_interaction_count': 0,
        'employer_interaction_count': 0,
    }
