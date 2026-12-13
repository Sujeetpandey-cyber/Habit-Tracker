from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.permissions import IsOwner
from common.responses import success_response
from .models import AICoachConsent, AIRecommendation
from .services import generate_advisory_recommendation


class AIRecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIRecommendation
        fields = [
            "id",
            "recommendation_type",
            "recommendation_text",
            "provider_metadata",
            "user_feedback",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "recommendation_type", "recommendation_text", "provider_metadata", "created_at"]


class AICoachConsentView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT, summary="Get AI Coach consent", tags=["AI Coach"])
    def get(self, request):
        consent, _ = AICoachConsent.objects.get_or_create(user=request.user)
        return success_response(data={"consented": consent.consented, "consented_at": consent.consented_at})

    @extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT, summary="Update AI Coach consent", tags=["AI Coach"])
    def post(self, request):
        consented = bool(request.data.get("consented", False))
        consent, _ = AICoachConsent.objects.get_or_create(user=request.user)
        consent.consented = consented
        consent.consented_at = timezone.now() if consented else None
        consent.save()
        return success_response(
            data={"consented": consent.consented, "consented_at": consent.consented_at},
            message="AI Coach consent preference updated.",
        )


class GenerateRecommendationView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AIRecommendationSerializer

    @extend_schema(responses=AIRecommendationSerializer, summary="Generate advisory AI coaching tip", tags=["AI Coach"])
    def post(self, request):
        rec = generate_advisory_recommendation(request.user)
        return success_response(
            data=AIRecommendationSerializer(rec).data,
            message="Advisory recommendation generated.",
            status_code=status.HTTP_201_CREATED,
        )


class AIRecommendationViewSet(viewsets.ModelViewSet):
    serializer_class = AIRecommendationSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return AIRecommendation.objects.none()
        return AIRecommendation.objects.filter(user=self.request.user)
