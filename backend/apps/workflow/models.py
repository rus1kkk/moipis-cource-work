"""Модели конструктора состояний.

Ключевая идея: состояния (WorkflowState) и допустимые переходы между ними
(WorkflowTransition) хранятся в базе данных и редактируются пользователем
с ролью администратора или специалиста по нормативным данным ТОР.
Код приложения не содержит списка состояний — он лишь исполняет правила,
описанные в этих таблицах.
"""
from django.conf import settings
from django.db import models

from .errors import WorkflowError


class EntityType(models.TextChoices):
    WORK = "WORK", "Работа ТОР"
    PLAN = "PLAN", "План ТОР"
    FAULT = "FAULT", "Неисправность"


class Workflow(models.Model):
    """Набор состояний и переходов для одного типа сущности."""

    code = models.SlugField("Код", max_length=50, unique=True)
    name = models.CharField("Наименование", max_length=200)
    entity_type = models.CharField("Тип сущности", max_length=20, choices=EntityType.choices)
    description = models.TextField("Описание", blank=True)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Схема состояний"
        verbose_name_plural = "Схемы состояний"
        ordering = ("entity_type", "code")

    def __str__(self) -> str:
        return f"{self.name} ({self.get_entity_type_display()})"

    @property
    def initial_state(self):
        return self.states.filter(is_initial=True).first()

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.is_active:
            duplicates = Workflow.objects.filter(
                entity_type=self.entity_type, is_active=True
            ).exclude(pk=self.pk)
            if duplicates.exists():
                raise ValidationError(
                    {"entity_type": "Для этого типа сущности уже есть активная схема состояний."}
                )


class WorkflowState(models.Model):
    """Состояние: обычная запись справочника, которую можно создавать и менять."""

    workflow = models.ForeignKey(
        Workflow, verbose_name="Схема", on_delete=models.CASCADE, related_name="states"
    )
    code = models.SlugField("Код", max_length=50)
    name = models.CharField("Наименование", max_length=100)
    description = models.TextField("Описание", blank=True)
    color = models.CharField("Цвет", max_length=20, default="#64748b")
    is_initial = models.BooleanField("Начальное", default=False)
    is_final = models.BooleanField("Конечное", default=False)
    sort_order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активно", default=True)

    class Meta:
        verbose_name = "Состояние"
        verbose_name_plural = "Состояния"
        ordering = ("workflow", "sort_order", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("workflow", "code"), name="uniq_state_code_in_workflow"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} [{self.code}]"


class WorkflowTransition(models.Model):
    """Разрешённый переход из одного состояния в другое для указанных ролей."""

    workflow = models.ForeignKey(
        Workflow, verbose_name="Схема", on_delete=models.CASCADE, related_name="transitions"
    )
    code = models.SlugField("Код", max_length=50)
    name = models.CharField("Наименование действия", max_length=150)
    from_state = models.ForeignKey(
        WorkflowState, verbose_name="Из состояния", on_delete=models.CASCADE,
        related_name="outgoing",
    )
    to_state = models.ForeignKey(
        WorkflowState, verbose_name="В состояние", on_delete=models.CASCADE,
        related_name="incoming",
    )
    allowed_roles = models.ManyToManyField(
        "accounts.UserRole",
        verbose_name="Разрешённые роли",
        related_name="transitions",
        blank=True,
    )
    requires_comment = models.BooleanField("Требует комментарий", default=False)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Переход"
        verbose_name_plural = "Переходы"
        ordering = ("workflow", "from_state__sort_order", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("workflow", "code"), name="uniq_transition_code_in_workflow"
            ),
            models.CheckConstraint(
                condition=~models.Q(from_state=models.F("to_state")),
                name="transition_states_differ",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.from_state.code} → {self.to_state.code} ({self.name})"

    def role_codes(self) -> set[str]:
        return set(self.allowed_roles.values_list("code", flat=True))

    def is_allowed_for(self, user) -> bool:
        if user.is_superuser:
            return True
        codes = self.role_codes()
        return bool(codes & user.role_codes)

    def denial_reason(self, user) -> str | None:
        if self.is_allowed_for(user):
            return None
        roles = ", ".join(self.allowed_roles.values_list("name", flat=True))
        return f"Недостаточно прав. Переход разрешён ролям: {roles or '—'}"


class WorkflowTransitionLog(models.Model):
    """Журнал переходов: кто, когда и почему перевёл объект в новое состояние."""

    workflow = models.ForeignKey(
        Workflow, verbose_name="Схема", on_delete=models.CASCADE, related_name="logs"
    )
    entity_type = models.CharField("Тип сущности", max_length=20, choices=EntityType.choices)
    object_id = models.PositiveBigIntegerField("Идентификатор объекта")
    from_state = models.ForeignKey(
        WorkflowState, verbose_name="Из состояния", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="logs_from",
    )
    to_state = models.ForeignKey(
        WorkflowState, verbose_name="В состояние", on_delete=models.SET_NULL,
        null=True, related_name="logs_to",
    )
    transition = models.ForeignKey(
        WorkflowTransition, verbose_name="Переход", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="logs",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Пользователь", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="workflow_logs",
    )
    comment = models.TextField("Комментарий", blank=True)

    class Meta:
        verbose_name = "Запись журнала переходов"
        verbose_name_plural = "Журнал переходов"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("entity_type", "object_id")),
        ]

    created_at = models.DateTimeField("Дата", auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.entity_type}#{self.object_id}: {self.from_state} → {self.to_state}"
