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
    SectorQuickCreateForm,
    SkillCreationForm,
    TalentOpeningQuickForm,
    TeamDelegationForm,
    ProgressAdjustmentForm,
)
from .models import (
    Badge,
    DistributionCenter,
    LeadershipAssignment,
    Profile,
    ProgressEvent,
    RecommendedTraining,
    Sector,
    Skill,
    TalentOpening,
    UserBadge,
    UserSkillLevel,
)
from .services.insights import (
    build_skill_tree,
    collaborator_skill_snapshot,
    badge_ranking,
    sector_heatmap,
    xp_progress,
)
from .services.ranking import dc_competition, top5_by_dc, user_score


def _user_is_leader(user) -> bool:
    profile = getattr(user, "profile", None)
    return bool(profile and (profile.is_leader or profile.can_manage_all_dcs)) or user.is_staff


def home(request):
    if not request.user.is_authenticated:
        return redirect("login")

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
    pipeline_preview = (
        TalentOpening.objects.select_related("skill", "distribution_center")
        .filter(status__in=["mapeando", "entrevistando"])
        .order_by("-priority", "deadline", "title")[:3]
    )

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
            "pipeline_preview": pipeline_preview,
        },
    )


@login_required
def leaderboard(request):
    profile = Profile.objects.filter(user=request.user).select_related("dc").first()
    selected_dc_id = request.GET.get("dc") or (profile.dc_id if profile and profile.dc else None)
    selected_dc = None
    top5 = []
    if selected_dc_id:
        selected_dc = DistributionCenter.objects.filter(pk=selected_dc_id).first()
        if selected_dc:
            top5 = [{"user": u, "score": s} for u, s in top5_by_dc(selected_dc.id)]

    global_top = []
    skill_counts = {
        row["user_id"]: row["total"]
        for row in UserSkillLevel.objects.values("user_id").annotate(total=Count("id"))
    }
    users = User.objects.select_related("profile", "profile__dc")
    for user in users:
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
    global_top = sorted(global_top, key=lambda x: x["score"], reverse=True)[:20]
    dc_scores = dc_competition()
    dcs = DistributionCenter.objects.all().order_by("code")
    return render(
        request,
        "leaderboard.html",
        {
            "top5": top5,
            "profile": profile,
            "selected_dc": selected_dc,
            "dcs": dcs,
            "dc_scores": dc_scores,
            "global_top": global_top,
        },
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

    assignments = (
        LeadershipAssignment.objects.filter(leader=request.user, active=True)
        .select_related("member__profile", "member__profile__dc")
        .prefetch_related("member__skill_levels__skill")
        .order_by("member__first_name", "member__last_name", "member__username")
    )

    overview = []
    for link in assignments:
        member = link.member
        member_profile = getattr(member, "profile", None)
        if member_profile is None:
            member_profile = Profile.objects.create(user=member)
            member.profile = member_profile
        skill_info = collaborator_skill_snapshot(member)
        trainings = (
            RecommendedTraining.objects.filter(user=member, completed=False)
            .select_related("training")
        )
        overview.append(
            {
                "user": member,
                "profile": member_profile,
                "score": user_score(member),
                "total_skills": len(skill_info["all"]),
                "strengths": skill_info["strengths"],
                "opportunities": skill_info["opportunities"],
                "pending_trainings": list(trainings),
                "badges": skill_info["badges"],
                "assignment": link,
                "skill_levels": {
                    usl.skill_id: (usl.leader_rating or usl.level or usl.self_rating)
                    for usl in member.skill_levels.all()
                },
            }
        )

    dc_top5 = [
        {"user": item["user"], "score": item["score"]}
        for item in sorted(overview, key=lambda entry: entry["score"], reverse=True)[:5]
    ]

    team_size = len(overview)
    average_score = 0
    pending_trainings = 0
    if team_size:
        average_score = sum(item["score"] for item in overview) / team_size
        pending_trainings = sum(len(item["pending_trainings"]) for item in overview)
    team_xp_total = sum(item["profile"].progress_points for item in overview)

    sector_form = SectorQuickCreateForm(
        request.POST if request.method == "POST" and "create_sector" in request.POST else None
    )
    if profile and profile.dc and not sector_form.is_bound:
        sector_form.initial.setdefault("distribution_center", profile.dc.id)
    skill_form = SkillCreationForm(
        data=request.POST if request.method == "POST" and "create_skill" in request.POST else None,
        files=request.FILES if request.method == "POST" and "create_skill" in request.POST else None,
    )

    can_delegate = False
    delegation_form = None
    if profile:
        coordinator_rank = Profile.ROLE_PATH.index("coordenador")
        can_delegate = bool(
            profile.can_manage_all_dcs or profile.hierarchy_rank >= coordinator_rank
        )
        if can_delegate:
            delegation_form = TeamDelegationForm(
                data=request.POST if request.method == "POST" and "delegate_member" in request.POST else None,
                request_profile=profile,
            )
    opening_form = TalentOpeningQuickForm(
        data=request.POST if request.method == "POST" and "create_opening" in request.POST else None,
        profile=profile,
    )

    if request.method == "POST":
        if "create_sector" in request.POST and sector_form is not None:
            if sector_form.is_valid():
                sector = sector_form.save()
                messages.success(request, f"Setor {sector.name} criado para {sector.distribution_center.code}.")
                return redirect("team_dashboard")
        elif "create_skill" in request.POST:
            if skill_form.is_valid():
                skill = skill_form.save()
                messages.success(
                    request,
                    f"Skill {skill.name} adicionada em {skill.category}.",
                )
                return redirect("team_dashboard")
            else:
                messages.error(request, "Revise os campos da nova skill antes de salvar.")
        elif "delegate_member" in request.POST and can_delegate and delegation_form is not None:
            if delegation_form.is_valid():
                assignment = delegation_form.save(created_by=request.user)
                messages.success(
                    request,
                    f"{assignment.member.get_full_name() or assignment.member.username} agora responde para {assignment.leader.get_full_name() or assignment.leader.username}.",
                )
                return redirect("team_dashboard")
            else:
                messages.error(request, "Nao foi possivel delegar o colaborador. Confira os campos informados.")
        elif "create_opening" in request.POST and opening_form is not None:
            if opening_form.is_valid():
                opening = opening_form.save(commit=False)
                opening.created_by = request.user
                opening.save()
                messages.success(request, "Nova oportunidade registrada no pipeline de talentos.")
                return redirect("team_dashboard")
            else:
                messages.error(request, "Revise os campos da oportunidade antes de salvar.")

    heatmap = sector_heatmap(profile.dc if profile else None)
    badge_summary = badge_ranking(profile.dc if profile else None)[:5]
    recent_skills = Skill.objects.order_by("-id")[:6]
    openings_qs = (
        TalentOpening.objects.select_related("skill", "distribution_center", "sector", "created_by")
        .filter(status__in=["mapeando", "entrevistando"])
        .order_by("-priority", "deadline", "title")
    )
    if profile and profile.dc and not profile.can_manage_all_dcs:
        openings_qs = openings_qs.filter(distribution_center=profile.dc)
    openings = list(openings_qs[:6])

    def _match_candidates(opening):
        matches = []
        for item in overview:
            level = item["skill_levels"].get(opening.skill_id)
            if not level:
                continue
            delta = level - opening.desired_level
            matches.append(
                {
                    "user": item["user"],
                    "profile": item["profile"],
                    "score": item["score"],
                    "level": level,
                    "fit": delta,
                }
            )
        matches.sort(key=lambda entry: (entry["fit"], entry["score"]), reverse=True)
        return matches[:3]

    opening_suggestions = {opening.id: _match_candidates(opening) for opening in openings}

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
            "team_xp_total": team_xp_total,
            "sector_form": sector_form,
            "heatmap": heatmap,
            "badge_summary": badge_summary,
            "skill_form": skill_form,
            "recent_skills": recent_skills,
            "can_delegate": can_delegate,
            "delegation_form": delegation_form,
            "opening_form": opening_form,
            "talent_openings": openings,
            "opening_suggestions": opening_suggestions,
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
    can_manage_all = bool(
        request.user.is_staff
        or (leader_profile and leader_profile.can_manage_all_dcs)
    )
    direct_assignment = LeadershipAssignment.objects.filter(
        leader=request.user,
        member=collaborator,
        active=True,
    ).select_related("leader__profile").first()

    if not can_manage_all and direct_assignment is None:
        messages.error(request, "Voce so pode avaliar colaboradores diretamente subordinados ao seu time.")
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
    progress_adjust_form = ProgressAdjustmentForm(
        request.POST if request.method == "POST" and "adjust_progress" in request.POST else None,
    )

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
                messages.success(
                    request,
                    f"Skill {skill.name} adicionada para {collaborator.get_full_name() or collaborator.username}.",
                )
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
        elif "adjust_progress" in request.POST:
            if progress_adjust_form.is_valid():
                event = progress_adjust_form.apply(
                    collaborator_profile,
                    created_by=request.user,
                )
                messages.success(
                    request,
                    f"XP ajustado em {event.amount:+d} ponto(s) para {collaborator.get_full_name() or collaborator.username}.",
                )
                return redirect(reverse("evaluate_collaborator", kwargs={"user_id": collaborator.id}))

    snapshot = collaborator_skill_snapshot(collaborator)
    progress_events = (
        collaborator_profile.progress_events.select_related("created_by")
        .order_by("-created_at")[:8]
    )
    matching_openings = (
        TalentOpening.objects.filter(
            status__in=["mapeando", "entrevistando"],
            skill__user_levels__user=collaborator,
        )
        .select_related("skill", "distribution_center", "sector")
        .distinct()
        .order_by("-priority", "deadline")[:4]
    )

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
            "progress_adjust_form": progress_adjust_form,
            "progress_events": progress_events,
            "direct_assignment": direct_assignment,
            "matching_openings": matching_openings,
        },
    )


@login_required
def skill_catalog(request):
    tree = build_skill_tree(request.user if request.user.is_authenticated else None)
    return render(
        request,
        "skill_tree.html",
        {
            "tree": tree,
        },
    )
