from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class DistributionCenter(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return f"{self.code} - {self.name}"


class Sector(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    distribution_center = models.ForeignKey(
        DistributionCenter,
        related_name="sectors",
        on_delete=models.CASCADE,
    )

    class Meta:
        unique_together = ("name", "distribution_center")
        ordering = ("distribution_center__code", "name")

    def __str__(self):
        return f"{self.name} ({self.distribution_center.code})"


class Profile(models.Model):
    ROLE_PATH = [
        "carga e descarga",
        "conferente",
        "adm 2",
        "adm 3",
        "analistajr",
        "pleno",
        "senior",
        "lider",
        "supervisor",
        "coordenador",
        "gerente",
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    dc = models.ForeignKey(
        DistributionCenter,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    role = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=120, blank=True)
    sectors = models.ManyToManyField(Sector, blank=True, related_name="profiles")
    is_leader = models.BooleanField(default=False)
    can_manage_all_dcs = models.BooleanField(default=False)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    avatar_url = models.URLField(blank=True)
    bio = models.TextField(blank=True)
    progress_points = models.PositiveIntegerField(default=0)

    def __str__(self):
        base = self.user.get_full_name() or self.user.username
        if self.dc:
            return f"{base} ({self.dc.code})"
        return base

    @property
    def hierarchy_rank(self) -> int:
        if self.role:
            normalized = self.role.strip().lower()
            if normalized in self.ROLE_PATH:
                return self.ROLE_PATH.index(normalized)
        return len(self.ROLE_PATH)

    def register_progress(
        self,
        amount: int,
        *,
        reason: str = "",
        created_by: User | None = None,
        event_type: str = "manual",
    ):
        """Aplica variacao de XP e registra evento para historico anti gamificacao."""
        new_total = max(self.progress_points + amount, 0)
        resolved_type = event_type
        valid_types = {
            ProgressEvent.TYPE_REWARD,
            ProgressEvent.TYPE_PENALTY,
            ProgressEvent.TYPE_MANUAL,
        }
        if resolved_type not in valid_types:
            resolved_type = ProgressEvent.TYPE_REWARD if amount > 0 else ProgressEvent.TYPE_PENALTY
        if amount == 0:
            resolved_type = ProgressEvent.TYPE_MANUAL

        event = ProgressEvent.objects.create(
            profile=self,
            created_by=created_by,
            amount=amount,
            reason=reason,
            event_type=resolved_type,
            resulting_points=new_total,
        )
        if new_total != self.progress_points:
            self.progress_points = new_total
            self.save(update_fields=["progress_points"])
        return event


class LeadershipAssignment(models.Model):
    """Vincula um lider aos colaboradores sob sua gestao direta."""

    leader = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="team_assignments",
    )
    member = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="leader_assignments",
    )
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delegated_assignments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("leader", "member")
        indexes = [
            models.Index(fields=("leader", "active")),
            models.Index(fields=("member", "active")),
        ]

    def __str__(self):
        return f"{self.leader.get_full_name() or self.leader.username} -> {self.member.get_full_name() or self.member.username}"


class ProgressEvent(models.Model):
    """Registra ganho ou perda de XP de um colaborador."""

    TYPE_REWARD = "reward"
    TYPE_PENALTY = "penalty"
    TYPE_MANUAL = "manual"
    EVENT_TYPES = (
        (TYPE_REWARD, "Recompensa"),
        (TYPE_PENALTY, "Penalidade"),
        (TYPE_MANUAL, "Manual"),
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="progress_events",
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="progress_events_created",
    )
    amount = models.IntegerField(help_text="Valor positivo ou negativo aplicado ao XP.")
    reason = models.CharField(max_length=255, blank=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default=TYPE_REWARD)
    resulting_points = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        sign = "+" if self.amount >= 0 else ""
        return f"{self.profile} {sign}{self.amount} XP"

    @property
    def is_reward(self) -> bool:
        return self.amount >= 0

    @property
    def display_type(self) -> str:
        return dict(self.EVENT_TYPES).get(self.event_type, "Manual")


class Skill(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="skill_images/", blank=True, null=True)

    class Meta:
        unique_together = ("name", "category")
        ordering = ("category", "name")

    def __str__(self):
        return f"{self.category} :: {self.name}"


SKILL_LEVEL_DESCRIPTIONS = {
    1: "Iniciante: conhece superficialmente a tarefa; precisa de orientacao.",
    2: "Aprendiz: executa com acompanhamento.",
    3: "Intermediario: executa sozinho com boa qualidade.",
    4: "Avancado: domina o processo e apoia colegas.",
    5: "Referencia: treina a equipe e resolve casos complexos.",
}

SKILL_LEVEL_CHOICES = [(i, f"N{i} - {SKILL_LEVEL_DESCRIPTIONS[i]}") for i in range(1, 6)]


class UserSkillLevel(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="skill_levels")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="user_levels")
    level = models.IntegerField(choices=SKILL_LEVEL_CHOICES, default=1)
    leader_rating = models.IntegerField(default=0)
    self_rating = models.IntegerField(default=0)
    feedback = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "skill")
        ordering = ("-updated_at",)

    def __str__(self):
        return f"{self.user} - {self.skill} ({self.level})"

    @property
    def level_description(self) -> str:
        return SKILL_LEVEL_DESCRIPTIONS.get(self.level, "")

    @property
    def leader_description(self) -> str:
        if self.leader_rating:
            return SKILL_LEVEL_DESCRIPTIONS.get(self.leader_rating, "")
        return ""


