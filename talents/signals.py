from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile

User = get_user_model()


@receiver(post_save, sender=User)
def ensure_profile_exists(sender, instance, created, **kwargs):
    """
    Garante que todo colaborador possua um Profile associado.
    Mant??m os perfis existentes sem sobrescrever dados preenchidos.
    """
    if created:
        Profile.objects.get_or_create(user=instance)

