from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import (
    AssignSkillForm,
    AwardBadgeForm,
    CollaboratorAssignmentForm,
    LeaderEvaluationFormSet,
    ProfileHeroForm,
    ProfileProgressForm,
    SectorQuickCreateForm,
)
from .models import Badge, DistributionCenter, Profile, Sector, Skill, UserBadge, UserSkillLevel
from .services.insights import (
    build_skill_tree,
    collaborator_skill_snapshot,
    badge_ranking,
    sector_heatmap,
    team_overview,
    xp_progress,
)
from .services.ranking import dc_competition, top5_by_dc, user_score


def _user_is_leader(user) -> bool:
    profile = getattr(user, "profile", None)
    return bool(profile and (profile.is_leader or profile.can_manage_all_dcs)) or user.is_staff


def home(request):
    competition = dc_competition()
    overall_average = 0
    if competition:
        overall_average = sum(competition.values()) / max(len(competition), 1)

    global_top = []
    skill_counts = {
        item["user_id"]: item["total"]
        for item in UserSkillLevel.objects.values("user_id").annotate(total=Count("id"))
    }
    participant_count = len(skill_counts)
    users = User.objects.select_related("profile", "profile__dc")
    for user in users:
        if not user.is_active:
            continue
        total_skills = skill_counts.get(user.id, 0)
        if total_skills == 0:
            continue
        global_top.append(
            {
                "user": user,
                "score": user_score(user),
                "dc": getattr(getattr(user, "profile", None), "dc", None),
                "total_skills": total_skills,
            }
        )
    global_top = sorted(global_top, key=lambda x: x["score"], reverse=True)[:5]
    tree_preview = build_skill_tree()[:3]
    badge_summary = badge_ranking()[:5]
    recent_badges = (
        UserBadge.objects.select_related("badge", "profile__user")
        .order_by("-awarded_at")[:6]
    )
    dc_total = DistributionCenter.objects.count()
    sector_spotlight = [
        {
            "name": row["name"],
            "code": row["distribution_center__code"],
            "total": row["total"],
        }
        for row in (
            Sector.objects.values("name", "distribution_center__code")
            .annotate(total=Count("profiles"))
            .order_by("-total", "name")[:5]
        )
    ]

    return render(
        request,
        "home.html",
        {
            "dc_competition": competition,
            "overall_average": round(overall_average, 1) if overall_average else 0,
            "global_top": global_top,
            "is_leader": _user_is_leader(request.user) if request.user.is_authenticated else False,
            "skill_tree_preview": tree_preview,
            "participant_count": participant_count,
            "badge_summary": badge_summary,
            "recent_badges": recent_badges,
            "dc_total": dc_total,
            "sector_spotlight": sector_spotlight,
        },
    )


@login_required
def leaderboard(request):
    profile = Profile.objects.filter(user=request.user).select_related("dc").first()
    top5 = []
    if profile and profile.dc:
        top5 = [{"user": u, "score": s} for u, s in top5_by_dc(profile.dc.id)]
    return render(
        request,
        "leaderboard.html",
        {"top5": top5, "profile": profile},
    )


@login_required
def my_profile(request):
    profile = Profile.objects.select_related("dc").prefetch_related("sectors").get(user=request.user)
    snapshot = collaborator_skill_snapshot(request.user)
    score = user_score(request.user)
    progress = xp_progress(profile)
    return render(
        request,
        "my_profile.html",
        {
            "profile": profile,
            "skills": [
                {
                    "skill": {
                        "name": usl.skill.name,
                        "category": usl.skill.category,
                    },
                    "level": usl.level,
                    "leader_rating": usl.leader_rating,
                    "self_rating": usl.self_rating,
                    "feedback": usl.feedback,
                    "level_description": usl.level_description,
                    "leader_description": usl.leader_description,
                }
                for usl in snapshot["all"]
            ],
            "score": score,
            "strengths": snapshot["strengths"],
            "opportunities": snapshot["opportunities"],
            "badges": snapshot["badges"],
            "progress": progress,
        },
    )


