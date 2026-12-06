from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.urls import reverse

from .access import GRUPO_USUARIOS_HABILITADOS


class CadastroAceiteTests(TestCase):
    def setUp(self):
        self.dados = {
            "username": "visitante", "email": "visitante@example.com",
            "password1": "UmaSenhaSegura123!", "password2": "UmaSenhaSegura123!",
            "aceitar_termos": "on", "aceitar_lgpd": "on",
        }

    def test_cadastro_exige_ambos_os_aceites(self):
        for campo in ("aceitar_termos", "aceitar_lgpd"):
            dados = self.dados.copy()
            dados.pop(campo)
            resposta = self.client.post(reverse("A_Lei_no_NT:cadastro_visitante"), dados)
            self.assertEqual(resposta.status_code, 200)
            self.assertFalse(User.objects.filter(username="visitante").exists())

    def test_menu_autenticado_nao_exibe_botao_aceite(self):
        user = User.objects.create_user(username="visitante", password="senha")
        self.client.force_login(user)
        resposta = self.client.get(reverse("A_Lei_no_NT:home"))
        self.assertNotContains(resposta, '>Aceite</a>')

    def test_cadastro_registra_aceites_e_libera_acesso(self):
        resposta = self.client.post(reverse("A_Lei_no_NT:cadastro_visitante"), self.dados)
        self.assertRedirects(resposta, reverse("sermoes:lista"), fetch_redirect_response=False)
        user = User.objects.get(username="visitante")
        self.assertTrue(user.acesso_site.acesso_liberado)
        self.assertEqual(user.acesso_site.termos_versao, "v2")
        self.assertEqual(user.acesso_site.lgpd_versao, "v2")
        self.assertTrue(user.groups.filter(name=GRUPO_USUARIOS_HABILITADOS).exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_conta_existente_pode_concluir_aceite(self):
        user = User.objects.create_user(username="existente", password="senha")
        self.client.force_login(user)
        resposta = self.client.post(reverse("A_Lei_no_NT:aceite_acesso"), {
            "aceitar_termos": "on", "aceitar_lgpd": "on",
        })
        self.assertRedirects(resposta, reverse("sermoes:lista"), fetch_redirect_response=False)
        self.assertTrue(user.acesso_site.acesso_liberado)

    def test_aceite_antigo_pode_ser_atualizado(self):
        from .access import get_or_create_acesso_usuario
        user = User.objects.create_user(username="antigo", password="senha")
        acesso = get_or_create_acesso_usuario(user)
        acesso.registrar_aceite()
        self.client.force_login(user)
        url = reverse("A_Lei_no_NT:aceite_acesso")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {"aceitar_termos": "on", "aceitar_lgpd": "on"})
        acesso.refresh_from_db()
        self.assertEqual(acesso.termos_versao, "v2")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", DEFAULT_FROM_EMAIL="site@example.com")
    def test_aviso_individual_apenas_para_cadastros_pendentes(self):
        from .access import get_or_create_acesso_usuario
        pendente = User.objects.create_user(username="pendente", email="pendente@example.com")
        atualizado = User.objects.create_user(username="atualizado", email="atualizado@example.com")
        get_or_create_acesso_usuario(atualizado).registrar_aceite(termos_versao="v2", lgpd_versao="v2")
        User.objects.create_superuser(username="admin", email="admin@example.com", password="senha")
        call_command("avisar_alteracao_termos")
        self.assertEqual(len(mail.outbox), 0)
        call_command("avisar_alteracao_termos", enviar=True)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [pendente.email])
        self.assertEqual(mail.outbox[0].reply_to, ["contato_pralbinomarks@sonhemaisalto.com.br"])
        self.assertIn("https://albinomarks.com.br/conta/aceite/", mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", DEFAULT_FROM_EMAIL="site@example.com")
    def test_admin_preview_e_disparo_de_aviso(self):
        User.objects.create_user(username="pendente", email="pendente@example.com")
        admin = User.objects.create_superuser(username="admin", password="senha")
        self.client.force_login(admin)
        url = reverse("admin:A_Lei_no_NT_acessousuario_avisar_termos")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        resposta = self.client.post(url)
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["pendente@example.com"])

    def test_admin_exige_permissao_para_avisar(self):
        user = User.objects.create_user(username="sem_permissao", password="senha", is_staff=True)
        self.client.force_login(user)
        resposta = self.client.get(reverse("admin:A_Lei_no_NT_acessousuario_avisar_termos"))
        self.assertEqual(resposta.status_code, 403)
