from types import SimpleNamespace
from django.test import SimpleTestCase
from .views import _conteudo_html_dossie


class HtmlEstudoTest(SimpleTestCase):
    def test_retorna_conteudo_salvo_no_banco(self):
        sermao = SimpleNamespace(relatorio_tecnico_html='<p>Estudo disponível</p>', relatorio_tecnico_pdf=None)
        self.assertEqual(_conteudo_html_dossie(sermao), '<p>Estudo disponível</p>')

    def test_ausencia_nao_fabrica_conteudo(self):
        sermao = SimpleNamespace(relatorio_tecnico_html='', relatorio_tecnico_pdf=None)
        self.assertEqual(_conteudo_html_dossie(sermao), '')
