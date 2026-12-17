"""API конструктора состояний (FR-… права администратора и специалиста по НТД).

Состояния и переходы — обычные CRUD-ресурсы, поэтому их можно создавать,
изменять и удалять через интерфейс. Именно это доказывает, что состояния
не захардкожены.
"""
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.permissions import CanEditNormalData

from .models import Workflow, WorkflowState, WorkflowTransition, WorkflowTransitionLog
from .serializers import (
    WorkflowSerializer,
    WorkflowShortSerializer,
    WorkflowStateSerializer,
    WorkflowTransitionLogSerializer,
    WorkflowTransitionSerializer,
)


class WorkflowViewSet(viewsets.ModelViewSet):
    queryset = Workflow.objects.prefetch_related(
        "states", "transitions", "transitions__allowed_roles"
    )
    serializer_class = WorkflowSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("entity_type", "is_active")
    search_fields = ("code", "name")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "list":
            return WorkflowShortSerializer
        return WorkflowSerializer

    @action(detail=True, methods=["get"])
    def graph(self, request, pk=None):
        """Узлы и рёбра графа состояний для визуализации на фронтенде."""
        workflow = self.get_object()
        states = workflow.states.all()
        transitions = workflow.transitions.filter(is_active=True).prefetch_related(
            "allowed_roles"
        )
        return Response(
            {
                "workflow": WorkflowShortSerializer(workflow).data,
                "nodes": [
                    {
                        "id": s.id,
                        "code": s.code,
                        "name": s.name,
                        "color": s.color,
                        "is_initial": s.is_initial,
                        "is_final": s.is_final,
                    }
                    for s in states
                ],
                "edges": [
                    {
                        "id": t.id,
                        "name": t.name,
                        "from": t.from_state_id,
                        "to": t.to_state_id,
                        "roles": [r.code for r in t.allowed_roles.all()],
                    }
                    for t in transitions
                ],
            }
        )


class WorkflowStateViewSet(viewsets.ModelViewSet):
    queryset = WorkflowState.objects.select_related("workflow")
    serializer_class = WorkflowStateSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("workflow", "is_initial", "is_final", "is_active")
    search_fields = ("code", "name")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()

    def destroy(self, request, *args, **kwargs):
        from rest_framework.exceptions import ValidationError

        instance = self.get_object()
        if instance.works.exists() or instance.plans.exists() or instance.faults.exists():
            raise ValidationError(
                {"detail": "Состояние используется объектами. Деактивируйте его вместо удаления."}
            )
        return super().destroy(request, *args, **kwargs)


class WorkflowTransitionViewSet(viewsets.ModelViewSet):
    queryset = WorkflowTransition.objects.select_related(
        "workflow", "from_state", "to_state"
    ).prefetch_related("allowed_roles")
    serializer_class = WorkflowTransitionSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("workflow", "from_state", "to_state", "is_active")
    search_fields = ("code", "name")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class WorkflowTransitionLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Журнал переходов — доступен всем авторизованным, только чтение."""

    queryset = WorkflowTransitionLog.objects.select_related(
        "from_state", "to_state", "user", "user__employee", "transition"
    )
    serializer_class = WorkflowTransitionLogSerializer
    permission_classes = (IsAuthenticated,)
    filterset_fields = ("entity_type", "object_id", "workflow")
