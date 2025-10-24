from rest_framework import serializers
from django.contrib.auth.models import User
from .models import DistributionCenter, Profile, Skill, UserSkillLevel, Feedback, DisciplinaryAction, Training, RecommendedTraining

class DistributionCenterSerializer(serializers.ModelSerializer):
    class Meta:
        model = DistributionCenter
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id','username','first_name','last_name','email']

class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = '__all__'

class UserSkillLevelSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    skill = SkillSerializer(read_only=True)
    skill_id = serializers.PrimaryKeyRelatedField(source='skill', queryset=Skill.objects.all(), write_only=True)
    class Meta:
        model = UserSkillLevel
        fields = ['id','user','skill','skill_id','level','leader_rating','self_rating','feedback','updated_at']

class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = '__all__'

class DisciplinaryActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DisciplinaryAction
        fields = '__all__'

class TrainingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Training
        fields = '__all__'

class RecommendedTrainingSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendedTraining
        fields = '__all__'