class Feedback(models.Model):
    POS_NEG = (("positivo", "Positivo"), ("negativo", "Negativo"))
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedbacks")
    leader = models.ForeignKey(User, on_delete=models.CASCADE, related_name="given_feedbacks")
    type = models.CharField(max_length=10, choices=POS_NEG)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.type} - {self.user}"


class DisciplinaryAction(models.Model):
    TYPES = (
        ("advertencia", "Advertencia"),
        ("suspensao", "Suspensao"),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    leader = models.ForeignKey(User, on_delete=models.CASCADE, related_name="applied_actions")
    type = models.CharField(max_length=20, choices=TYPES)
    reason = models.TextField()
    date = models.DateField(auto_now_add=True)
    active = models.BooleanField(default=True)
    penalty_points = models.IntegerField(default=5)

    def __str__(self):
        status = "ativa" if self.active else "inativa"
        return f"{self.type} - {self.user} ({status})"


class Training(models.Model):
    title = models.CharField(max_length=200)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    link = models.URLField()
    description = models.TextField(blank=True)

    def __str__(self):
        return self.title


class RecommendedTraining(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    training = models.ForeignKey(Training, on_delete=models.CASCADE)
    reason = models.CharField(max_length=200)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} -> {self.training}"


class Badge(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=120, blank=True)
    points = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class UserBadge(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="badges")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="awards")
    awarded_at = models.DateTimeField(auto_now_add=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ("profile", "badge")
        ordering = ("-awarded_at",)

    def __str__(self):
        return f"{self.profile} - {self.badge}"


class TalentOpening(models.Model):
    """Vagas internas para caçar referencias e potenciais promos."""

    PRIORITY_CHOICES = (
        ("alta", "Alta"),
        ("media", "Media"),
        ("baixa", "Baixa"),
    )
    STATUS_CHOICES = (
        ("mapeando", "Mapeando talentos"),
        ("entrevistando", "Em entrevistas"),
        ("encerrada", "Encerrada"),
    )

    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    distribution_center = models.ForeignKey(
        DistributionCenter,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="talent_openings",
    )
    sector = models.ForeignKey(
        Sector,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="talent_openings",
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.PROTECT,
        related_name="talent_openings",
    )
    desired_level = models.IntegerField(choices=SKILL_LEVEL_CHOICES, default=3)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="media")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="mapeando")
    deadline = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="talent_openings",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-priority", "status", "-created_at")

    def __str__(self):
        base = f"{self.title} - {self.skill.name}"
        if self.distribution_center:
            return f"{base} ({self.distribution_center.code})"
        return base

    @property
    def is_active(self) -> bool:
        return self.status != "encerrada" and (not self.deadline or self.deadline >= timezone.now().date())

    def mark_closed(self, *, by_user: User | None = None, reason: str = ""):
        self.status = "encerrada"
        self.updated_at = timezone.now()
        self.save(update_fields=["status", "updated_at"])
        if reason and getattr(self.created_by, "profile", None):
            self.created_by.profile.register_progress(
                5,
                reason=f"[Pipeline] {reason}",
                created_by=by_user or self.created_by,
                event_type=ProgressEvent.TYPE_REWARD,
            )
