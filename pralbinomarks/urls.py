# pralbinomarks/urls.py
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.conf import settings
from django.views.generic import RedirectView
from django.http import HttpResponse

# Para servir MEDIA em dev
from django.conf.urls.static import static as serve_media

urlpatterns = [
    path('admin/', admin.site.urls),
    path('healthz/', lambda request: HttpResponse('ok', content_type='text/plain'), name='healthz'),
    path(
        'conta/entrar/',
        auth_views.LoginView.as_view(template_name='registration/login.html', redirect_authenticated_user=True),
        name='login',
    ),
    path('conta/sair/', auth_views.LogoutView.as_view(), name='logout'),
    path('conta/alterar-senha/', auth_views.PasswordChangeView.as_view(template_name='registration/password_change_form.html', success_url='/conta/alterar-senha/concluido/'), name='password_change'),
    path('conta/alterar-senha/concluido/', auth_views.PasswordChangeDoneView.as_view(template_name='registration/password_change_done.html'), name='password_change_done'),
    path('conta/recuperar-senha/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html', email_template_name='registration/password_reset_email.txt', subject_template_name='registration/password_reset_subject.txt', success_url='/conta/recuperar-senha/enviado/', extra_email_context={'domain': 'www.albinomarks.com.br', 'protocol': 'https'}), name='password_reset'),
    path('conta/recuperar-senha/enviado/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
    path('conta/redefinir-senha/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html', success_url='/conta/redefinir-senha/concluido/'), name='password_reset_confirm'),
    path('conta/redefinir-senha/concluido/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),
    path('sermoes/', include('sermoes.urls')),
    path('', include(('A_Lei_no_NT.urls', 'A_Lei_no_NT'), namespace='A_Lei_no_NT')),


    # Evita depender do manifest de staticfiles durante o import das URLs.
    path('favicon.ico', RedirectView.as_view(
        url='/static/favicon.ico',
        permanent=False,  # evita cache 301 duro
    )),
]

# MEDIA: só em dev
if settings.DEBUG:
    urlpatterns += serve_media(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
