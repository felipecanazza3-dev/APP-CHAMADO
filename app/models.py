from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Usuario(AbstractUser):
    """Usuário único do sistema. Senha, username etc. vêm do AbstractUser."""

    class Perfil(models.TextChoices):
        USER = "USER", "Usuário"
        DEV = "DEV", "Desenvolvedor"

    perfil = models.CharField(max_length=4, choices=Perfil.choices, default=Perfil.USER)

    @property
    def is_dev(self):
        return self.perfil == self.Perfil.DEV


class Chamado(models.Model):
    class Status(models.TextChoices):
        ABERTO = "ABERTO", "Aberto"
        EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
        RESOLVIDO = "RESOLVIDO", "Resolvido"

    # Quem abriu o chamado
    autor = models.ForeignKey(
        Usuario, on_delete=models.CASCADE, related_name="chamados_abertos"
    )
    # Dev que está atendendo (opcional). Se o dev for excluído, o chamado permanece.
    responsavel = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chamados_atendidos",
    )
    titulo = models.CharField("título", max_length=150)
    descricao = models.TextField("descrição")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ABERTO)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]  # mais recentes primeiro

    def __str__(self):
        return f"#{self.pk} - {self.titulo}"


class Retorno(models.Model):
    """Resposta registrada em um chamado."""

    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE, related_name="retornos")
    autor = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="retornos")
    texto = models.TextField()
    feito = models.BooleanField(default=False)  # True = problema resolvido
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["criado_em"]  # ordem cronológica

    def __str__(self):
        return f"Retorno no chamado #{self.chamado_id}"


class Avaliacao(models.Model):
    # OneToOne: cada chamado pode ter no máximo uma avaliação
    chamado = models.OneToOneField(Chamado, on_delete=models.CASCADE, related_name="avaliacao")
    autor = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="avaliacoes")
    comentario = models.TextField("comentário")
    nota = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(10)])

    class Meta:
        verbose_name = "avaliação"
        verbose_name_plural = "avaliações"
        ordering = ["-id"]

    def __str__(self):
        return f"Nota {self.nota} - chamado #{self.chamado_id}"
