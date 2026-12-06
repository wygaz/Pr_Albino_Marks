from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

from A_Lei_no_NT.access import aceite_atualizado


class Command(BaseCommand):
    help = "Avisa visitantes ativos sobre a atualização dos termos; sem --enviar apenas simula."

    def add_arguments(self, parser):
        parser.add_argument("--enviar", action="store_true", help="Envia os avisos individuais.")

    def handle(self, *args, **options):
        usuarios = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).select_related("acesso_site")
        pendentes = []
        for usuario in usuarios:
            acesso = getattr(usuario, "acesso_site", None)
            if acesso and aceite_atualizado(acesso):
                continue
            try:
                validate_email(usuario.email)
            except ValidationError:
                self.stderr.write(f"Usuário {usuario.pk}: e-mail ausente ou inválido; ignorado.")
                continue
            pendentes.append(usuario)

        self.stdout.write(f"Destinatários pendentes: {len(pendentes)}")
        if not options["enviar"]:
            self.stdout.write("Simulação: nenhum e-mail foi enviado.")
            return
        if not settings.DEFAULT_FROM_EMAIL:
            raise CommandError("Configure o remetente e o serviço de e-mail antes do envio.")
        falhas = 0
        for usuario in pendentes:
            nome = usuario.first_name or usuario.username
            mensagem = (f"Olá, {nome}!\n\nOs termos de uso do site do Pr. Albino Marks foram atualizados. "
                        "Acesse o link abaixo para conferir as condições e registrar seu aceite:\n\n"
                        "https://albinomarks.com.br/conta/aceite/\n\n"
                        "Se necessário, entre com sua conta para continuar.\n")
            try:
                EmailMessage(
                    "Atualização dos termos de uso", mensagem, settings.DEFAULT_FROM_EMAIL,
                    [usuario.email], reply_to=["contato_pralbinomarks@sonhemaisalto.com.br"],
                ).send()
                self.stdout.write(f"Aviso enviado ao usuário {usuario.pk}.")
            except Exception:
                falhas += 1
                self.stderr.write(f"Falha ao enviar ao usuário {usuario.pk}.")
        if falhas:
            raise CommandError(f"{falhas} envio(s) falharam.")
