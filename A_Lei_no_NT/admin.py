# A_Lei_no_NT/admin.py
import re
from io import StringIO

from django.contrib import admin, messages
from django.db import transaction
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.core.management.base import CommandError
from django.shortcuts import redirect, render
from django.urls import path, reverse

from . import mensagens
from .forms import ArtigoForm
from .models import AcessoUsuario, Artigo, Area, Autor

from django.utils.html import format_html
from django.core.files.storage import default_storage


PAT_ALBINO = re.compile(r"\balbino\s+marks\b", re.IGNORECASE)


def _normalize(text: str) -> str:
    return (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")


def _first_line(html: str) -> str:
    s = _normalize(html)
    lines = s.split("\n")
    return (lines[0] if lines else "").strip()


def _strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]*>", "", s)
    s = s.replace("&nbsp;", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _should_fix(html: str) -> bool:
    first = _first_line(html)
    if not first:
        return False
    first_txt = _strip_tags(first)
    return bool(PAT_ALBINO.search(first_txt))


def _remove_first_line(html: str) -> str:
    s = _normalize(html)
    lines = s.split("\n")
    if len(lines) <= 1:
        return ""
    new = "\n".join(lines[1:])
    return new.lstrip("\n")


@admin.action(description="(DRY) Ver quantos têm 'Albino Marks' na 1ª linha do conteudo_html")
def dry_contar_albino_marks_primeira_linha(modeladmin, request, queryset):
    total = 0
    exemplos = []

    for obj in queryset.iterator():
        html = getattr(obj, "conteudo_html", "") or ""
        if _should_fix(html):
            total += 1
            if len(exemplos) < 8:
                exemplos.append(f"pk={obj.pk}: {_first_line(html)!r}")

    if total == 0:
        messages.info(request, "Nenhum registro do conjunto selecionado precisa de ajuste.")
        return

    msg = f"Encontrados {total} registro(s) com 'Albino Marks' na 1ª linha."
    if exemplos:
        msg += " Exemplos: " + " | ".join(exemplos)
    messages.warning(request, msg)


@admin.action(description="APLICAR: remover a 1ª linha quando ela contém 'Albino Marks' (conteudo_html)")
def aplicar_remover_primeira_linha_albino_marks(modeladmin, request, queryset):
    if not request.user.is_superuser:
        messages.error(request, "Ação bloqueada: apenas superusuário pode executar esta limpeza.")
        return

    updated_pks = []
    checked = 0

    with transaction.atomic():
        for obj in queryset.iterator():
            checked += 1
            html = getattr(obj, "conteudo_html", "") or ""
            if not _should_fix(html):
                continue
            new_html = _remove_first_line(html)
            if new_html != html:
                obj.conteudo_html = new_html
                obj.save(update_fields=["conteudo_html"])
                updated_pks.append(obj.pk)

    if not updated_pks:
        messages.info(request, f"Nenhuma alteração necessária. Verificados {checked} registro(s).")
        return

    # Evita estourar o tamanho da mensagem do admin
    MAX_PKS_MSG = 40
    preview = ", ".join(map(str, updated_pks[:MAX_PKS_MSG]))
    extra = ""
    if len(updated_pks) > MAX_PKS_MSG:
        extra = f" ... (+{len(updated_pks) - MAX_PKS_MSG} pk(s))"

    messages.success(
        request,
        f"Concluído. Verificados {checked}. Alterados {len(updated_pks)}. PKs: {preview}{extra}"
    )

    # Lista completa vai para o terminal/log do servidor
    print(f"[AdminAction] PKs alterados ({len(updated_pks)}): {updated_pks}")


@admin.register(Artigo)
class ArtigoAdmin(admin.ModelAdmin):
    form = ArtigoForm

    search_fields = (
        "titulo", "slug", "autor__nome", "area__nome",
        "arquivo_pdf", "arquivo_word", "imagem_capa",
    )

    # ⚠️ Se seu model NÃO tiver 'area' e/ou 'views', remova do list_display
    list_display = ("titulo", "ordem", "autor", "area", "visivel", "publicado_em", "views")
    list_display_links = ("titulo",)

    list_filter = ("area", "autor", "visivel")
    search_fields = ("titulo", "slug", "autor__nome", "area__nome")
    ordering = ("ordem", "-publicado_em")

    readonly_fields = ("slug", "views")
    list_editable = ("ordem", "visivel")

    def status_arquivos(self, obj):
        def row(label, field):
            if not field or not getattr(field, "name", ""):
                return f"<li><b>{label}:</b> (vazio)</li>"
            name = field.name
            ok = default_storage.exists(name)
            badge = "✅ OK" if ok else "❌ FALTA"
            try:
                url = field.url
                link = f' — <a href="{url}" target="_blank">abrir</a>'
            except Exception:
                link = ""
            return f"<li><b>{label}:</b> {badge}<br><code>{name}</code>{link}</li>"

        html = "<ul>"
        html += row("PDF", obj.arquivo_pdf)
        html += row("DOCX", obj.arquivo_word)
        html += row("IMG", obj.imagem_capa)
        html += "</ul>"
        return format_html(html)

    status_arquivos.short_description = "Arquivos no storage"


    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        mensagens.informar_titulo_ajustado(request, obj.titulo)
        mensagens.sucesso_artigo_salvo(request)

        if not obj.visivel:
            mensagens.aviso_artigo_oculto(request)

    actions = [
        dry_contar_albino_marks_primeira_linha,
        aplicar_remover_primeira_linha_albino_marks,
    ]


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("id", "nome")
    search_fields = ("nome",)
    ordering = ("nome",)


@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display = ("id", "nome")
    search_fields = ("nome",)
    ordering = ("nome",)


@admin.register(AcessoUsuario)
class AcessoUsuarioAdmin(admin.ModelAdmin):
    change_list_template = "admin/A_Lei_no_NT/acessousuario/change_list.html"
    list_display = (
        "user",
        "termos_aceitos",
        "lgpd_aceita",
        "aceite_realizado_em",
        "habilitado_em",
        "atualizado_em",
    )
    list_filter = ("termos_aceitos", "lgpd_aceita")
    search_fields = ("user__username", "user__email", "user__first_name", "user__last_name")

    def get_urls(self):
        return [path("avisar-termos/", self.admin_site.admin_view(self.avisar_termos),
                     name="A_Lei_no_NT_acessousuario_avisar_termos")] + super().get_urls()

    def avisar_termos(self, request):
        if not self.has_change_permission(request):
            raise PermissionDenied
        saida, erros = StringIO(), StringIO()
        if request.method == "POST":
            try:
                call_command("avisar_alteracao_termos", enviar=True, stdout=saida, stderr=erros)
            except CommandError as exc:
                self.message_user(request, f"Não foi possível concluir todos os envios: {exc}", messages.ERROR)
            else:
                self.message_user(request, "Processamento de avisos concluído.", messages.SUCCESS)
            for linha in (saida.getvalue() + erros.getvalue()).splitlines():
                self.message_user(request, linha, messages.INFO)
            return redirect(reverse("admin:A_Lei_no_NT_acessousuario_changelist"))
        call_command("avisar_alteracao_termos", stdout=saida, stderr=erros)
        return render(request, "admin/A_Lei_no_NT/acessousuario/avisar_termos.html", {
            **self.admin_site.each_context(request), "opts": self.model._meta,
            "title": "Avisar sobre alteração dos termos", "resultado": saida.getvalue(),
            "avisos": erros.getvalue(),
        })
