================================================================================
JOB TRACKER - İŞ İLANI VE BAŞVURU TAKİP UYGULAMASI
================================================================================

Job Tracker, Django tabanlı bir iş ilanı yayınlama, başvuru yönetimi ve
aday-işveren mesajlaşma uygulamasıdır. Kullanıcılar kayıt aşamasında
"İş Arıyorum" veya "Çalışan Arıyorum" rolünü seçerek kendi akışlarına özel
bir arayüz kullanır.


ÖZELLİKLER
--------------------------------------------------------------------------------
1. Rol Bazlı Hesap Sistemi
   - İş Arıyorum (job_seeker): İlanlara başvurma, profil/özgeçmiş düzenleme,
     başvuruları takip etme, başvuruyu geri çekme ve işverenle mesajlaşma.
   - Çalışan Arıyorum (employer): Şirket profili yönetme, ilan yayınlama,
     düzenleme, yayından kaldırma (arşivleme) / tekrar yayınlama, silme,
     gelen başvuruların durumunu güncelleme ve adaylarla mesajlaşma.

2. İlan Arama, Filtreleme, Sıralama ve Sayfalama
   - Pozisyon, şirket adı veya açıklama metnine göre arama.
   - İl ve ilçe kombinasyonlarına göre filtreleme (Türkçe İ/i ve I/ı uyumlu).
   - "En Yeni" / "En Eski" sıralama ve sayfa başına 12 ilanlık sayfalama.
   - Sadece yayında (is_active=True) olan ilanlar ana sayfada listelenir.

3. Başvuru ve İki Yönlü Mesajlaşma
   - Başvuru formunda kullanıcının profilindeki ad, e-posta, telefon,
     yetkinlikler ve deneyim özeti otomatik olarak ön doldurulur.
   - Aynı kullanıcının aynı ilana birden fazla başvurması veritabanı
     düzeyinde (UniqueConstraint) engellenir.
   - Başvuru durumları: Değerlendiriliyor, İncelendi, Olumlu, Olumsuz.
   - İlan sahibi ve aday arasında başvuru bazlı iki yönlü mesajlaşma ve
     okunmamış etkileşim bildirim rozetleri bulunur.

4. Arayüz ve Güvenlik
   - Bootstrap 5.3 ile açık/koyu tema desteği (localStorage üzerinde saklanır).
   - Kayıt ekranında güçlü parola önerici, parola gücü çubuğu ve şifre
     göster/gizle butonları.
   - Rol ve sahip kontrolleri, CSRF koruması, @require_POST mutasyonları
     ve güvenli yönlendirme (open redirect) doğrulaması.


TEKNOLOJİ YIĞINI
--------------------------------------------------------------------------------
- Python 3.14
- Django 6.1.3
- SQLite (varsayılan geliştirme veritabanı)
- Bootstrap 5.3.3 (CDN)


PROJE YAPISI
--------------------------------------------------------------------------------
job_tracker/                    (Çalışma alanı kökü)
├── LICENSE                     (MIT Lisansı)
├── README.txt                  (Bu dosya)
├── requirements.txt            (Python bağımlılıkları)
├── .gitignore                  (Git hariç tutma kuralları)
└── job_tracker/                (Django proje kökü)
    ├── manage.py
    ├── db.sqlite3
    ├── job_tracker/            (Proje ayarları ve ana URL yönlendirmesi)
    │   ├── settings.py
    │   ├── urls.py
    │   ├── asgi.py
    │   └── wsgi.py
    └── job_trace/              (Ana uygulama)
        ├── models.py           (Job, UserProfile, JobApplication, ApplicationMessage)
        ├── forms.py            (Kayıt, İlan, Profil, Başvuru ve Mesaj formları)
        ├── views.py            (Görünümler ve yetkilendirme kontrolleri)
        ├── urls.py             (Uygulama URL rotaları)
        ├── context_processors.py (Profil ve okunmamış etkileşim sayaçları)
        ├── admin.py            (Admin panel kayıtları)
        ├── tests.py            (Otomatik testler)
        ├── migrations/         (Veritabanı geçiş dosyaları)
        └── templates/          (HTML şablonları)


KURULUM VE ÇALIŞTIRMA
--------------------------------------------------------------------------------
1. Sanal ortam oluşturun ve etkinleştirin (Windows PowerShell):
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1

2. Bağımlılıkları yükleyin:
   pip install -r requirements.txt

3. Django proje dizinine geçin ve veritabanı geçişlerini uygulayın:
   cd job_tracker
   python manage.py migrate

4. (İsteğe bağlı) Yönetici (admin) kullanıcısı oluşturun:
   python manage.py createsuperuser

5. Geliştirme sunucusunu başlatın:
   python manage.py runserver

   Tarayıcıdan http://127.0.0.1:8000/ adresini açın.


TESTLER VE KONTROLLER
--------------------------------------------------------------------------------
job_tracker/ (manage.py'nin bulunduğu) dizin içinde aşağıdaki komutları
çalıştırabilirsiniz:

   python manage.py check
   python manage.py test job_trace


ORTAM DEĞİŞKENLERİ (PRODUCTION İÇİN)
--------------------------------------------------------------------------------
settings.py aşağıdaki ortam değişkenlerini destekler (tanımlanmazsa yerel
geliştirme varsayılanları kullanılır):

- DJANGO_SECRET_KEY    : Django gizli anahtarı
- DJANGO_DEBUG         : True / False (varsayılan: True)
- DJANGO_ALLOWED_HOSTS : Virgülle ayrılmış alan adları (ör. example.com,www.example.com)
- DJANGO_EMAIL_BACKEND : E-posta arka ucu (varsayılan: console.EmailBackend)


TEMEL URL ROTALARI
--------------------------------------------------------------------------------
- /                         : Ana sayfa (ilan listesi, arama, filtre, sayfalama)
- /signup/                  : Kayıt ol (rol seçimi zorunlu)
- /login/                   : Giriş yap
- /profile/                 : Profil / Özgeçmiş / Başvurularım
- /ilanlarim/               : İşveren ilan ve başvuru yönetim paneli
- /ilan_ver/                : Yeni ilan oluşturma
- /job_detail/<id>/         : İlan detayı ve başvuru/mesaj ekranı
- /ilan_duzenle/<id>/       : İlan düzenleme
- /ilan_durum/<id>/         : İlanı yayından kaldırma / tekrar yayınlama (POST)
- /ilan_sil/<id>/           : İlan silme (POST)
- /ilan/<id>/basvur/        : İlana başvuru formu
- /admin/                   : Django yönetim paneli


LİSANS
--------------------------------------------------------------------------------
Bu proje MIT Lisansı ile lisanslanmıştır. Ayrıntılar için LICENSE dosyasına
bakabilirsiniz (Copyright (c) 2026 YunusBerkeBakir).
