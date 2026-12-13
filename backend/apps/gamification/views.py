from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.permissions import IsOwner
from common.responses import success_response
from .models import Achievement, PersonalReward, UserAchievement, UserGamificationProfile
from .services import LEVEL_TITLES, redeem_personal_reward


class PersonalRewardSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonalReward
        fields = ["id", "title", "description", "xp_cost", "redeemed_at", "created_at"]
        read_only_fields = ["id", "redeemed_at", "created_at"]


class GamificationSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT, summary="Get gamification XP, level, and badges", tags=["Gamification"])
    def get(self, request):
        profile, _ = UserGamificationProfile.objects.get_or_create(user=request.user)
        unlocked = list(
            UserAchievement.objects.filter(user=request.user)
            .select_related("achievement")
            .values(
                "achievement__code",
                "achievement__name",
                "achievement__description",
                "achievement__xp_reward",
                "unlocked_at",
            )
        )
        available = list(Achievement.objects.values("code", "name", "description", "xp_reward"))
        return success_response(
            data={
                "total_xp": profile.total_xp,
                "spent_xp": profile.spent_xp,
                "available_xp": profile.available_xp,
                "level": profile.level,
                "level_title": LEVEL_TITLES.get(profile.level, "Beginner"),
                "unlocked_achievements": unlocked,
                "all_achievements": available,
            }
        )


class PersonalRewardViewSet(viewsets.ModelViewSet):
    serializer_class = PersonalRewardSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return PersonalReward.objects.none()
        return PersonalReward.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reward = serializer.save(user=request.user)
        return success_response(
            data=self.get_serializer(reward).data,
            message="Personal reward created.",
            status_code=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def redeem(self, request, pk=None):
        reward = redeem_personal_reward(user=request.user, reward_id=self.get_object().id)
        return success_response(
            data=PersonalRewardSerializer(reward).data,
            message="Reward redeemed successfully.",
        )
