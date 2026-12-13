import secrets

from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.gamification.services import award_xp_once
from apps.habits.models import Habit
from apps.habits.services import calculate_habit_streaks, get_user_local_date
from common.responses import success_response
from .models import AccountabilityGroup, Challenge, ChallengeParticipant, Encouragement, GroupMember


class ChallengeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Challenge
        fields = [
            "id",
            "name",
            "description",
            "challenge_type",
            "start_date",
            "end_date",
            "target_value",
            "is_public",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ChallengeViewSet(viewsets.ModelViewSet):
    serializer_class = ChallengeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Challenge.objects.none()
        return Challenge.objects.filter(
            Q(created_by=self.request.user) | Q(is_public=True) | Q(participants__user=self.request.user)
        ).distinct()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        challenge = serializer.save(created_by=request.user)
        ChallengeParticipant.objects.get_or_create(challenge=challenge, user=request.user)
        return success_response(
            data=self.get_serializer(challenge).data,
            message="Challenge created.",
            status_code=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def join(self, request, pk=None):
        challenge = self.get_object()
        participant, _ = ChallengeParticipant.objects.get_or_create(challenge=challenge, user=request.user)
        return success_response(
            data={"challenge_id": str(challenge.id), "progress": participant.progress, "status": participant.status},
            message="Joined challenge.",
        )

    @action(detail=True, methods=["post"])
    def progress(self, request, pk=None):
        challenge = self.get_object()
        participant, _ = ChallengeParticipant.objects.get_or_create(challenge=challenge, user=request.user)
        delta = int(request.data.get("increment", 1))
        if delta < 0:
            raise ValidationError({"increment": ["increment must be non-negative."]})
        participant.progress += delta
        if participant.progress >= challenge.target_value:
            participant.status = ChallengeParticipant.Status.COMPLETED
            award_xp_once(
                user=request.user,
                event_type="challenge_complete",
                reference_id=str(challenge.id),
                xp_amount=40,
            )
        participant.save(update_fields=["progress", "status"])
        return success_response(
            data={"challenge_id": str(challenge.id), "progress": participant.progress, "status": participant.status},
            message="Challenge progress updated.",
        )

    @action(detail=True, methods=["get"])
    def leaderboard(self, request, pk=None):
        challenge = self.get_object()
        participants = challenge.participants.select_related("user").order_by("-progress", "joined_at")
        rows = [
            {
                "user_id": str(p.user_id),
                "display_name": f"{p.user.first_name} {p.user.last_name}".strip() or "Participant",
                "progress": p.progress,
                "status": p.status,
            }
            for p in participants
        ]
        return success_response(data={"challenge_id": str(challenge.id), "leaderboard": rows})


class AccountabilityGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountabilityGroup
        fields = ["id", "name", "invite_code", "created_at"]
        read_only_fields = ["id", "invite_code", "created_at"]


class EncouragementSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = Encouragement
        fields = ["id", "sender", "sender_name", "recipient", "message", "created_at"]
        read_only_fields = ["id", "sender", "sender_name", "created_at"]

    def get_sender_name(self, obj: Encouragement) -> str:
        return f"{obj.sender.first_name} {obj.sender.last_name}".strip() or "Member"


class AccountabilityGroupViewSet(viewsets.ModelViewSet):
    serializer_class = AccountabilityGroupSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return AccountabilityGroup.objects.none()
        return AccountabilityGroup.objects.filter(
            Q(owner=self.request.user) | Q(members__user=self.request.user)
        ).distinct()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = serializer.save(owner=request.user, invite_code=secrets.token_hex(6))
        GroupMember.objects.create(group=group, user=request.user)
        return success_response(
            data=self.get_serializer(group).data,
            message="Accountability group created.",
            status_code=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"])
    def join_by_code(self, request):
        code = (request.data.get("invite_code") or "").strip()
        group = AccountabilityGroup.objects.filter(invite_code=code).first()
        if not group:
            raise ValidationError({"invite_code": ["Invalid invite code."]})
        GroupMember.objects.get_or_create(group=group, user=request.user)
        return success_response(
            data=self.get_serializer(group).data,
            message="Joined accountability group.",
        )

    @action(detail=True, methods=["post"], url_path="share-habits")
    def share_habits(self, request, pk=None):
        group = self.get_object()
        member = GroupMember.objects.filter(group=group, user=request.user).first()
        if not member:
            raise PermissionDenied("You are not a member of this group.")
        habit_ids = request.data.get("habit_ids", [])
        owned_ids = [
            str(hid)
            for hid in Habit.objects.filter(user=request.user, id__in=habit_ids).values_list("id", flat=True)
        ]
        member.shared_habit_ids = owned_ids
        member.save(update_fields=["shared_habit_ids"])
        return success_response(data={"shared_habit_ids": owned_ids}, message="Shared habits updated.")

    @action(detail=True, methods=["get"], url_path="progress")
    def shared_progress(self, request, pk=None):
        group = self.get_object()
        members = group.members.select_related("user").all()
        summary = []
        for m in members:
            shared_ids = m.shared_habit_ids or []
            habits = Habit.objects.filter(user=m.user, id__in=shared_ids).prefetch_related("schedules", "logs")
            local_today = get_user_local_date(m.user)
            shared_habits = [
                {
                    "habit_id": str(h.id),
                    "name": h.name,
                    "streaks": calculate_habit_streaks(h, local_today),
                }
                for h in habits
            ]
            summary.append(
                {
                    "user_id": str(m.user_id),
                    "display_name": f"{m.user.first_name} {m.user.last_name}".strip() or "Member",
                    "shared_habits": shared_habits,
                }
            )
        return success_response(data={"group_id": str(group.id), "members": summary})

    @action(detail=True, methods=["get", "post"], url_path="encouragements")
    def encouragements(self, request, pk=None):
        group = self.get_object()
        if not GroupMember.objects.filter(group=group, user=request.user).exists():
            raise PermissionDenied("You are not a member of this group.")
        if request.method == "GET":
            qs = group.encouragements.select_related("sender")[:50]
            return success_response(data=EncouragementSerializer(qs, many=True).data)

        serializer = EncouragementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        recipient = serializer.validated_data.get("recipient")
        if recipient and not GroupMember.objects.filter(group=group, user=recipient).exists():
            raise ValidationError({"recipient": ["Recipient is not in this accountability group."]})
        enc = serializer.save(group=group, sender=request.user)
        return success_response(
            data=EncouragementSerializer(enc).data,
            message="Encouragement sent.",
            status_code=status.HTTP_201_CREATED,
        )
