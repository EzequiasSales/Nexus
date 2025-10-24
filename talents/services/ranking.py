from django.contrib.auth.models import User
from django.db.models import Sum, F, Case, When, IntegerField
from talents.models import UserSkillLevel, DisciplinaryAction, Feedback, DistributionCenter

def user_score(user: User) -> int:
    # soma de leader_rating quando >0, sen??o usa level
    agg = UserSkillLevel.objects.filter(user=user).aggregate(
        total=Sum(
            Case(
                When(leader_rating__gt=0, then=F('leader_rating')),
                default=F('level'),
                output_field=IntegerField()
            )
        )
    )
    base = agg['total'] or 0
    penalties = DisciplinaryAction.objects.filter(user=user, active=True).aggregate(total=Sum('penalty_points'))['total'] or 0
    positives = Feedback.objects.filter(user=user, type='positivo').count()
    negatives = Feedback.objects.filter(user=user, type='negativo').count()
    bonus = positives * 2 - negatives
    return int(base - penalties + bonus)

def top5_by_dc(dc_id):
    users = User.objects.filter(profile__dc_id=dc_id)
    scored = [(u, user_score(u)) for u in users]
    return sorted(scored, key=lambda x: x[1], reverse=True)[:5]

def dc_competition():
    data = {}
    for dc in DistributionCenter.objects.all():
        users = User.objects.filter(profile__dc=dc)
        if users.exists():
            scores = [user_score(u) for u in users]
            data[dc.code] = int(sum(scores)/len(scores))
        else:
            data[dc.code] = 0
    return data

