from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SkillViewSet, UserSkillLevelViewSet, FeedbackViewSet, DisciplinaryActionViewSet, TrainingViewSet, RecommendedTrainingViewSet, RankingViewSet

router = DefaultRouter()
router.register(r'skills', SkillViewSet)
router.register(r'user-skill-levels', UserSkillLevelViewSet)
router.register(r'feedbacks', FeedbackViewSet)
router.register(r'actions', DisciplinaryActionViewSet)
router.register(r'trainings', TrainingViewSet)
router.register(r'recommended-trainings', RecommendedTrainingViewSet)
router.register(r'ranking', RankingViewSet, basename='ranking')

urlpatterns = [
    path('', include(router.urls)),
]
