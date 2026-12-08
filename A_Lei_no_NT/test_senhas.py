import re
from urllib.parse import urlsplit

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', ALLOWED_HOSTS=['testserver'])
class SenhasTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='leitor', email='leitor@example.com', password='SenhaAntiga123!')

    def test_troca_exige_senha_atual_e_preserva_sessao(self):
        self.client.force_login(self.user)
        url = reverse('password_change')
        self.client.post(url, {'old_password': 'incorreta', 'new_password1': 'NovaSenha456!', 'new_password2': 'NovaSenha456!'})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('SenhaAntiga123!'))
        response = self.client.post(url, {'old_password': 'SenhaAntiga123!', 'new_password1': 'NovaSenha456!', 'new_password2': 'NovaSenha456!'})
        self.assertRedirects(response, reverse('password_change_done'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NovaSenha456!'))

    def test_recuperacao_envia_link_e_redefine_senha(self):
        response = self.client.post(reverse('password_reset'), {'email': self.user.email})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        url = re.search(r'https://www\.albinomarks\.com\.br/\S+', mail.outbox[0].body).group()
        response = self.client.get(urlsplit(url).path)
        response = self.client.post(response.url, {'new_password1': 'NovaSenha456!', 'new_password2': 'NovaSenha456!'})
        self.assertRedirects(response, reverse('password_reset_complete'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NovaSenha456!'))

    def test_email_desconhecido_nao_revela_cadastro(self):
        response = self.client.post(reverse('password_reset'), {'email': 'ausente@example.com'})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)
