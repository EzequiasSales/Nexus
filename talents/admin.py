from django.contrib import admin

from .models import (
    Badge,
    DisciplinaryAction,
    DistributionCenter,
    Feedback,
    LeadershipAssignment,
    Profile,
    ProgressEvent,
    RecommendedTraining,
    Sector,
    Skill,
    TalentOpening,
    Training,
    UserBadge,
    UserSkillLevel,
)

admin.site.site_header = "Nexus • Painel Corporativo"
admin.site.site_title = "Nexus Gestão de Talentos"
admin.site.index_title = "Governança de skills e recrutamento"


class SectorInline(admin.TabularInline):
    model = Sector
    extra = 1


@admin.register(DistributionCenter)
class DCAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "sector_count")
    search_fields = ("code", "name")
    inlines = [SectorInline]

    def sector_count(self, obj):
        return obj.sectors.count()

    sector_count.short_description = "Setores"


class UserBadgeInline(admin.TabularInline):
    model = UserBadge
    extra = 0
    autocomplete_fields = ("badge",)
    readonly_fields = ("awarded_at",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "dc",
        "department",
        "role",
        "is_leader",
        "can_manage_all_dcs",
    )
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "role",
        "department",
    )
    list_filter = ("dc", "is_leader", "can_manage_all_dcs", "sectors")
    autocomplete_fields = ("dc", "sectors")
    readonly_fields = ("hierarchy_rank",)
    inlines = [UserBadgeInline]
    fieldsets = (
        (
            "Informacoes basicas",
            {
                "fields": (
                    "user",
                    "dc",
                    "role",
                    "department",
                    "sectors",
                )
            },
        ),
        (
            "Perfil",
            {
                "fields": (
                    "avatar",
                    "avatar_url",
                    "bio",
                    "progress_points",
                )
            },
        ),
        (
            "Lideranca",
            {
                "fields": (
                    "is_leader",
                    "can_manage_all_dcs",
                    "hierarchy_rank",
                )
            },
        ),
    )


@admin.register(Sector)
class SectorAdmin(admin.ModelAdmin):
    list_display = ("name", "distribution_center")
    search_fields = ("name", "distribution_center__name", "distribution_center__code")
    list_filter = ("distribution_center",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category")
    search_fields = ("name", "category")
    list_filter = ("category",)


@admin.register(UserSkillLevel)
class USLAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "skill",
        "level",
        "leader_rating",
        "self_rating",
        "updated_at",
    )
    list_filter = ("skill__category", "level", "leader_rating")
    search_fields = ("user__username", "skill__name")
    autocomplete_fields = ("user", "skill")
    readonly_fields = ("level_description", "leader_description")


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("user", "leader", "type", "created_at")
    list_filter = ("type",)
    search_fields = ("user__username", "leader__username", "message")
    autocomplete_fields = ("user", "leader")


@admin.register(DisciplinaryAction)
class DiscAdmin(admin.ModelAdmin):
    list_display = ("user", "leader", "type", "active", "penalty_points", "date")
    list_filter = ("type", "active")
    search_fields = ("user__username", "leader__username", "reason")
    autocomplete_fields = ("user", "leader")


@admin.register(Training)
class TrainingAdmin(admin.ModelAdmin):
    list_display = ("title", "skill")
    list_filter = ("skill__category",)
    search_fields = ("title", "description")
    autocomplete_fields = ("skill",)


@admin.register(RecommendedTraining)
class RecTrainingAdmin(admin.ModelAdmin):
    list_display = ("user", "training", "reason", "completed", "created_at")
    list_filter = ("completed",)
    search_fields = ("user__username", "training__title", "reason")
    autocomplete_fields = ("user", "training")


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ("name", "points")
    search_fields = ("name",)


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ("profile", "badge", "awarded_at")
    search_fields = ("profile__user__username", "badge__name")
    autocomplete_fields = ("profile", "badge")


@admin.register(LeadershipAssignment)
class LeadershipAssignmentAdmin(admin.ModelAdmin):
    list_display = ("leader", "member", "active", "created_at")
    list_filter = ("active",)
    search_fields = (
        "leader__username",
        "leader__first_name",
        "leader__last_name",
        "member__username",
        "member__first_name",
        "member__last_name",
    )
    autocomplete_fields = ("leader", "member", "created_by")


@admin.register(ProgressEvent)
class ProgressEventAdmin(admin.ModelAdmin):
    list_display = ("profile", "amount", "event_type", "resulting_points", "created_at", "created_by")
    list_filter = ("event_type", "created_at")
    search_fields = ("profile__user__username", "reason")
    autocomplete_fields = ("profile", "created_by")


@admin.register(TalentOpening)
class TalentOpeningAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "skill",
        "desired_level",
        "priority",
        "status",
        "distribution_center",
        "deadline",
    )
    list_filter = ("priority", "status", "distribution_center", "skill__category")
    search_fields = ("title", "description", "notes")
    autocomplete_fields = ("distribution_center", "sector", "skill", "created_by")
