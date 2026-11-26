import math

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Avaliacao, Chamado, Retorno, Usuario


# ---------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------
def cadastrar(request):
    erros = []

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        senha = request.POST.get("senha", "")
        confirmar = request.POST.get("confirmar", "")
        perfil = request.POST.get("perfil", "")

        # Validações
        if not username or not senha:
            erros.append("Preencha usuário e senha.")
        else:
            try:
                Usuario.username_validator(username)
            except ValidationError:
                erros.append("Usuário: use apenas letras, números e @ . + - _")
            if len(username) > 150:
                erros.append("Usuário deve ter no máximo 150 caracteres.")
            if Usuario.objects.filter(username__iexact=username).exists():
                erros.append("Esse nome de usuário já existe.")
            if senha != confirmar:
                erros.append("As senhas não conferem.")
            try:
                # Aplica as regras de AUTH_PASSWORD_VALIDATORS do settings.py
                validate_password(senha, user=Usuario(username=username))
            except ValidationError as e:
                erros.extend(e.messages)

        if perfil not in Usuario.Perfil.values:
            erros.append("Escolha um perfil válido.")

        if not erros:
            # create_user gera o hash: a senha nunca é salva em texto puro
            Usuario.objects.create_user(username=username, password=senha, perfil=perfil)
            messages.success(request, "Conta criada! Faça seu login.")
            return redirect("logar")

    return render(request, "cadastrar.html", {
        "erros": erros,
        "perfis": Usuario.Perfil.choices,
        "dados": request.POST,
    })


def logar(request):
    erros = []

    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username", "").strip(),
            password=request.POST.get("senha", ""),
        )
        if user is not None:
            login(request, user)  # cria a sessão
            return redirect("tudo" if user.is_dev else "home")
        erros.append("Usuário ou senha inválidos.")

    return render(request, "logar.html", {"erros": erros, "dados": request.POST})


@require_POST  # logout só por POST, protegido por CSRF
def sair(request):
    logout(request)
    return redirect("logar")


# ---------------------------------------------------------------
# Chamados
# ---------------------------------------------------------------
@login_required
def home(request):
    """Abertura de um novo chamado."""
    erros = []

    if request.method == "POST":
        chamado = Chamado(
            autor=request.user,  # o autor vem da sessão, nunca do formulário
            titulo=request.POST.get("titulo", "").strip(),
            descricao=request.POST.get("descricao", "").strip(),
        )
        try:
            chamado.full_clean()  # valida campos obrigatórios e tamanho máximo
        except ValidationError as e:
            erros = e.messages
        else:
            chamado.save()
            messages.success(request, f"Chamado #{chamado.pk} aberto com sucesso.")
            return redirect("tudo")

    return render(request, "home.html", {"erros": erros, "dados": request.POST})


@login_required
def tudo(request):
    """Dev vê todos os chamados; usuário vê apenas os próprios."""
    chamados = (
        Chamado.objects
        .select_related("autor", "responsavel", "avaliacao")
        .prefetch_related("retornos__autor")  # evita uma consulta por chamado
    )
    if not request.user.is_dev:
        chamados = chamados.filter(autor=request.user)

    return render(request, "tudo.html", {"chamados": chamados})


@login_required
@require_POST
def assumir(request, chamado_id):
    """Dev assume um chamado que ainda não tem responsável."""
    if not request.user.is_dev:
        return HttpResponseForbidden("Apenas desenvolvedores podem assumir chamados.")

    chamado = get_object_or_404(Chamado, pk=chamado_id)

    # O filtro e o update ocorrem em uma única operação:
    # se dois devs clicarem juntos, só um consegue assumir.
    alterados = (
        Chamado.objects
        .filter(pk=chamado.pk, responsavel__isnull=True)
        .exclude(status=Chamado.Status.RESOLVIDO)
        .update(responsavel=request.user, status=Chamado.Status.EM_ANDAMENTO)
    )
    if alterados:
        messages.success(request, f"Você assumiu o chamado #{chamado.pk}.")
    else:
        messages.error(request, "Esse chamado já foi assumido ou está resolvido.")

    return redirect("tudo")


@login_required
def resposta(request, chamado_id):
    """Resposta do dev a um chamado específico."""
    if not request.user.is_dev:
        return HttpResponseForbidden("Apenas desenvolvedores podem responder chamados.")

    chamado = get_object_or_404(Chamado, pk=chamado_id)
    erros = []

    if request.method == "POST":
        retorno = Retorno(
            chamado=chamado,
            autor=request.user,
            texto=request.POST.get("texto", "").strip(),
            feito="feito" in request.POST,  # checkbox só é enviado se marcado
        )
        try:
            retorno.full_clean()
        except ValidationError as e:
            erros = e.messages
        else:
            # Salva o retorno e o chamado juntos (ou nenhum dos dois)
            with transaction.atomic():
                retorno.save()
                chamado.responsavel = request.user
                if retorno.feito:
                    chamado.status = Chamado.Status.RESOLVIDO
                elif chamado.status == Chamado.Status.ABERTO:
                    chamado.status = Chamado.Status.EM_ANDAMENTO
                chamado.save(update_fields=["responsavel", "status"])
            messages.success(request, "Resposta enviada.")
            return redirect("tudo")

    return render(request, "resposta.html", {
        "chamado": chamado,
        "erros": erros,
        "dados": request.POST,
    })


# ---------------------------------------------------------------
# Avaliações
# ---------------------------------------------------------------
@login_required
def avaliacao(request):
    tudo=Avaliacao.objects.all()
    contexto = {
        "tudo": tudo,
    }
    return render(request, "avaliacao.html",contexto
                  )


@login_required
def ver(request):
    """Lista todas as avaliações registradas."""
    avaliacoes = Avaliacao.objects.select_related(
        "autor", "chamado", "chamado__responsavel"
    )
    return render(request, "ver.html", {"avaliacoes": avaliacoes})
@login_required
def ad_avaliacao(request):
    """O usuário adiciona a avaliação de um chamado seu."""
    # Só os chamados dele, resolvidos e ainda sem avaliação
    pendentes = Chamado.objects.filter(
        autor=request.user,
        status=Chamado.Status.RESOLVIDO,
        avaliacao__isnull=True,
    )
    erros = []

    if request.method == "POST":
        try:
            chamado = pendentes.get(pk=int(request.POST.get("chamado", "")))
            nota = float(request.POST.get("nota", "").replace(",", "."))
            if not math.isfinite(nota):
                raise ValueError
        except (ValueError, Chamado.DoesNotExist):
            erros.append("Escolha um chamado e informe uma nota de 0 a 10.")
        else:
            nova = Avaliacao(
                chamado=chamado,
                autor=request.user,
                nota=nota,
                comentario=request.POST.get("comentario", "").strip(),
            )
            try:
                nova.full_clean()
            except ValidationError as e:
                erros = e.messages
            else:
                nova.save()
                messages.success(request, "Avaliação publicada!")
                return redirect("ver")  # página que todos veem

    return render(request, "ad_avaliacao.html", {
        "chamados": pendentes,
        "erros": erros,
        "dados": request.POST,
    })