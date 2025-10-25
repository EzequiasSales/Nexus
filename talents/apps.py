from django.apps import AppConfig


class TalentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'talents'

    def ready(self):
        # Carrega sinais para garantir criacao automatica de perfis
        from . import signals  # noqa: F401
        from . import patches  # noqa: F401
