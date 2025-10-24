from django.contrib.auth.models import User
from django.db import models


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


class Skill(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    description = models.TextField(blank=True)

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


class UserSkillLevel(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="skill_levels")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="user_levels")
    level = models.IntegerField(
        choices=[(i, f"{i} - {SKILL_LEVEL_DESCRIPTIONS[i]}") for i in range(1, 6)],
        default=1,
    )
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
