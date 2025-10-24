from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from talents import web_views

urlpatterns = [
    # Paginas principais
    path('', web_views.home, name='home'),

    # Autenticacao
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Secoes do sistema
    path('leaderboard/', web_views.leaderboard, name='leaderboard'),
    path('me/', web_views.my_profile, name='my_profile'),

    # Painel Admin
    path('admin/', admin.site.urls),

    # API e documentacao Swagger
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/', include('talents.urls')),

    # Rotas adicionais do app web
    path('', include('talents.web_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
