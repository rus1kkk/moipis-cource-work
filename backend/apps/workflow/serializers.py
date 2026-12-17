"""Сериализаторы конструктора состояний."""
from rest_framework import serializers

from apps.accounts.serializers import UserRoleSerializer

from .models import (
    Workflow,
    WorkflowState,
    WorkflowTransition,
    WorkflowTransitionLog,
)


class WorkflowStateSerializer(serializers.ModelSerializer):
    is_used = serializers.SerializerMethodField()

    class Meta:
        model = WorkflowState
        fields = (
            "id", "workflow", "code", "name", "description", "color",
            "is_initial", "is_final", "sort_order", "is_active", "is_used",
        )

    def get_is_used(self, obj) -> bool:
        """Используется ли состояние работами, планами или неисправностями."""
        return (
            obj.works.exists() or obj.plans.exists() or obj.faults.exists()
        )

    def validate(self, attrs):
        workflow = attrs.get("workflow") or getattr(self.instance, "workflow", None)
        is_initial = attrs.get("is_initial", getattr(self.instance, "is_initial", False))
        if is_initial and workflow:
            others = workflow.states.filter(is_initial=True)
            if self.instance is not None:
                others = others.exclude(pk=self.instance.pk)
            if others.exists():
                raise serializers.ValidationError(
                    {"is_initial": "В схеме уже есть начальное состояние."}
                )
        return attrs


class WorkflowTransitionSerializer(serializers.ModelSerializer):
    from_state_name = serializers.CharField(source="from_state.name", read_only=True)
    from_state_code = serializers.CharField(source="from_state.code", read_only=True)
    to_state_name = serializers.CharField(source="to_state.name", read_only=True)
    to_state_code = serializers.CharField(source="to_state.code", read_only=True)
    allowed_roles = UserRoleSerializer(many=True, read_only=True)
    allowed_role_codes = serializers.ListField(
        child=serializers.CharField(), write_only=True, required=False
    )

    class Meta:
        model = WorkflowTransition
        fields = (
            "id", "workflow", "code", "name", "from_state", "from_state_name",
            "from_state_code", "to_state", "to_state_name", "to_state_code",
            "allowed_roles", "allowed_role_codes", "requires_comment", "is_active",
        )

    def _apply_roles(self, instance, codes):
        if codes is None:
            return
        from apps.accounts.models import UserRole

        instance.allowed_roles.set(UserRole.objects.filter(code__in=codes))

    def validate(self, attrs):
        workflow = attrs.get("workflow") or getattr(self.instance, "workflow", None)
        from_state = attrs.get("from_state") or getattr(self.instance, "from_state", None)
        to_state = attrs.get("to_state") or getattr(self.instance, "to_state", None)
        if workflow and from_state and from_state.workflow_id != workflow.pk:
            raise serializers.ValidationError(
                {"from_state": "Состояние относится к другой схеме."}
            )
        if workflow and to_state and to_state.workflow_id != workflow.pk:
            raise serializers.ValidationError(
                {"to_state": "Состояние относится к другой схеме."}
            )
        if from_state and to_state and from_state.pk == to_state.pk:
            raise serializers.ValidationError(
                "Начальное и конечное состояния должны различаться."
            )
        return attrs

    def create(self, validated_data):
        codes = validated_data.pop("allowed_role_codes", None)
        instance = super().create(validated_data)
        self._apply_roles(instance, codes)
        return instance

    def update(self, instance, validated_data):
        codes = validated_data.pop("allowed_role_codes", None)
        instance = super().update(instance, validated_data)
        self._apply_roles(instance, codes)
        return instance


class WorkflowSerializer(serializers.ModelSerializer):
    states = WorkflowStateSerializer(many=True, read_only=True)
    transitions = WorkflowTransitionSerializer(many=True, read_only=True)

    class Meta:
        model = Workflow
        fields = (
            "id", "code", "name", "entity_type", "description", "is_active",
            "states", "transitions",
        )


class WorkflowShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workflow
        fields = ("id", "code", "name", "entity_type", "is_active")


class WorkflowTransitionLogSerializer(serializers.ModelSerializer):
    from_state_name = serializers.CharField(source="from_state.name", read_only=True)
    from_state_code = serializers.CharField(source="from_state.code", read_only=True)
    to_state_name = serializers.CharField(source="to_state.name", read_only=True)
    to_state_code = serializers.CharField(source="to_state.code", read_only=True)
    to_state_color = serializers.CharField(source="to_state.color", read_only=True)
    transition_name = serializers.CharField(source="transition.name", read_only=True)
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = WorkflowTransitionLog
        fields = (
            "id", "entity_type", "object_id", "from_state_name", "from_state_code",
            "to_state_name", "to_state_code", "to_state_color", "transition_name",
            "user_name", "comment", "created_at",
        )

    def get_user_name(self, obj) -> str:
        if obj.user is None:
            return "Система"
        return obj.user.employee.full_name if obj.user.employee else obj.user.login
