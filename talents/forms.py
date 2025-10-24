from django import forms
from django.contrib.auth import get_user_model
from django.forms import inlineformset_factory

from .models import (
    Badge,
    Profile,
    Sector,
    Skill,
    SKILL_LEVEL_DESCRIPTIONS,
    UserBadge,
    UserSkillLevel,
)

User = get_user_model()


def _control_class(extra=""):
    base = "mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-100"
    return f"{base} {extra}".strip()


LEADER_RATING_CHOICES = [(0, "0 - Ainda nao avaliado")] + [
    (i, f"{i} - {SKILL_LEVEL_DESCRIPTIONS[i]}") for i in range(1, 6)
]


class AssignSkillForm(forms.Form):
    """Formulario para lideres associarem uma nova skill ao colaborador."""

    skill = forms.ModelChoiceField(
        queryset=Skill.objects.order_by("category", "name"),
        label="Skill",
    )
    level = forms.TypedChoiceField(
        coerce=int,
        choices=[(i, f"{i} - {SKILL_LEVEL_DESCRIPTIONS[i]}") for i in range(1, 6)],
        label="Nivel informado pelo colaborador",
        initial=1,
    )
    self_rating = forms.TypedChoiceField(
        coerce=int,
        choices=[(i, f"{i} - {SKILL_LEVEL_DESCRIPTIONS.get(i, '')}") for i in range(0, 6)],
        label="Autoavaliacao registrada",
        required=False,
        initial=0,
    )

    def __init__(self, *args, **kwargs):
        available_skills = kwargs.pop("available_skills", None)
        super().__init__(*args, **kwargs)
        self.fields["skill"].widget.attrs.update({"class": _control_class()})
        self.fields["level"].widget.attrs.update({"class": _control_class()})
        self.fields["self_rating"].widget.attrs.update({"class": _control_class()})

        if available_skills is not None:
            self.fields["skill"].queryset = available_skills.order_by("category", "name")


LeaderEvaluationFormSet = inlineformset_factory(
    parent_model=User,
    model=UserSkillLevel,
    fields=("leader_rating", "feedback"),
    extra=0,
    can_delete=False,
    widgets={
        "leader_rating": forms.Select(
            choices=LEADER_RATING_CHOICES,
            attrs={
                "class": _control_class(),
            },
        ),
        "feedback": forms.Textarea(
            attrs={
                "rows": 2,
                "class": _control_class(),
                "placeholder": "Feedback do lider",
            },
        ),
    },
)


class ProfileHeroForm(forms.ModelForm):
    """Permite que o colaborador personalize o avatar e narrativa."""

    def __init__(self, *args, **kwargs):
        dc = kwargs.pop("dc", None)
        super().__init__(*args, **kwargs)
        if dc is not None:
            self.fields["sectors"].queryset = Sector.objects.filter(distribution_center=dc)
        else:
            self.fields["sectors"].queryset = Sector.objects.all()

    class Meta:
        model = Profile
        fields = (
            "avatar",
            "avatar_url",
            "bio",
            "role",
            "department",
            "sectors",
        )
        widgets = {
            "bio": forms.Textarea(
                attrs={
                    "rows": 3,
                    "class": _control_class(),
                    "placeholder": "Conte sua historia ou miss??o dentro do Nexus.",
                }
            ),
            "role": forms.TextInput(attrs={"class": _control_class()}),
            "department": forms.TextInput(attrs={"class": _control_class()}),
            "sectors": forms.SelectMultiple(attrs={"class": _control_class("h-36")}),
            "avatar_url": forms.URLInput(attrs={"class": _control_class()}),
        }


class ProfileProgressForm(forms.ModelForm):
    """Formulario rapido para lideres ajustarem progressao e pontos."""

    class Meta:
        model = Profile
        fields = ("progress_points", "can_manage_all_dcs")
        widgets = {
            "progress_points": forms.NumberInput(
                attrs={"class": _control_class(), "min": 0}
            ),
        }


class AwardBadgeForm(forms.ModelForm):
    """Permite conceder conquistas e medalhas."""

    class Meta:
        model = UserBadge
        fields = ("badge", "notes")
        widgets = {
            "badge": forms.Select(attrs={"class": _control_class()}),
            "notes": forms.TextInput(
                attrs={
                    "class": _control_class(),
                    "placeholder": "Motivo ou contexto da conquista",
                }
            ),
        }


class SectorQuickCreateForm(forms.ModelForm):
    """Facilita cadastrar setores rapidamente pelo painel do lider."""

    class Meta:
        model = Sector
        fields = ("name", "description", "distribution_center")
        widgets = {
            "name": forms.TextInput(attrs={"class": _control_class()}),
            "description": forms.Textarea(
                attrs={"rows": 2, "class": _control_class(), "placeholder": "Escopo do setor"}
            ),
            "distribution_center": forms.Select(attrs={"class": _control_class()}),
        }


class CollaboratorAssignmentForm(forms.ModelForm):
    """Gerencia relacionamento colaborador x filial/setores."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        dc_field = self.fields["dc"]
        sectors_field = self.fields["sectors"]
        current_dc = None
        if "dc" in self.data and self.data["dc"]:
            try:
                current_dc = int(self.data.get("dc"))
            except (TypeError, ValueError):
                current_dc = None
        elif self.instance and getattr(self.instance, "dc_id", None):
            current_dc = self.instance.dc_id
        if current_dc:
            sectors_field.queryset = Sector.objects.filter(distribution_center_id=current_dc)
        else:
            sectors_field.queryset = Sector.objects.all()
        dc_field.widget.attrs.update({"class": _control_class()})
        sectors_field.widget.attrs.update({"class": _control_class("h-36")})

    class Meta:
        model = Profile
        fields = ("dc", "sectors")

