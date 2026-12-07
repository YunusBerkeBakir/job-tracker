from django.apps import AppConfig


class JobTraceConfig(AppConfig):
    name = 'job_trace'

    def ready(self):
        from django.contrib.auth.models import User
        from django.contrib.auth.validators import UnicodeUsernameValidator

        username_field = User._meta.get_field('username')
        username_field.validators = [
            v for v in username_field.validators
            if not isinstance(v, UnicodeUsernameValidator)
        ]
