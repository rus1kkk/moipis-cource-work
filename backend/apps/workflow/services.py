"""Сервисный слой механизма переходов состояний.

Здесь сосредоточена вся логика проверки: существует ли переход, разрешён ли
он текущей роли, нужен ли комментарий. Ни одно состояние не «зашито» в код.
"""
from django.db import transaction

from apps.accounts.models import RoleCode

from .errors import WorkflowError
from .models import (
    EntityType,
    Workflow,
    WorkflowState,
    WorkflowTransition,
    WorkflowTransitionLog,
)


def get_workflow(entity_type: str) -> Workflow | None:
    return Workflow.objects.filter(entity_type=entity_type, is_active=True).first()


def initial_state(entity_type: str) -> WorkflowState | None:
    workflow = get_workflow(entity_type)
    return workflow.initial_state if workflow else None


def available_transitions(obj, user) -> list[dict]:
    """Список переходов из текущего состояния объекта.

    Возвращает данные для отрисовки кнопок на фронтенде: сама кнопка и признак,
    разрешена ли она текущему пользователю, и причина запрета.
    """
    current: WorkflowState | None = obj.state
    if current is None:
        return []
    qs = (
        WorkflowTransition.objects.filter(
            workflow=current.workflow, from_state=current, is_active=True
        )
        .select_related("from_state", "to_state")
        .prefetch_related("allowed_roles")
        .order_by("to_state__sort_order", "id")
    )
    result = []
    for transition in qs:
        allowed = transition.is_allowed_for(user)
        result.append(
            {
                "id": transition.id,
                "code": transition.code,
                "name": transition.name,
                "to_state": {
                    "id": transition.to_state_id,
                    "code": transition.to_state.code,
                    "name": transition.to_state.name,
                    "color": transition.to_state.color,
                    "is_final": transition.to_state.is_final,
                },
                "allowed": allowed,
                "denied_reason": transition.denial_reason(user),
                "requires_comment": transition.requires_comment,
                "allowed_roles": [
                    {"code": role.code, "name": role.name}
                    for role in transition.allowed_roles.all()
                ],
            }
        )
    return result


@transaction.atomic
def perform_transition(obj, transition: WorkflowTransition, user, comment: str = "") -> None:
    """Выполнить переход: проверить правила, сменить состояние, записать журнал.

    Ожидает у объекта поля ``state``, ``pk`` и, опционально, ``on_state_changed``.
    """
    entity_type = obj.state.workflow.entity_type if obj.state else None
    if entity_type is None:
        raise WorkflowError("У объекта не задано текущее состояние.", "no_state")

    if not transition.is_active:
        raise WorkflowError("Переход отключён в настройках схемы.", "transition_inactive")

    if transition.workflow_id != obj.state.workflow_id:
        raise WorkflowError(
            "Переход относится к другой схеме состояний.", "workflow_mismatch"
        )

    if transition.from_state_id != obj.state_id:
        raise WorkflowError(
            "Переход невозможен: объект уже находится в другом состоянии.",
            "state_changed",
        )

    if not transition.is_allowed_for(user):
        raise WorkflowError(
            transition.denial_reason(user) or "Недостаточно прав для перехода.",
            "role_denied",
        )

    if transition.requires_comment and not comment.strip():
        raise WorkflowError("Для этого перехода необходимо указать комментарий.", "comment_required")

    previous = obj.state
    obj.state = transition.to_state
    obj.save(update_fields=["state"])

    WorkflowTransitionLog.objects.create(
        workflow=transition.workflow,
        entity_type=entity_type,
        object_id=obj.pk,
        from_state=previous,
        to_state=transition.to_state,
        transition=transition,
        user=user if getattr(user, "is_authenticated", False) else None,
        comment=comment.strip(),
    )


def history(entity_type: str, object_id: int):
    return (
        WorkflowTransitionLog.objects.filter(entity_type=entity_type, object_id=object_id)
        .select_related("from_state", "to_state", "user", "transition", "user__employee")
        .order_by("-created_at", "-id")
    )


def log_initial_state(obj, user=None) -> None:
    """Зафиксировать в журнале создание объекта в начальном состоянии."""
    if obj.state_id is None:
        return
    WorkflowTransitionLog.objects.create(
        workflow=obj.state.workflow,
        entity_type=obj.state.workflow.entity_type,
        object_id=obj.pk,
        from_state=None,
        to_state=obj.state,
        transition=None,
        user=user if getattr(user, "is_authenticated", False) else None,
        comment="Объект создан",
    )


def can_edit_workflow(user) -> bool:
    """Право редактировать саму схему состояний."""
    return bool(user.is_superuser or user.has_any_role(
        (RoleCode.ADMIN, RoleCode.NORMATIVE_SPECIALIST)
    ))
