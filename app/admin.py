from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Avaliacao, Chamado, Retorno, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Herda de UserAdmin para a senha continuar sendo salva com hash."""

    list_display = ("username", "email", "perfil", "is_staff")
    list_filter = ("perfil", "is_staff", "is_active")
    # Acrescenta o campo "perfil" nas telas de edição e de criação
    fieldsets = UserAdmin.fieldsets + (("Help Desk", {"fields": ("perfil",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Help Desk", {"fields": ("perfil",)}),)


@admin.register(Chamado)
class ChamadoAdmin(admin.ModelAdmin):
    list_display = ("id", "titulo", "autor", "responsavel", "status", "criado_em")
    list_filter = ("status", "criado_em")
    search_fields = ("titulo", "descricao", "autor__username")


@admin.register(Retorno)
class RetornoAdmin(admin.ModelAdmin):
    list_display = ("id", "chamado", "autor", "feito", "criado_em")
    list_filter = ("feito",)


@admin.register(Avaliacao)
class AvaliacaoAdmin(admin.ModelAdmin):
    list_display = ("id", "chamado", "autor", "nota")
