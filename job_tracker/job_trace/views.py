import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.decorators.http import require_POST

from .forms import (
    ApplicationMessageForm,
    EmployerProfileForm,
    JobApplicationForm,
    JobForm,
    SignupForm,
    UserProfileForm,
)
from .models import ApplicationMessage, Job, JobApplication, UserProfile


def _tr_fold(text):
    return (text or '').replace('İ', 'i').replace('I', 'ı').lower()


def _safe_redirect_url(request, candidate_url, fallback_url):
    if candidate_url and url_has_allowed_host_and_scheme(
        candidate_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate_url
    return fallback_url


def _build_experience_summary(profil):
    parts = []
    if profil.title:
        parts.append(profil.title)
    if profil.experience_years is not None:
        parts.append(f"{profil.experience_years} yıl deneyim")
    if profil.previous_companies:
        parts.append(profil.previous_companies.strip())
    return "\n".join(parts)


def base(request):
    q = request.GET.get('q', '').strip()
    location = request.GET.get('location', '').strip()
    sort = request.GET.get('sort', '-posted_date')

    order_field = 'posted_date' if sort == 'posted_date' else '-posted_date'
    active_jobs = Job.objects.filter(is_active=True).order_by(order_field)

    if q or location:
        ilanlar_list = list(active_jobs)
        if q:
            q_folded = _tr_fold(q)
            ilanlar_list = [
                ilan for ilan in ilanlar_list
                if q_folded in _tr_fold(ilan.title)
                or q_folded in _tr_fold(ilan.company)
                or q_folded in _tr_fold(ilan.description)
            ]
        if location:
            loc_normalized = re.sub(r'[/,]+', ' ', _tr_fold(location))
            loc_tokens = [tok for tok in loc_normalized.split() if tok]
            ilanlar_list = [
                ilan for ilan in ilanlar_list
                if all(
                    tok in f"{_tr_fold(ilan.location)} {_tr_fold(ilan.district)}"
                    for tok in loc_tokens
                )
            ]
        paginator = Paginator(ilanlar_list, 12)
    else:
        paginator = Paginator(active_jobs, 12)

    page_obj = paginator.get_page(request.GET.get('page'))

    locations = (
        active_jobs.exclude(location='')
        .values_list('location', flat=True)
        .distinct()
        .order_by('location')
    )
    districts = (
        active_jobs.exclude(district='')
        .values_list('district', flat=True)
        .distinct()
        .order_by('district')
    )
    location_combos = sorted({
        f"{loc} {dist}".strip()
        for loc, dist in active_jobs.exclude(location='').exclude(district='').values_list('location', 'district')
    })

    applied_job_ids = set()
    if request.user.is_authenticated:
        applied_job_ids = set(
            request.user.applications.values_list('job_id', flat=True)
        )

    return render(request, 'base.html', {
        'ilanlar': page_obj.object_list,
        'page_obj': page_obj,
        'total_count': paginator.count,
        'current_sort': 'posted_date' if sort == 'posted_date' else '-posted_date',
        'locations': locations,
        'districts': districts,
        'location_combos': location_combos,
        'applied_job_ids': applied_job_ids,
    })


def profile(request):
    if not request.user.is_authenticated:
        return render(request, 'profile.html')

    profil, _ = UserProfile.objects.get_or_create(user=request.user)
    if profil.is_employer and request.GET.get('tab') == 'ilanlarim':
        return redirect('ilanlarim')

    ilanlarim_count = request.user.jobs.count() if profil.is_employer else 0
    basvurularim = (
        list(request.user.applications.select_related('job').prefetch_related('messages__sender').order_by('-applied_at'))
        if profil.is_job_seeker
        else []
    )
    unread_application_ids = {b.pk for b in basvurularim if b.applicant_has_unread}

    requested_tab = request.GET.get('tab', '')
    if profil.is_job_seeker and requested_tab == 'basvurularim':
        active_tab = 'basvurularim'
    else:
        active_tab = 'bilgiler'

    if request.method == 'POST':
        if profil.is_employer:
            form = EmployerProfileForm(request.POST, instance=profil)
            if form.is_valid():
                request.user.email = form.cleaned_data['email']
                request.user.save(update_fields=['email'])
                form.save()
                messages.success(request, 'Şirket bilgileriniz güncellendi.')
                return redirect('profile')
        else:
            form = UserProfileForm(request.POST, instance=profil)
            if form.is_valid():
                request.user.first_name = form.cleaned_data['first_name']
                request.user.last_name = form.cleaned_data['last_name']
                request.user.email = form.cleaned_data['email']
                request.user.save()
                form.save()
                messages.success(request, 'Profil bilgileriniz güncellendi.')
                return redirect('profile')
    else:
        if profil.is_employer:
            form = EmployerProfileForm(
                instance=profil,
                initial={
                    'company_name': profil.company_name,
                    'email': request.user.email,
                },
            )
        else:
            form = UserProfileForm(
                instance=profil,
                initial={
                    'first_name': request.user.first_name,
                    'last_name': request.user.last_name,
                    'email': request.user.email,
                },
            )

    response = render(request, 'profile.html', {
        'profil': profil,
        'ilanlarim_count': ilanlarim_count,
        'basvurularim': basvurularim,
        'unread_application_ids': unread_application_ids,
        'active_tab': active_tab,
        'form': form,
    })
    if profil.is_job_seeker and active_tab == 'basvurularim' and unread_application_ids:
        JobApplication.objects.filter(pk__in=unread_application_ids).update(applicant_has_unread=False)
    return response


@login_required
def ilanlarim(request):
    profil, _ = UserProfile.objects.get_or_create(user=request.user)
    if not profil.is_employer:
        messages.error(request, 'Bu sayfa yalnızca "Çalışan Arıyorum" hesapları içindir.')
        return redirect('base')

    ilanlar = list(
        request.user.jobs.prefetch_related('applications__applicant', 'applications__messages__sender')
        .order_by('-posted_date')
    )
    unread_employer_app_ids = set()
    total_applications = 0
    for ilan in ilanlar:
        apps = list(ilan.applications.all())
        total_applications += len(apps)
        unread_for_job = [a.pk for a in apps if a.employer_has_unread]
        ilan.unread_count = len(unread_for_job)
        unread_employer_app_ids.update(unread_for_job)

    open_job_id = None
    raw_open_job = request.GET.get('open_job', '')
    if raw_open_job.isdigit():
        open_job_id = int(raw_open_job)

    response = render(request, 'ilanlarim.html', {
        'profil': profil,
        'ilanlar': ilanlar,
        'active_jobs_count': sum(1 for ilan in ilanlar if ilan.is_active),
        'total_applications': total_applications,
        'unread_count': len(unread_employer_app_ids),
        'unread_employer_app_ids': unread_employer_app_ids,
        'open_job_id': open_job_id,
    })
    if unread_employer_app_ids:
        JobApplication.objects.filter(pk__in=unread_employer_app_ids).update(employer_has_unread=False)
    return response


def job_detail(request, pk):
    ilan = get_object_or_404(Job, pk=pk)
    user_application = None
    applications = None
    unread_employer_app_ids = set()

    if request.user.is_authenticated:
        user_application = (
            JobApplication.objects.filter(job=ilan, applicant=request.user)
            .prefetch_related('messages__sender')
            .first()
        )
        if request.user == ilan.author:
            applications = list(
                ilan.applications.select_related('applicant')
                .prefetch_related('messages__sender')
                .order_by('-applied_at')
            )
            unread_employer_app_ids = {a.pk for a in applications if a.employer_has_unread}

    response = render(request, 'job_detail.html', {
        'ilan': ilan,
        'user_application': user_application,
        'applications': applications,
        'unread_employer_app_ids': unread_employer_app_ids,
    })
    if request.user.is_authenticated and request.user == ilan.author and unread_employer_app_ids:
        JobApplication.objects.filter(pk__in=unread_employer_app_ids).update(employer_has_unread=False)
    return response


@login_required
def ilan_ver(request):
    profil, _ = UserProfile.objects.get_or_create(user=request.user)
    if not profil.is_employer:
        messages.error(request, 'İlan verebilmek için "Çalışan Arıyorum" hesabına sahip olmalısınız.')
        return redirect('base')

    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.author = request.user
            job.save()
            messages.success(request, 'İlanınız başarıyla yayınlandı.')
            return redirect('ilanlarim')
    else:
        form = JobForm(initial={
            'company': profil.company_name,
            'location': profil.location,
            'phone_number': profil.phone,
            'email': request.user.email,
        })
    return render(request, 'ilan_ver.html', {'form': form})


@login_required
def ilan_basvur(request, pk):
    ilan = get_object_or_404(Job, pk=pk)
    profil, _ = UserProfile.objects.get_or_create(user=request.user)

    if not profil.is_job_seeker:
        messages.error(request, 'İlanlara başvurabilmek için "İş Arıyorum" hesabına sahip olmalısınız.')
        return redirect('job_detail', pk=ilan.pk)

    if not ilan.is_active:
        messages.error(request, 'Bu ilan yayından kaldırıldığı için başvuru yapılamaz.')
        return redirect('job_detail', pk=ilan.pk)

    if ilan.author == request.user:
        messages.error(request, 'Kendi ilanınıza başvuramazsınız.')
        return redirect('job_detail', pk=ilan.pk)

    existing_application = JobApplication.objects.filter(job=ilan, applicant=request.user).first()
    if existing_application:
        messages.info(request, 'Bu ilana zaten başvurdunuz.')
        return redirect(f"{reverse('profile')}?tab=basvurularim")

    if request.method == 'POST':
        form = JobApplicationForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.job = ilan
            application.applicant = request.user
            application.employer_has_unread = True
            application.save()
            messages.success(request, f'"{ilan.title}" ilanına başvurunuz başarıyla gönderildi.')
            return redirect(f"{reverse('profile')}?tab=basvurularim")
    else:
        form = JobApplicationForm(initial={
            'full_name': request.user.get_full_name().strip() or request.user.username,
            'email': request.user.email,
            'phone': re.sub(r'\D', '', profil.phone or '')[:11],
            'skills': profil.skills,
            'experience_summary': _build_experience_summary(profil),
            'linkedin_url': profil.linkedin_url,
        })

    return render(request, 'ilan_basvur.html', {
        'ilan': ilan,
        'form': form,
    })


@login_required
@require_POST
def basvuru_iptal(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    if application.applicant != request.user:
        return HttpResponseForbidden("Bu başvuruyu iptal etme yetkiniz yok.")
    application.delete()
    messages.success(request, 'Başvurunuz geri çekildi.')
    return redirect(f"{reverse('profile')}?tab=basvurularim")


@login_required
@require_POST
def basvuru_durum_guncelle(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    if application.job.author != request.user:
        return HttpResponseForbidden("Bu başvurunun durumunu güncelleme yetkiniz yok.")
    new_status = request.POST.get('status', '')
    valid_statuses = {choice[0] for choice in JobApplication.STATUS_CHOICES}
    if new_status in valid_statuses:
        if new_status != application.status:
            application.status = new_status
            application.applicant_has_unread = True
            application.employer_has_unread = False
            application.save(update_fields=['status', 'applicant_has_unread', 'employer_has_unread'])
        elif application.employer_has_unread:
            application.employer_has_unread = False
            application.save(update_fields=['employer_has_unread'])
        messages.success(request, 'Başvuru durumu güncellendi.')
    else:
        messages.error(request, 'Geçersiz başvuru durumu.')
    default_next = f"{reverse('ilanlarim')}?open_job={application.job.pk}"
    next_url = _safe_redirect_url(request, request.POST.get('next'), default_next)
    return redirect(next_url)


@login_required
@require_POST
def basvuru_mesaj_gonder(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    is_employer_owner = request.user == application.job.author
    is_applicant = request.user == application.applicant
    if not (is_employer_owner or is_applicant):
        return HttpResponseForbidden("Bu başvuruya mesaj gönderme yetkiniz yok.")

    form = ApplicationMessageForm(request.POST)
    if form.is_valid():
        ApplicationMessage.objects.create(
            application=application,
            sender=request.user,
            body=form.cleaned_data['body'],
        )
        if is_employer_owner:
            application.applicant_has_unread = True
            application.employer_has_unread = False
            application.save(update_fields=['applicant_has_unread', 'employer_has_unread'])
        else:
            application.employer_has_unread = True
            application.applicant_has_unread = False
            application.save(update_fields=['employer_has_unread', 'applicant_has_unread'])
        messages.success(request, 'Mesajınız gönderildi.')
    else:
        messages.error(request, 'Mesaj boş bırakılamaz.')

    default_next = (
        f"{reverse('ilanlarim')}?open_job={application.job.pk}"
        if is_employer_owner
        else f"{reverse('profile')}?tab=basvurularim"
    )
    next_url = _safe_redirect_url(request, request.POST.get('next'), default_next)
    return redirect(next_url)


@login_required
@require_POST
def basvurular_okundu(request):
    JobApplication.objects.filter(
        applicant=request.user,
        applicant_has_unread=True,
    ).update(applicant_has_unread=False)
    return JsonResponse({'ok': True})


@login_required
@require_POST
def ilanlar_okundu(request):
    JobApplication.objects.filter(
        job__author=request.user,
        employer_has_unread=True,
    ).update(employer_has_unread=False)
    return JsonResponse({'ok': True})


class SignupView(View):
    def get(self, request):
        form = SignupForm()
        return render(request, 'signup.html', {'form': form})

    def post(self, request):
        form = SignupForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Hesabınız oluşturuldu! Şimdi giriş yapabilirsiniz.')
            return redirect('login')
        return render(request, 'signup.html', {'form': form})


@login_required
def ilan_duzenle(request, pk):
    ilan = get_object_or_404(Job, pk=pk)
    if ilan.author != request.user:
        return HttpResponseForbidden("Bu ilanı düzenleme yetkiniz yok.")
    if request.method == 'POST':
        form = JobForm(request.POST, instance=ilan)
        if form.is_valid():
            form.save()
            messages.success(request, 'İlan güncellendi.')
            return redirect('job_detail', pk=ilan.pk)
    else:
        form = JobForm(instance=ilan)
    return render(request, 'ilan_duzenle.html', {'form': form, 'ilan': ilan})


@login_required
@require_POST
def ilan_durum_degistir(request, pk):
    ilan = get_object_or_404(Job, pk=pk)
    if ilan.author != request.user:
        return HttpResponseForbidden("Bu ilanın yayın durumunu değiştirme yetkiniz yok.")
    ilan.is_active = not ilan.is_active
    ilan.save(update_fields=['is_active'])
    if ilan.is_active:
        messages.success(request, 'İlan yeniden yayına alındı.')
    else:
        messages.info(request, 'İlan yayından kaldırıldı (arşivlendi).')
    next_url = _safe_redirect_url(request, request.POST.get('next'), reverse('ilanlarim'))
    return redirect(next_url)


@login_required
@require_POST
def ilan_sil(request, pk):
    ilan = get_object_or_404(Job, pk=pk)
    if ilan.author != request.user:
        return HttpResponseForbidden("Bu ilanı silme yetkiniz yok.")
    ilan.delete()
    messages.success(request, 'İlan başarıyla silindi.')
    return redirect('ilanlarim')
