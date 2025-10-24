from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from .models import Skill, UserSkillLevel, Feedback, DisciplinaryAction, Training, RecommendedTraining
from .serializers import SkillSerializer, UserSkillLevelSerializer, FeedbackSerializer, DisciplinaryActionSerializer, TrainingSerializer, RecommendedTrainingSerializer
from .services.ranking import user_score, top5_by_dc, dc_competition

class IsLeaderOrSelf(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Feedback) or isinstance(obj, DisciplinaryAction):
            return request.user == obj.user or request.user == obj.leader or request.user.is_staff
        return True

class SkillViewSet(viewsets.ModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    permission_classes = [permissions.IsAuthenticated]

class UserSkillLevelViewSet(viewsets.ModelViewSet):
    queryset = UserSkillLevel.objects.select_related('user','skill').all()
    serializer_class = UserSkillLevelSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['get'], url_path='my')
    def my_skills(self, request):
        qs = self.get_queryset().filter(user=request.user)
        ser = self.get_serializer(qs, many=True)
        return Response(ser.data)

class FeedbackViewSet(viewsets.ModelViewSet):
    queryset = Feedback.objects.all()
    serializer_class = FeedbackSerializer
    permission_classes = [permissions.IsAuthenticated, IsLeaderOrSelf]

class DisciplinaryActionViewSet(viewsets.ModelViewSet):
    queryset = DisciplinaryAction.objects.all()
    serializer_class = DisciplinaryActionSerializer
    permission_classes = [permissions.IsAuthenticated, IsLeaderOrSelf]

class TrainingViewSet(viewsets.ModelViewSet):
    queryset = Training.objects.all()
    serializer_class = TrainingSerializer
    permission_classes = [permissions.IsAuthenticated]

class RecommendedTrainingViewSet(viewsets.ModelViewSet):
    queryset = RecommendedTraining.objects.all()
    serializer_class = RecommendedTrainingSerializer
    permission_classes = [permissions.IsAuthenticated]

class RankingViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['get'], url_path='user-score/(?P<user_id>[^/.]+)')
    def user_score_view(self, request, user_id=None):
        user = get_object_or_404(User, pk=user_id)
        return Response({'user': user.username, 'score': user_score(user)})

    @action(detail=False, methods=['get'], url_path='top5/(?P<dc_id>[^/.]+)')
    def top5(self, request, dc_id=None):
        data = [{'user': u.username, 'score': s} for u, s in top5_by_dc(dc_id)]
        return Response(data)

    @action(detail=False, methods=['get'], url_path='dc-competition')
    def dc_comp(self, request):
        return Response(dc_competition())

    @action(detail=False, methods=['post'], url_path='auto-recommend')
    def auto_recommend(self, request):
        user = request.user
        low = UserSkillLevel.objects.filter(user=user, leader_rating__lt=3)
        trainings = Training.objects.filter(skill__in=low.values('skill'))
        created = []
        for t in trainings:
            obj, _ = RecommendedTraining.objects.get_or_create(user=user, training=t, defaults={'reason': 'N??vel abaixo de 3'})
            created.append(obj.id)
        return Response({'created': created})

