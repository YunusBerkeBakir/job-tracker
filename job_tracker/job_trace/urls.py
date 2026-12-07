from django.urls import path
from . import views
from django.contrib.auth import views as auth_views 

urlpatterns = [
    path('', views.base, name='base'),
    path('home/', views.base, name='home'),
    path('profile/', views.profile, name='profile'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('signup/', views.SignupView.as_view(), name='signup'),
    path('job_detail/<int:pk>/', views.job_detail, name='job_detail'),
    path('ilanlarim/', views.ilanlarim, name='ilanlarim'),
    path('ilan_ver/', views.ilan_ver, name='ilan_ver'),
    path('ilan_duzenle/<int:pk>/', views.ilan_duzenle, name='ilan_duzenle'),
    path('ilan_durum/<int:pk>/', views.ilan_durum_degistir, name='ilan_durum_degistir'),
    path('ilan_sil/<int:pk>/', views.ilan_sil, name='ilan_sil'),
    path('ilan/<int:pk>/basvur/', views.ilan_basvur, name='ilan_basvur'),
    path('basvuru/<int:pk>/iptal/', views.basvuru_iptal, name='basvuru_iptal'),
    path('basvuru/<int:pk>/durum/', views.basvuru_durum_guncelle, name='basvuru_durum_guncelle'),
    path('basvuru/<int:pk>/mesaj/', views.basvuru_mesaj_gonder, name='basvuru_mesaj_gonder'),
    path('basvurular/okundu/', views.basvurular_okundu, name='basvurular_okundu'),
    path('ilanlar/okundu/', views.ilanlar_okundu, name='ilanlar_okundu'),
]