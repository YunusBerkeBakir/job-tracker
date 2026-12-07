import re
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import ApplicationMessage, Job, JobApplication, UserProfile


def _tr_upper_char(ch):
    if ch == 'i':
        return 'İ'
    if ch == 'ı':
        return 'I'
    return ch.upper()


def _tr_lower(text):
    return (text or '').replace('İ', 'i').replace('I', 'ı').lower()


def _tr_capitalize_words(text):
    words = (text or '').strip().split()
    return ' '.join(_tr_upper_char(w[0]) + _tr_lower(w[1:]) for w in words)


def _clean_phone_digits(value, *, required=False, max_digits=11, allow_formatting=True):
    raw = (value or '').strip()
    if not raw:
        if required:
            raise forms.ValidationError("Telefon numarası zorunludur.")
        return raw

    digits = re.sub(r'[\s\-()]', '', raw) if allow_formatting else raw
    if not digits.isdigit():
        raise forms.ValidationError("Telefon numarası yalnızca rakamlardan oluşmalıdır.")
    if len(digits) < 10:
        raise forms.ValidationError("Telefon numarası en az 10 haneli olmalıdır.")
    if len(digits) > max_digits:
        raise forms.ValidationError(f"Telefon numarası en fazla {max_digits} haneli olmalıdır.")
    return digits


class SignupForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        widget=forms.RadioSelect,
        label='Hesap Türü',
        required=True,
        error_messages={'required': 'Lütfen "Çalışan Arıyorum" veya "İş Arıyorum" seçeneklerinden birini seçin.'},
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        label='Kullanıcı Adı',
        error_messages={
            'required': 'Kullanıcı adı zorunludur.',
            'max_length': 'En fazla 150 karakter girebilirsiniz.',
        },
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('role', 'username')

    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if not username:
            raise forms.ValidationError('Kullanıcı adı boş bırakılamaz.')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('Bu kullanıcı adı zaten alınmış.')
        return username

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            UserProfile.objects.update_or_create(
                user=user,
                defaults={'role': self.cleaned_data['role']},
            )
        return user


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'description', 'company', 'location', 'district', 'phone_number', 'email']

    def clean_location(self):
        return _tr_capitalize_words(self.cleaned_data.get('location'))

    def clean_district(self):
        return _tr_capitalize_words(self.cleaned_data.get('district'))

    def clean_phone_number(self):
        return _clean_phone_digits(self.cleaned_data.get('phone_number'), required=True, max_digits=11)


class UserProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=False)

    class Meta:
        model = UserProfile
        fields = [
            'phone', 'title', 'location', 'bio',
            'school', 'department', 'education_level', 'graduation_year',
            'skills', 'experience_years', 'previous_companies',
            'linkedin_url', 'github_url',
        ]

    def clean_first_name(self):
        val = (self.cleaned_data.get('first_name') or '').strip()
        if any(ch.isdigit() for ch in val):
            raise forms.ValidationError("Ad alanında rakam kullanılamaz.")
        return _tr_capitalize_words(val)

    def clean_last_name(self):
        val = (self.cleaned_data.get('last_name') or '').strip()
        if any(ch.isdigit() for ch in val):
            raise forms.ValidationError("Soyad alanında rakam kullanılamaz.")
        return _tr_capitalize_words(val)

    def clean_phone(self):
        return _clean_phone_digits(self.cleaned_data.get('phone'), required=False, max_digits=15)


class EmployerProfileForm(forms.ModelForm):
    email = forms.EmailField(required=False)

    class Meta:
        model = UserProfile
        fields = [
            'company_name', 'sector', 'company_size', 'founded_year',
            'phone', 'location', 'address', 'bio',
            'website_url', 'linkedin_url',
        ]

    def clean_phone(self):
        return _clean_phone_digits(self.cleaned_data.get('phone'), required=False, max_digits=15)


class JobApplicationForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = [
            'full_name', 'email', 'phone',
            'skills', 'experience_summary', 'linkedin_url', 'cover_letter',
        ]

    def clean_phone(self):
        return _clean_phone_digits(
            self.cleaned_data.get('phone'),
            required=True,
            max_digits=11,
            allow_formatting=False,
        )

    def clean_cover_letter(self):
        text = (self.cleaned_data.get('cover_letter') or '').strip()
        if len(text) < 10:
            raise forms.ValidationError("Ön yazı en az 10 karakter olmalıdır.")
        return text


class ApplicationMessageForm(forms.ModelForm):
    class Meta:
        model = ApplicationMessage
        fields = ['body']

    def clean_body(self):
        text = (self.cleaned_data.get('body') or '').strip()
        if not text:
            raise forms.ValidationError("Mesaj boş bırakılamaz.")
        return text