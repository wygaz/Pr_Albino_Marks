from unittest.mock import MagicMock, patch

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase

from .views import estatisticas_acervo


class EstatisticasPermissaoTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_visitante_e_redirecionado_para_login(self):
        request = self.factory.get('/conta/estatisticas/')
        request.user = AnonymousUser()
        self.assertEqual(estatisticas_acervo(request).status_code, 302)

    def test_usuario_comum_nao_pode_ver(self):
        request = self.factory.get('/conta/estatisticas/')
        request.user = MagicMock(is_authenticated=True, is_staff=False, username='outro')
        with self.assertRaises(PermissionDenied):
            estatisticas_acervo(request)

    @patch('sermoes.models.Sermao.objects')
    @patch('A_Lei_no_NT.views.Artigo.objects')
    @patch('A_Lei_no_NT.views.render')
    def test_pastor_pode_ver(self, render, artigos, sermoes):
        request = self.factory.get('/conta/estatisticas/')
        request.user = MagicMock(is_authenticated=True, is_staff=False, username='pralbino')
        estatisticas_acervo(request)
        render.assert_called_once()
