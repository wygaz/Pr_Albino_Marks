from django.test import SimpleTestCase

from .views import _corrigir_resumo_padrao


class ResumoMojibakeTests(SimpleTestCase):
    def test_corrige_prefixos_do_pipeline(self):
        for prefixo in ('SermÃ£o', 'SermÃƒÂ£o'):
            self.assertEqual(_corrigir_resumo_padrao(prefixo + ' publicado em lote: Título'), 'Sermão publicado em lote: Título')

    def test_preserva_resumo_editado(self):
        resumo = 'Sermão revisado pelo autor: reflexão sobre a graça.'
        self.assertEqual(_corrigir_resumo_padrao(resumo), resumo)
