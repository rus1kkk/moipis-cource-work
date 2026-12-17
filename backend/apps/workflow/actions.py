"""Переиспользуемые действия (actions) для эндпоинтов переходов состояний.

Любой ViewSet работы/плана/неисправности наследует TransitionMixin и получает:
    GET  {resource}/{id}/transitions/  — доступные переходы
    POST {resource}/{id}/transition/   — выполнить переход
    GET  {resource}/{id}/history/      — журнал переходов
"""
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .errors import WorkflowError
from .models import WorkflowTransition, WorkflowTransitionLog
from .serializers import WorkflowTransitionLogSerializer
from .services import available_transitions, history, perform_transition


class TransitionMixin:
    """Добавляет объекту маршруты управления состоянием.

    Права проверяются внутри сервиса переходов: конкретный переход разрешён
    конкретным ролям. Поэтому сам эндпоинт доступен любому авторизованному
    пользователю — иначе руководитель не смог бы завершить работу.
    """

    entity_type: str | None = None

    def get_permissions(self):
        # Действия над состоянием не требуют роли «редактирующий работы»:
        # конкретный переход всё равно проверит роли в сервисе.
        if getattr(self, "action", None) in (
            "transitions", "perform_state_transition", "state_history",
        ):
            return [IsAuthenticated()]
        return super().get_permissions()

    @action(
        detail=True, methods=["get"], url_path="transitions",
        permission_classes=[IsAuthenticated],
    )
    def transitions(self, request, pk=None):
        obj = self.get_object()
        return Response(available_transitions(obj, request.user))

    @action(
        detail=True, methods=["post"], url_path="transition",
        permission_classes=[IsAuthenticated],
    )
    def perform_state_transition(self, request, pk=None):
        obj = self.get_object()
        transition_id = request.data.get("transition_id")
        comment = request.data.get("comment", "")

        if not transition_id:
            return Response(
                {"detail": "Не указан transition_id.", "code": "missing_transition"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        transition = WorkflowTransition.objects.filter(pk=transition_id).first()
        if transition is None:
            return Response(
                {"detail": "Переход не найден.", "code": "transition_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            perform_transition(obj, transition, request.user, comment=comment)
        except WorkflowError as exc:
            return Response(
                {"detail": exc.message, "code": exc.code},
                status=status.HTTP_403_FORBIDDEN
                if exc.code in ("role_denied",)
                else status.HTTP_400_BAD_REQUEST,
            )

        obj.refresh_from_db()
        serializer_cls = getattr(self, "transition_response_serializer", None)
        data = (
            serializer_cls(obj, context=self.get_serializer_context()).data
            if serializer_cls
            else self.get_serializer(obj).data
        )
        return Response(data)

    @action(
        detail=True, methods=["get"], url_path="history",
        permission_classes=[IsAuthenticated],
    )
    def state_history(self, request, pk=None):
        obj = self.get_object()
        entity_type = self.entity_type or obj.state.workflow.entity_type
        qs = history(entity_type, obj.pk)
        return Response(WorkflowTransitionLogSerializer(qs, many=True).data)
