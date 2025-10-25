from django import forms
from django.contrib.auth import get_user_model
from django.forms import inlineformset_factory

from .models import (
    Badge,
    LeadershipAssignment,
    Profile,
    ProgressEvent,
    Sector,
    Skill,
    SKILL_LEVEL_DESCRIPTIONS,
    SKILL_LEVEL_CHOICES,
    TalentOpening,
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


class SkillCreationForm(forms.ModelForm):
    """Formulario para lideres criarem novas skills direto do painel."""

    class Meta:
        model = Skill
        fields = ("category", "name", "description", "image")
        widgets = {
            "category": forms.TextInput(attrs={"class": _control_class()}),
            "name": forms.TextInput(attrs={"class": _control_class()}),
            "description": forms.Textarea(
                attrs={
                    "rows": 3,
                    "class": _control_class(),
                    "placeholder": "Detalhe a competencia e como sera avaliada",
                }
            ),
            "image": forms.ClearableFileInput(attrs={"class": _control_class()}),
        }


class TalentOpeningQuickForm(forms.ModelForm):
    """Form simplificado para registrar oportunidades de talento."""

    def __init__(self, *args, **kwargs):
        profile = kwargs.pop("profile", None)
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "h-10" if isinstance(field.widget, forms.Select) else ""
            field.widget.attrs.update({"class": _control_class(css)})
        if profile and profile.dc:
            self.fields["distribution_center"].initial = profile.dc
            self.fields["sector"].queryset = Sector.objects.filter(distribution_center=profile.dc)
        else:
            self.fields["sector"].queryset = Sector.objects.all()

    class Meta:
        model = TalentOpening
        fields = (
            "title",
            "distribution_center",
            "sector",
            "skill",
            "desired_level",
            "priority",
            "deadline",
            "notes",
        )
        widgets = {
            "notes": forms.Textarea(
                attrs={
                    "rows": 2,
                    "class": _control_class(),
                    "placeholder": "Contextualize o desafio, squad ou certificado desejado",
                }
            ),
            "deadline": forms.DateInput(attrs={"type": "date", "class": _control_class()}),
        }


class TeamDelegationForm(forms.Form):
    """Permite delegar colaboradores para lideres responsaveis."""

    member = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label="Colaborador",
    )
    leader = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label="Lider destino",
    )
    notes = forms.CharField(
        required=False,
        label="Observacoes",
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "class": _control_class(),
                "placeholder": "Compartilhe contexto da mudanca (opcional)",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        request_profile = kwargs.pop("request_profile", None)
        super().__init__(*args, **kwargs)
        self.request_profile = request_profile
        self.fields["member"].widget.attrs.update({"class": _control_class()})
        self.fields["leader"].widget.attrs.update({"class": _control_class()})

        dc = getattr(request_profile, "dc", None)
        can_manage_all = bool(getattr(request_profile, "can_manage_all_dcs", False))

        base_qs = (
            User.objects.select_related("profile", "profile__dc")
            .filter(is_active=True, profile__isnull=False)
        )
        members = base_qs
        leaders = base_qs.filter(profile__is_leader=True)
        if dc and not can_manage_all:
            members = members.filter(profile__dc=dc)
            leaders = leaders.filter(profile__dc=dc)

        if request_profile and not can_manage_all:
            allowed_ids = []
            for user in members:
                profile = getattr(user, "profile", None)
                if profile is None:
                    continue
                if user.id == request_profile.user_id:
                    continue
                if profile.hierarchy_rank > request_profile.hierarchy_rank:
                    allowed_ids.append(user.id)
            members = members.filter(id__in=allowed_ids) if allowed_ids else members.none()

        self.fields["member"].queryset = members.order_by("first_name", "last_name", "username")
        self.fields["leader"].queryset = leaders.order_by("first_name", "last_name", "username")

    def save(self, *, created_by: User):
        member = self.cleaned_data["member"]
        leader = self.cleaned_data["leader"]
        notes = self.cleaned_data.get("notes", "")

        LeadershipAssignment.objects.filter(member=member, active=True).exclude(leader=leader).update(active=False)
        assignment, created = LeadershipAssignment.objects.update_or_create(
            leader=leader,
            member=member,
            defaults={"active": True, "created_by": created_by},
        )
        member_profile = getattr(member, "profile", None)
        if member_profile is None:
            member_profile = Profile.objects.create(user=member)

        if notes:
            ProgressEvent.objects.create(
                profile=member_profile,
                created_by=created_by,
                amount=0,
                reason=f"[Delegacao] {notes}",
                event_type=ProgressEvent.TYPE_MANUAL,
                resulting_points=member_profile.progress_points,
            )
        return assignment


class ProgressAdjustmentForm(forms.Form):
    """Aplica premiacoes ou penalidades convertidas em XP."""

    adjustment_type = forms.ChoiceField(
        choices=ProgressEvent.EVENT_TYPES,
        label="Tipo de ajuste",
        widget=forms.Select(attrs={"class": _control_class()}),
    )
    amount = forms.IntegerField(
        min_value=1,
        label="Valor (XP)",
        widget=forms.NumberInput(attrs={"class": _control_class()}),
        help_text="Informe o total de pontos a somar ou remover.",
    )
    reason = forms.CharField(
        label="Justificativa",
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "class": _control_class(),
                "placeholder": "Registre o motivo da premiacao ou penalidade",
            }
        ),
    )

    def apply(self, profile: Profile, *, created_by: User):
        event_type = self.cleaned_data["adjustment_type"]
        amount = self.cleaned_data["amount"]
        reason = self.cleaned_data["reason"]
        delta = amount if event_type == ProgressEvent.TYPE_REWARD else -amount
        return profile.register_progress(
            delta,
            reason=reason,
            created_by=created_by,
            event_type=event_type,
        )

