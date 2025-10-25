from typing import Dict, List, Tuple

from django.contrib.auth import get_user_model
from django.db.models import Count

from .ranking import user_score
from ..models import (
    Badge,
    Profile,
    RecommendedTraining,
    Sector,
    Skill,
    UserBadge,
    UserSkillLevel,
)

User = get_user_model()


def _category_parts(value: str) -> List[str]:
    """Break the category string into hierarchical parts."""
    if not value:
        return ["Geral"]
    for separator in (">", "/", "|"):
        if separator in value:
            return [part.strip() for part in value.split(separator) if part.strip()]
    return [value.strip()]


def build_skill_tree(user: User | None = None) -> List[Dict]:
    """Return tree grouped by category path with unlock info."""
    unlocked = set()
    if user and user.is_authenticated:
        unlocked = set(
            UserSkillLevel.objects.filter(user=user).values_list("skill_id", flat=True)
        )

    root: Dict[str, Dict] = {}

    for skill in Skill.objects.order_by("category", "name"):
        path = _category_parts(skill.category)
        node = root
        for idx, segment in enumerate(path):
            bucket = node.setdefault(
                segment,
                {
                    "_skills": [],
                    "_children": {},
                    "_path": path[: idx + 1],
                },
            )
            node = bucket["_children"]
        leaf = node.setdefault(
            "_leaf",
            {
                "_skills": [],
            },
        )
        leaf["_skills"].append(
            {
                "id": skill.id,
                "name": skill.name,
                "description": skill.description,
                "image": skill.image,
                "category": skill.category,
                "unlocked": skill.id in unlocked,
            }
        )

    def _format(node: Dict[str, Dict]) -> List[Dict]:
        formatted: List[Dict] = []
        for name, payload in sorted(node.items()):
            if name == "_leaf":
                continue
            children = _format(payload["_children"])
            skills = sorted(payload.get("_leaf", {}).get("_skills", []), key=lambda s: s["name"])
            formatted.append(
                {
                    "name": name,
                    "skills": skills,
                    "children": children,
                    "path": payload.get("_path", []),
                }
            )
        return formatted

    return _format(root)


def collaborator_skill_snapshot(user: User) -> Dict[str, List[UserSkillLevel]]:
    """Return strengths, opportunities and complete skill list for a collaborator."""
    queryset = (
        UserSkillLevel.objects.filter(user=user)
        .select_related("skill")
        .order_by("-leader_rating", "-level", "skill__name")
    )
    strengths: List[UserSkillLevel] = []
    opportunities: List[UserSkillLevel] = []

    for record in queryset:
        leader_score = record.leader_rating or record.level
        if leader_score >= 4:
            strengths.append(record)
        elif leader_score <= 2:
            opportunities.append(record)

    return {
        "strengths": strengths,
        "opportunities": opportunities,
        "all": list(queryset),
        "badges": list(
            UserBadge.objects.filter(profile__user=user)
            .select_related("badge")
            .order_by("-awarded_at")
        ),
    }


def team_overview(dc) -> List[Dict]:
    """Return a consolidated snapshot for all collaborators in a distribution center."""
    if dc is None:
        return []

    members = (
        User.objects.filter(profile__dc=dc)
        .select_related("profile")
        .order_by("first_name", "last_name", "username")
    )
    snapshot = []

    for member in members:
        skill_info = collaborator_skill_snapshot(member)
        trainings = (
            RecommendedTraining.objects.filter(user=member, completed=False)
            .select_related("training")
        )
        snapshot.append(
            {
                "user": member,
                "profile": member.profile,
                "score": user_score(member),
                "total_skills": len(skill_info["all"]),
                "strengths": skill_info["strengths"],
                "opportunities": skill_info["opportunities"],
                "pending_trainings": list(trainings),
                "badges": skill_info["badges"],
            }
        )

    return snapshot


def sector_heatmap(dc) -> List[Tuple[Sector, int]]:
    """Return sectors ordered by quantidade de colaboradores."""
    if dc is None:
        return []
    sector_counts = (
        Sector.objects.filter(distribution_center=dc)
        .annotate(total=Count("profiles"))
        .order_by("-total", "name")
    )
    return [(sector, sector.total) for sector in sector_counts]


def badge_ranking(dc=None) -> List[Tuple[Badge, int]]:
    """Return ranking de medalhas atribuidas."""
    qs = UserBadge.objects.select_related("badge", "profile")
    if dc:
        qs = qs.filter(profile__dc=dc)
    summary = (
        qs.values("badge_id", "badge__name", "badge__points")
        .annotate(total=Count("id"))
        .order_by("-total", "-badge__points")
    )
    result = []
    for row in summary:
        badge = Badge(id=row["badge_id"], name=row["badge__name"], points=row["badge__points"])
        result.append((badge, row["total"]))
    return result


def xp_progress(profile: Profile) -> Dict[str, int]:
    """Calcula marco de progresso baseado em pontos."""
    milestones = [0, 100, 250, 500, 800, 1200, 1800, 2500]
    current = profile.progress_points
    next_milestone = next((m for m in milestones if m > current), milestones[-1])
    previous = 0
    for mark in milestones:
        if mark <= current:
            previous = mark
        else:
            break
    span = max(next_milestone - previous, 1)
    current_progress = min(max(current - previous, 0), span)
    return {
        "current": current,
        "current_milestone": previous,
        "next_milestone": next_milestone,
        "progress_percentage": int((current_progress / span) * 100),
    }
