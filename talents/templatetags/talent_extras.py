from django import template

from ..models import Profile

register = template.Library()


@register.filter
def is_leader(user) -> bool:
    """
    Indica se o usuario possui perfil de lideranca.
    Evita excecoes caso o profile ainda nao exista.
    """
    if not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_staff", False):
        return True
    try:
        profile: Profile = user.profile  # type: ignore[attr-defined]
    except Profile.DoesNotExist:
        return False
    return bool(getattr(profile, "is_leader", False))


@register.filter
def get_item(mapping, key):
    """Permite acessar dicionarios no template com seguranca."""
    if isinstance(mapping, dict):
        return mapping.get(key, [])
    return []


@register.filter
def tooltip_text(description: str | None) -> str:
    """Normaliza texto de tooltip, removendo line breaks e fallback amigavel."""
    if description:
        return " ".join(str(description).split())
    return "Defina passos e criterios no admin para desbloqueio."
