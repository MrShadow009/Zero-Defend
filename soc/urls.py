from django.urls import path, re_path
from django.views.static import serve
from django.conf import settings
from core import views

urlpatterns = [
    path("api/login", views.signin),
    path("api/state", views.state),
    path("api/command", views.command),
    path("api/vault", views.vault),
    path("api/upload", views.upload),
    path("", views.home),
    re_path(
        r"^assets/(?P<path>[\w.\-]+)$",
        serve,
        {"document_root": settings.BASE_DIR / "dist/assets"},
    ),
]
