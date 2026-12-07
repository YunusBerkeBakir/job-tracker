from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import ApplicationMessage, Job, JobApplication, UserProfile


class RoleAndApplicationFlowTests(TestCase):
    def setUp(self):
        self.employer = User.objects.create_user(
            username='isveren1',
            password='StrongPassword123!',
            email='isveren@example.com',
        )
        self.employer_profile = UserProfile.objects.create(
            user=self.employer,
            role=UserProfile.ROLE_EMPLOYER,
        )

        self.seeker = User.objects.create_user(
            username='isarayan1',
            password='StrongPassword123!',
            first_name='Ali',
            last_name='Yılmaz',
            email='ali@example.com',
        )
        self.seeker_profile = UserProfile.objects.create(
            user=self.seeker,
            role=UserProfile.ROLE_JOB_SEEKER,
            phone='05551112233',
            skills='Python, Django',
            title='Backend Geliştirici',
            experience_years=2,
        )

        self.job = Job.objects.create(
            title='Python Geliştirici',
            description='Django ile web uygulamaları geliştirecek ekip arkadaşı arıyoruz.',
            company='Acme Teknoloji',
            location='İstanbul',
            district='Kadıköy',
            phone_number='05559998877',
            email='ik@acme.com',
            author=self.employer,
        )

    def test_signup_requires_role_and_creates_profile(self):
        # Rol seçilmeden kayıt olunamaz
        resp_invalid = self.client.post(reverse('signup'), {
            'username': 'yenikullanici',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertEqual(resp_invalid.status_code, 200)
        self.assertFalse(User.objects.filter(username='yenikullanici').exists())

        # Çalışan Arıyorum kaydı
        resp_emp = self.client.post(reverse('signup'), {
            'username': 'yeni_isveren',
            'role': UserProfile.ROLE_EMPLOYER,
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertRedirects(resp_emp, reverse('login'))
        new_emp = User.objects.get(username='yeni_isveren')
        self.assertEqual(new_emp.profile.role, UserProfile.ROLE_EMPLOYER)

        # İş Arıyorum kaydı
        resp_seek = self.client.post(reverse('signup'), {
            'username': 'yeni_arayan',
            'role': UserProfile.ROLE_JOB_SEEKER,
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertRedirects(resp_seek, reverse('login'))
        new_seek = User.objects.get(username='yeni_arayan')
        self.assertEqual(new_seek.profile.role, UserProfile.ROLE_JOB_SEEKER)

    def test_employer_can_post_job_and_sees_ilanlarim(self):
        self.client.force_login(self.employer)

        resp = self.client.post(reverse('ilan_ver'), {
            'title': 'Frontend Geliştirici',
            'description': 'Modern web arayüzleri geliştirme.',
            'company': 'Acme Teknoloji',
            'location': 'Ankara',
            'district': 'Çankaya',
            'phone_number': '05552223344',
            'email': 'hr@acme.com',
        })
        self.assertRedirects(resp, reverse('ilanlarim'))
        self.assertTrue(Job.objects.filter(title='Frontend Geliştirici', author=self.employer).exists())

        ilanlarim_resp = self.client.get(reverse('ilanlarim'))
        self.assertContains(ilanlarim_resp, 'İlanlarım')
        self.assertContains(ilanlarim_resp, 'Frontend Geliştirici')
        self.assertNotContains(ilanlarim_resp, 'id="basvurularim-tab"')

        home_resp = self.client.get(reverse('base'))
        self.assertNotContains(home_resp, 'Yeni İlan Ver')

    def test_job_seeker_cannot_post_job(self):
        self.client.force_login(self.seeker)
        resp = self.client.post(reverse('ilan_ver'), {
            'title': 'Yetkisiz İlan',
            'description': 'Açıklama metni.',
            'company': 'Test A.Ş.',
            'location': 'İzmir',
            'district': 'Konak',
            'phone_number': '05553334455',
            'email': 'test@example.com',
        })
        self.assertRedirects(resp, reverse('base'))
        self.assertFalse(Job.objects.filter(title='Yetkisiz İlan').exists())

    def test_job_seeker_can_apply_and_view_basvurularim(self):
        self.client.force_login(self.seeker)

        home_resp = self.client.get(reverse('base'))
        self.assertContains(home_resp, reverse('ilan_basvur', args=[self.job.pk]))
        self.assertContains(home_resp, 'Başvurularım')
        self.assertNotContains(home_resp, 'Yeni İlan Ver')

        form_resp = self.client.get(reverse('ilan_basvur', args=[self.job.pk]))
        self.assertEqual(form_resp.status_code, 200)
        self.assertContains(form_resp, 'Ali Yılmaz')
        self.assertContains(form_resp, '05551112233')

        submit_resp = self.client.post(reverse('ilan_basvur', args=[self.job.pk]), {
            'full_name': 'Ali Yılmaz',
            'email': 'ali@example.com',
            'phone': '05551112233',
            'skills': 'Python, Django',
            'experience_summary': '2 yıl backend deneyimi',
            'linkedin_url': 'https://linkedin.com/in/aliyilmaz',
            'cover_letter': 'Bu pozisyon için teknik altyapımın çok uygun olduğunu düşünüyorum.',
        })
        self.assertRedirects(submit_resp, f"{reverse('profile')}?tab=basvurularim")
        self.assertEqual(JobApplication.objects.filter(job=self.job, applicant=self.seeker).count(), 1)

        profile_resp = self.client.get(f"{reverse('profile')}?tab=basvurularim")
        self.assertContains(profile_resp, 'Başvurularım')
        self.assertContains(profile_resp, self.job.title)
        self.assertNotContains(profile_resp, 'id="ilanlarim-tab"')

        # Aynı ilana ikinci kez başvuru engellenir
        dup_resp = self.client.get(reverse('ilan_basvur', args=[self.job.pk]))
        self.assertRedirects(dup_resp, f"{reverse('profile')}?tab=basvurularim")

    def test_employer_cannot_apply_to_job(self):
        other_employer = User.objects.create_user(username='isveren2', password='StrongPassword123!')
        UserProfile.objects.create(user=other_employer, role=UserProfile.ROLE_EMPLOYER)
        self.client.force_login(other_employer)

        resp = self.client.post(reverse('ilan_basvur', args=[self.job.pk]), {
            'full_name': 'İşveren İki',
            'email': 'isveren2@example.com',
            'phone': '05554445566',
            'cover_letter': 'Deneme başvuru yazısı en az 10 karakter.',
        })
        self.assertRedirects(resp, reverse('job_detail', args=[self.job.pk]))
        self.assertFalse(JobApplication.objects.filter(job=self.job, applicant=other_employer).exists())

    def test_employer_can_update_application_status_and_seeker_can_withdraw(self):
        app = JobApplication.objects.create(
            job=self.job,
            applicant=self.seeker,
            full_name='Ali Yılmaz',
            email='ali@example.com',
            phone='05551112233',
            cover_letter='Pozisyona başvurmak istiyorum, deneyimliyim.',
        )

        # İşveren durumu güncelleyebilir
        self.client.force_login(self.employer)
        detail_resp = self.client.get(reverse('job_detail', args=[self.job.pk]))
        self.assertContains(detail_resp, 'Ali Yılmaz')

        status_resp = self.client.post(reverse('basvuru_durum_guncelle', args=[app.pk]), {
            'status': JobApplication.STATUS_ACCEPTED,
            'next': reverse('job_detail', args=[self.job.pk]),
        })
        self.assertRedirects(status_resp, reverse('job_detail', args=[self.job.pk]))
        app.refresh_from_db()
        self.assertEqual(app.status, JobApplication.STATUS_ACCEPTED)

        # Başka kullanıcı durumu güncelleyemez
        self.client.force_login(self.seeker)
        forbidden_resp = self.client.post(reverse('basvuru_durum_guncelle', args=[app.pk]), {
            'status': JobApplication.STATUS_REJECTED,
        })
        self.assertEqual(forbidden_resp.status_code, 403)

        # İş arayan kendi başvurusunu geri çekebilir
        withdraw_resp = self.client.post(reverse('basvuru_iptal', args=[app.pk]))
        self.assertRedirects(withdraw_resp, f"{reverse('profile')}?tab=basvurularim")
        self.assertFalse(JobApplication.objects.filter(pk=app.pk).exists())

    def test_signup_username_allows_digits_and_same_full_name_in_profiles(self):
        # Aynı ad soyada sahip iki farklı kişi farklı kullanıcı adlarıyla kayıt olabilmeli
        for uname in ['ahmet_1', 'ahmet_2']:
            resp = self.client.post(reverse('signup'), {
                'username': uname,
                'role': UserProfile.ROLE_JOB_SEEKER,
                'password1': 'StrongPassword123!',
                'password2': 'StrongPassword123!',
            })
            self.assertRedirects(resp, reverse('login'))
            user_obj = User.objects.get(username=uname)
            self.client.force_login(user_obj)
            self.client.post(reverse('profile'), {
                'first_name': 'ahmet',
                'last_name': 'yılmaz',
                'email': f'{uname}@example.com',
            })
            user_obj.refresh_from_db()
            self.assertEqual(user_obj.first_name, 'Ahmet')
            self.assertEqual(user_obj.last_name, 'Yılmaz')

        # İşveren de standart veya özel karakterli kullanıcı adıyla kayıt olabilmeli
        resp_emp = self.client.post(reverse('signup'), {
            'username': 'acme_ik_360',
            'role': UserProfile.ROLE_EMPLOYER,
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertRedirects(resp_emp, reverse('login'))
        emp_user = User.objects.get(username='acme_ik_360')
        self.assertEqual(emp_user.profile.role, UserProfile.ROLE_EMPLOYER)
        self.assertEqual(emp_user.profile.company_name, '')

        login_emp = self.client.post(reverse('login'), {
            'username': 'acme_ik_360',
            'password': 'StrongPassword123!',
        })
        self.assertRedirects(login_emp, '/')

    def test_employer_profile_uses_company_fields_instead_of_personal_fields(self):
        self.client.force_login(self.employer)

        get_resp = self.client.get(reverse('profile'))
        self.assertContains(get_resp, 'Şirket Bilgileri')
        self.assertNotContains(get_resp, 'Mezun Olunan Okul')
        self.assertNotContains(get_resp, 'Önceden Çalıştığı Şirketler')

        post_resp = self.client.post(reverse('profile'), {
            'company_name': 'Acme Teknoloji A.Ş.',
            'sector': 'Yazılım & Bilişim',
            'company_size': '51-200',
            'founded_year': 2018,
            'email': 'kariyer@acme.com',
            'phone': '02121234567',
            'location': 'İstanbul',
            'website_url': 'https://acme.com',
            'linkedin_url': 'https://linkedin.com/company/acme',
            'address': 'Kadıköy, İstanbul',
            'bio': 'Bulut tabanlı çözümler üretiyoruz.',
        })
        self.assertRedirects(post_resp, reverse('profile'))

        self.employer.refresh_from_db()
        self.employer_profile.refresh_from_db()
        self.assertEqual(self.employer.email, 'kariyer@acme.com')
        self.assertEqual(self.employer_profile.company_name, 'Acme Teknoloji A.Ş.')
        self.assertEqual(self.employer_profile.sector, 'Yazılım & Bilişim')
        self.assertEqual(self.employer_profile.company_size, '51-200')
        self.assertEqual(self.employer_profile.founded_year, 2018)
        self.assertEqual(self.employer_profile.address, 'Kadıköy, İstanbul')

    def test_location_capitalization_and_combined_city_district_search(self):
        self.client.force_login(self.employer)
        self.client.post(reverse('ilan_ver'), {
            'title': 'Veri Analisti',
            'description': 'Veri raporlama ve analiz süreçleri.',
            'company': 'Bolu Teknoloji',
            'location': 'bolu',
            'district': 'merkez',
            'phone_number': '05556667788',
            'email': 'ik@bolu.com',
        })
        self.client.post(reverse('ilan_ver'), {
            'title': 'DevOps Mühendisi',
            'description': 'CI/CD ve bulut altyapı yönetimi.',
            'company': 'Sarıyer Bilişim',
            'location': 'istanbul',
            'district': 'sarıyer',
            'phone_number': '05557778899',
            'email': 'ik@sariyer.com',
        })

        bolu_job = Job.objects.get(title='Veri Analisti')
        self.assertEqual(bolu_job.location, 'Bolu')
        self.assertEqual(bolu_job.district, 'Merkez')

        sariyer_job = Job.objects.get(title='DevOps Mühendisi')
        self.assertEqual(sariyer_job.location, 'İstanbul')
        self.assertEqual(sariyer_job.district, 'Sarıyer')

        resp_bolu = self.client.get(reverse('base'), {'location': 'bolu merkez'})
        self.assertContains(resp_bolu, 'Veri Analisti')
        self.assertNotContains(resp_bolu, 'DevOps Mühendisi')

        resp_sariyer = self.client.get(reverse('base'), {'location': 'istanbul sarıyer'})
        self.assertContains(resp_sariyer, 'DevOps Mühendisi')
        self.assertNotContains(resp_sariyer, 'Veri Analisti')

    def test_job_seeker_profile_name_rejects_digits_and_capitalizes_words(self):
        self.client.force_login(self.seeker)

        # Profilde Ad / Soyad alanında rakama izin verilmez
        resp_digit = self.client.post(reverse('profile'), {
            'first_name': 'Ahmet 123',
            'last_name': 'Yılmaz',
            'email': 'ali@example.com',
        })
        self.assertEqual(resp_digit.status_code, 200)
        self.seeker.refresh_from_db()
        self.assertNotEqual(self.seeker.first_name, 'Ahmet 123')

        # Küçük harfle girilse bile kelimeler Türkçe büyük harfle başlar
        resp_ok = self.client.post(reverse('profile'), {
            'first_name': 'ahmet çağlar',
            'last_name': 'öztürk',
            'email': 'ali@example.com',
        })
        self.assertRedirects(resp_ok, reverse('profile'))
        self.seeker.refresh_from_db()
        self.assertEqual(self.seeker.first_name, 'Ahmet Çağlar')
        self.assertEqual(self.seeker.last_name, 'Öztürk')

    def test_application_phone_strict_10_to_11_digits_only(self):
        self.client.force_login(self.seeker)

        for bad_phone in ['0555 123 45', '055512345a', '055512345678', '0555 123 45 67']:
            resp = self.client.post(reverse('ilan_basvur', args=[self.job.pk]), {
                'full_name': 'Ali Yılmaz',
                'email': 'ali@example.com',
                'phone': bad_phone,
                'cover_letter': 'Bu pozisyona başvurmak istiyorum, deneyimliyim.',
            })
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(JobApplication.objects.filter(job=self.job, applicant=self.seeker).exists())

        ok_resp = self.client.post(reverse('ilan_basvur', args=[self.job.pk]), {
            'full_name': 'Ali Yılmaz',
            'email': 'ali@example.com',
            'phone': '05551234567',
            'cover_letter': 'Bu pozisyona başvurmak istiyorum, deneyimliyim.',
        })
        self.assertRedirects(ok_resp, f"{reverse('profile')}?tab=basvurularim")
        self.assertTrue(JobApplication.objects.filter(job=self.job, applicant=self.seeker).exists())

    def test_two_way_messaging_and_logout_confirm_and_password_toggles(self):
        # Giriş ve kayıt ekranlarında şifre göster/gizle butonu ve güçlü parola önerici bulunmalı
        self.assertContains(self.client.get(reverse('login')), 'toggle-password')
        signup_resp = self.client.get(reverse('signup'))
        self.assertContains(signup_resp, 'toggle-password')
        self.assertContains(signup_resp, 'suggestPasswordBtn')
        self.assertContains(signup_resp, 'passwordStrengthBar')

        app = JobApplication.objects.create(
            job=self.job,
            applicant=self.seeker,
            full_name='Ali Yılmaz',
            email='ali@example.com',
            phone='05551112233',
            cover_letter='Pozisyona başvurmak istiyorum, deneyimliyim.',
        )

        # Profilde çıkış yap onayı bulunmalı
        self.client.force_login(self.employer)
        emp_profile = self.client.get(reverse('profile'))
        self.assertContains(emp_profile, 'Çıkış yapmak istediğinize emin misiniz?')

        # İşveren adaya mesaj gönderir
        msg1_resp = self.client.post(reverse('basvuru_mesaj_gonder', args=[app.pk]), {
            'body': 'Salı saat 14:00 görüşmeye uygun musunuz?',
        })
        self.assertRedirects(msg1_resp, f"{reverse('ilanlarim')}?open_job={self.job.pk}")
        self.assertEqual(ApplicationMessage.objects.filter(application=app).count(), 1)

        # Aday Başvurularım sekmesinde mesajı görür ve yanıtlar
        self.client.force_login(self.seeker)
        seeker_profile = self.client.get(f"{reverse('profile')}?tab=basvurularim")
        self.assertContains(seeker_profile, 'Salı saat 14:00 görüşmeye uygun musunuz?')

        msg2_resp = self.client.post(reverse('basvuru_mesaj_gonder', args=[app.pk]), {
            'body': 'Evet, Salı 14:00 benim için uygundur.',
        })
        self.assertRedirects(msg2_resp, f"{reverse('profile')}?tab=basvurularim")
        self.assertEqual(ApplicationMessage.objects.filter(application=app).count(), 2)

        # İşveren adayın yanıtını kendi İlanlarım sayfasında görür
        self.client.force_login(self.employer)
        emp_ilanlarim = self.client.get(f"{reverse('ilanlarim')}?open_job={self.job.pk}")
        self.assertContains(emp_ilanlarim, 'Evet, Salı 14:00 benim için uygundur.')

        # Üçüncü bir kullanıcı mesaj gönderemez
        outsider = User.objects.create_user(username='yabanci', password='StrongPassword123!')
        self.client.force_login(outsider)
        forbidden = self.client.post(reverse('basvuru_mesaj_gonder', args=[app.pk]), {
            'body': 'Yetkisiz mesaj',
        })
        self.assertEqual(forbidden.status_code, 403)

    def test_job_seeker_interaction_badge_shows_count_and_clears_after_viewing(self):
        job2 = Job.objects.create(
            title='Frontend Geliştirici',
            description='React ve TypeScript deneyimi.',
            company='Acme Teknoloji',
            location='Ankara',
            district='Çankaya',
            phone_number='05559998877',
            email='ik@acme.com',
            author=self.employer,
        )
        app1 = JobApplication.objects.create(
            job=self.job,
            applicant=self.seeker,
            full_name='Ali Yılmaz',
            email='ali@example.com',
            phone='05551112233',
            cover_letter='Birinci ilana başvuru mesajı.',
        )
        app2 = JobApplication.objects.create(
            job=job2,
            applicant=self.seeker,
            full_name='Ali Yılmaz',
            email='ali@example.com',
            phone='05551112233',
            cover_letter='İkinci ilana başvuru mesajı.',
        )

        # Başlangıçta etkileşim rozeti olmamalı
        self.client.force_login(self.seeker)
        home_initial = self.client.get(reverse('base'))
        self.assertNotContains(home_initial, 'navbarInteractionBadge')

        # İşveren 1. başvurunun durumunu günceller, 2. başvuruya mesaj gönderir
        self.client.force_login(self.employer)
        self.client.post(reverse('basvuru_durum_guncelle', args=[app1.pk]), {
            'status': JobApplication.STATUS_REVIEWED,
        })
        self.client.post(reverse('basvuru_mesaj_gonder', args=[app2.pk]), {
            'body': 'Yarın saat 10:00 uygun musunuz?',
        })

        # İş arayan ana sayfada ve profil sekmesinde 2 etkileşim rozeti görür
        self.client.force_login(self.seeker)
        home_after = self.client.get(reverse('base'))
        self.assertContains(home_after, 'navbarInteractionBadge')
        self.assertContains(home_after, '2 başvurunuzda yeni etkileşim var')

        prof_default = self.client.get(reverse('profile'))
        self.assertContains(prof_default, 'profileInteractionBadge')
        self.assertContains(prof_default, '2 yeni')

        # Başvurularım sekmesini açınca kartlarda Yeni Etkileşim gösterilir ve sonrasında rozet temizlenir
        prof_apps = self.client.get(f"{reverse('profile')}?tab=basvurularim")
        self.assertContains(prof_apps, 'Yeni Etkileşim')

        home_cleared = self.client.get(reverse('base'))
        self.assertNotContains(home_cleared, 'navbarInteractionBadge')

    def test_employer_interaction_badge_shows_count_and_clears_after_viewing(self):
        job2 = Job.objects.create(
            title='Mobil Geliştirici',
            description='Flutter ve Android deneyimi.',
            company='Acme Teknoloji',
            location='İzmir',
            district='Bornova',
            phone_number='05559998877',
            email='ik@acme.com',
            author=self.employer,
        )

        # Başlangıçta işveren rozeti olmamalı
        self.client.force_login(self.employer)
        emp_home_initial = self.client.get(reverse('base'))
        self.assertNotContains(emp_home_initial, 'navbarEmployerInteractionBadge')

        # İş arayan 1. ilana başvurur ve 2. ilana da başvurur (2 yeni başvuru)
        self.client.force_login(self.seeker)
        self.client.post(reverse('ilan_basvur', args=[self.job.pk]), {
            'full_name': 'Ali Yılmaz',
            'email': 'ali@example.com',
            'phone': '05551112233',
            'cover_letter': 'İlk ilana başvuru metni yeterli uzunlukta.',
        })
        self.client.post(reverse('ilan_basvur', args=[job2.pk]), {
            'full_name': 'Ali Yılmaz',
            'email': 'ali@example.com',
            'phone': '05551112233',
            'cover_letter': 'İkinci ilana başvuru metni yeterli uzunlukta.',
        })

        # İşveren ana sayfada ve profilde 2 etkileşim rozeti görür
        self.client.force_login(self.employer)
        emp_home = self.client.get(reverse('base'))
        self.assertContains(emp_home, 'navbarEmployerInteractionBadge')
        self.assertContains(emp_home, '2 başvuruda yeni etkileşim var')

        emp_prof = self.client.get(reverse('profile'))
        self.assertContains(emp_prof, '2 yeni')

        # İlanlarım sayfasını açınca Yeni Etkileşim gösterilir ve sonrasında rozet temizlenir
        emp_jobs = self.client.get(reverse('ilanlarim'))
        self.assertContains(emp_jobs, 'Yeni Etkileşim')
        self.assertContains(emp_jobs, 'Aktif İlanlarım')

        emp_home_cleared = self.client.get(reverse('base'))
        self.assertNotContains(emp_home_cleared, 'navbarEmployerInteractionBadge')

        # İş arayan yanıt mesajı gönderdiğinde işverene tekrar 1 etkileşim görünür
        app1 = JobApplication.objects.get(job=self.job, applicant=self.seeker)
        self.client.force_login(self.seeker)
        self.client.post(reverse('basvuru_mesaj_gonder', args=[app1.pk]), {
            'body': 'Uygunum, görüşebiliriz.',
        })

        self.client.force_login(self.employer)
        emp_home_reply = self.client.get(reverse('base'))
        self.assertContains(emp_home_reply, '1 başvuruda yeni etkileşim var')

        # İlan detayı görüntülendiğinde de o ilanın okunmamış etkileşimi temizlenir
        detail_resp = self.client.get(reverse('job_detail', args=[self.job.pk]))
        self.assertContains(detail_resp, 'Yeni Etkileşim')
        self.assertNotContains(self.client.get(reverse('base')), 'navbarEmployerInteractionBadge')

    def test_open_redirect_protection_on_status_and_message_endpoints(self):
        app = JobApplication.objects.create(
            job=self.job,
            applicant=self.seeker,
            full_name='Ali Yılmaz',
            email='ali@example.com',
            phone='05551112233',
            cover_letter='Pozisyona başvurmak istiyorum, deneyimliyim.',
        )

        self.client.force_login(self.employer)
        status_resp = self.client.post(reverse('basvuru_durum_guncelle', args=[app.pk]), {
            'status': JobApplication.STATUS_REVIEWED,
            'next': 'https://evil.example.com/phish',
        })
        self.assertRedirects(status_resp, f"{reverse('ilanlarim')}?open_job={self.job.pk}")

        msg_resp = self.client.post(reverse('basvuru_mesaj_gonder', args=[app.pk]), {
            'body': 'Güvenli yönlendirme testi.',
            'next': '//evil.example.com/phish',
        })
        self.assertRedirects(msg_resp, f"{reverse('ilanlarim')}?open_job={self.job.pk}")

    def test_employer_can_archive_and_republish_job(self):
        # İş arayan başka kullanıcı yetkisizdir
        self.client.force_login(self.seeker)
        forbidden = self.client.post(reverse('ilan_durum_degistir', args=[self.job.pk]))
        self.assertEqual(forbidden.status_code, 403)

        # İşveren ilanı yayından kaldırır
        self.client.force_login(self.employer)
        archive_resp = self.client.post(reverse('ilan_durum_degistir', args=[self.job.pk]))
        self.assertRedirects(archive_resp, reverse('ilanlarim'))
        self.job.refresh_from_db()
        self.assertFalse(self.job.is_active)

        # Ana sayfada listelenmez, İlanlarım'da Yayından Kaldırıldı rozeti ile görünür
        home_resp = self.client.get(reverse('base'))
        self.assertNotContains(home_resp, self.job.title)
        ilanlarim_resp = self.client.get(reverse('ilanlarim'))
        self.assertContains(ilanlarim_resp, 'Yayından Kaldırıldı')

        # İş arayan yayından kaldırılan ilana başvuramaz
        self.client.force_login(self.seeker)
        apply_resp = self.client.post(reverse('ilan_basvur', args=[self.job.pk]), {
            'full_name': 'Ali Yılmaz',
            'email': 'ali@example.com',
            'phone': '05551112233',
            'cover_letter': 'Bu ilana başvurmak istiyorum, deneyimliyim.',
        })
        self.assertRedirects(apply_resp, reverse('job_detail', args=[self.job.pk]))
        self.assertFalse(JobApplication.objects.filter(job=self.job, applicant=self.seeker).exists())

        # İşveren tekrar yayına alır
        self.client.force_login(self.employer)
        republish_resp = self.client.post(reverse('ilan_durum_degistir', args=[self.job.pk]))
        self.assertRedirects(republish_resp, reverse('ilanlarim'))
        self.job.refresh_from_db()
        self.assertTrue(self.job.is_active)
        self.assertContains(self.client.get(reverse('base')), self.job.title)

    def test_homepage_pagination_and_sorting(self):
        for i in range(14):
            Job.objects.create(
                title=f'Pozisyon {i:02d}',
                description='Deneme açıklaması.',
                company='Acme Teknoloji',
                location='İstanbul',
                district='Kadıköy',
                phone_number='05559998877',
                email='ik@acme.com',
                author=self.employer,
            )

        page1 = self.client.get(reverse('base'))
        self.assertContains(page1, 'Sonraki')
        self.assertEqual(len(page1.context['ilanlar']), 12)

        page2 = self.client.get(reverse('base'), {'page': 2})
        self.assertEqual(len(page2.context['ilanlar']), 3)

        oldest_first = self.client.get(reverse('base'), {'sort': 'posted_date'})
        self.assertEqual(oldest_first.context['ilanlar'][0].pk, self.job.pk)
