from django.urls import path

from . import views

urlpatterns = [
    path("", views.logar, name="logar"),
    path("cadastrar/", views.cadastrar, name="cadastrar"),
    path("logout/", views.sair, name="logout"),
    path("home/", views.home, name="home"),
    path("tudo/", views.tudo, name="tudo"),
    path("assumir/<int:chamado_id>/", views.assumir, name="assumir"),
    path("resposta/<int:chamado_id>/", views.resposta, name="resposta"),
    path("avaliacao/<int:chamado_id>/", views.avaliacao, name="avaliacao"),
    path("ver/", views.ver, name="ver"),
    path("ad_avaliacao/", views.ad_avaliacao, name="ad_avaliacao"),
]