@login_required
def edit_profile(request):
    profile = Profile.objects.select_related("dc").prefetch_related("sectors").get(user=request.user)
    form = ProfileHeroForm(
        request.POST or None,
        request.FILES or None,
        instance=profile,
        dc=profile.dc,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perfil atualizado no Nexus!")
        return redirect("my_profile")

    return render(
        request,
        "edit_profile.html",
        {
            "form": form,
            "profile": profile,
        },
    )


@login_required
@user_passes_test(_user_is_leader)
def team_dashboard(request):
    profile = Profile.objects.filter(user=request.user).select_related("dc").first()
    if profile is None:
        profile = Profile.objects.create(user=request.user)
    overview = team_overview(profile.dc if profile else None)
    dc_top5 = []
    if profile and profile.dc:
        dc_top5 = [{"user": u, "score": s} for u, s in top5_by_dc(profile.dc.id)]

    team_size = len(overview)
    average_score = 0
    pending_trainings = 0
    if team_size:
        average_score = sum(item["score"] for item in overview) / team_size
        pending_trainings = sum(len(item["pending_trainings"]) for item in overview)

    sector_form = SectorQuickCreateForm(
        request.POST if request.method == "POST" and "create_sector" in request.POST else None
    )
    if profile and profile.dc and not sector_form.is_bound:
        sector_form.initial.setdefault("distribution_center", profile.dc.id)
    progress_form = ProfileProgressForm(
        request.POST if request.method == "POST" and "update_progress" in request.POST else None,
        instance=profile,
    )

    if request.method == "POST":
        if "create_sector" in request.POST and sector_form is not None:
            if sector_form.is_valid():
                sector = sector_form.save()
                messages.success(request, f"Setor {sector.name} criado para {sector.distribution_center.code}.")
                return redirect("team_dashboard")
        elif "update_progress" in request.POST and progress_form is not None:
            if progress_form.is_valid():
                progress_form.save()
                messages.success(request, "Progresso do lider atualizado.")
                return redirect("team_dashboard")

    heatmap = sector_heatmap(profile.dc if profile else None)
    badge_summary = badge_ranking(profile.dc if profile else None)[:5]

    return render(
        request,
        "team_dashboard.html",
        {
            "profile": profile,
            "team_overview": overview,
            "dc_top5": dc_top5,
            "team_size": team_size,
            "average_score": round(average_score, 1) if team_size else 0,
            "pending_trainings": pending_trainings,
            "sector_form": sector_form,
            "progress_form": progress_form,
            "heatmap": heatmap,
            "badge_summary": badge_summary,
        },
    )


@login_required
@user_passes_test(_user_is_leader)
def evaluate_collaborator(request, user_id):
    leader_profile = Profile.objects.filter(user=request.user).select_related("dc").first()
    collaborator = get_object_or_404(User.objects.select_related("profile", "profile__dc"), pk=user_id)
    collaborator_profile = getattr(collaborator, "profile", None)
    if collaborator_profile is None:
        collaborator_profile = Profile.objects.create(user=collaborator)
        collaborator.profile = collaborator_profile
    collaborator_dc_id = getattr(collaborator_profile, "dc_id", None)

    can_manage_all = bool(
        request.user.is_staff
        or (leader_profile and leader_profile.can_manage_all_dcs)
    )

    if (
        not can_manage_all
        and leader_profile
        and leader_profile.dc
        and collaborator_dc_id != leader_profile.dc_id
    ):
        messages.error(request, "Voce so pode avaliar colaboradores do seu proprio centro.")
        return redirect("team_dashboard")

    available_skills = Skill.objects.exclude(user_levels__user=collaborator)
    assign_form = AssignSkillForm(
        request.POST if request.method == "POST" and "assign_skill" in request.POST else None,
        available_skills=available_skills,
    )

    formset = LeaderEvaluationFormSet(
        request.POST if request.method == "POST" and "save_evaluations" in request.POST else None,
        instance=collaborator,
    )

    assignment_allowed = can_manage_all or request.user.is_staff
    assignment_form = CollaboratorAssignmentForm(
        request.POST if request.method == "POST" and "update_assignment" in request.POST else None,
        instance=collaborator_profile,
    )
    badge_form = AwardBadgeForm(
        request.POST if request.method == "POST" and "award_badge" in request.POST else None,
    )
    if not badge_form.is_bound:
        badge_form.fields["badge"].queryset = Badge.objects.all().order_by("name")

    if request.method == "POST":
        if "assign_skill" in request.POST:
            if assign_form.is_valid():
                skill = assign_form.cleaned_data["skill"]
                level = assign_form.cleaned_data["level"]
                self_rating = assign_form.cleaned_data.get("self_rating") or level
                UserSkillLevel.objects.update_or_create(
                    user=collaborator,
                    skill=skill,
                    defaults={
                        "level": level,
                        "self_rating": self_rating,
                        "leader_rating": 0,
                    },
                )
                messages.success(request, f"Skill {skill.name} adicionada para {collaborator.get_full_name() or collaborator.username}.")
                return redirect(reverse("evaluate_collaborator", kwargs={"user_id": collaborator.id}))
        elif "save_evaluations" in request.POST:
            if formset.is_valid():
                formset.save()
                messages.success(request, "Avaliacoes atualizadas com sucesso.")
                return redirect("team_dashboard")
        elif "update_assignment" in request.POST and assignment_allowed:
            if assignment_form.is_valid():
                assignment_form.save()
                messages.success(request, "Filial e setores atualizados para o colaborador.")
                return redirect(reverse("evaluate_collaborator", kwargs={"user_id": collaborator.id}))
        elif "award_badge" in request.POST:
            if badge_form.is_valid():
                badge = badge_form.cleaned_data["badge"]
                notes = badge_form.cleaned_data.get("notes", "")
                award, created = UserBadge.objects.get_or_create(
                    profile=collaborator_profile,
                    badge=badge,
                    defaults={"notes": notes},
                )
                if not created and notes:
                    award.notes = notes
                    award.save(update_fields=["notes"])
                messages.success(
                    request,
                    f"Badge {badge.name} {'atribuida' if created else 'atualizada'} para {collaborator.get_full_name() or collaborator.username}.",
                )
                return redirect(reverse("evaluate_collaborator", kwargs={"user_id": collaborator.id}))

    snapshot = collaborator_skill_snapshot(collaborator)

    return render(
        request,
        "evaluate_collaborator.html",
        {
            "collaborator": collaborator,
            "formset": formset,
            "assign_form": assign_form,
            "assignment_form": assignment_form,
            "assignment_allowed": assignment_allowed,
            "badge_form": badge_form,
            "snapshot": snapshot,
            "score": user_score(collaborator),
        },
    )


@login_required
def skill_catalog(request):
    tree = build_skill_tree()
    return render(
        request,
        "skill_tree.html",
        {
            "tree": tree,
        },
    )
