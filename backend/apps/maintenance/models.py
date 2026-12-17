"""Нормативные данные ТОР, планирование и учёт работ.

Соответствует разд. 3.3.2 (таблицы 3.7–3.9) и листингам 4.4–4.6 документа.

Важное отличие от отчёта: поле ``status`` работ, планов и неисправностей
не является жёстким списком строк. Оно ссылается на запись справочника
``workflow.WorkflowState``, поэтому набор состояний и переходов между ними
редактируется через интерфейс без изменения кода (см. приложение workflow).
"""
from django.conf import settings
from django.db import models


class WorkType(models.Model):
    """Классификатор видов работ ТОР."""

    name = models.CharField("Наименование", max_length=200, unique=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Вид работ ТОР"
        verbose_name_plural = "Виды работ ТОР"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class MaterialResource(models.Model):
    name = models.CharField("Наименование", max_length=200)
    unit = models.ForeignKey(
        "equipment.UnitOfMeasure",
        verbose_name="Единица измерения",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="materials",
    )
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Материальный ресурс"
        verbose_name_plural = "Материальные ресурсы"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class LaborResource(models.Model):
    profession = models.CharField("Профессия", max_length=150)
    qualification = models.CharField("Квалификация", max_length=100, blank=True)

    class Meta:
        verbose_name = "Трудовой ресурс"
        verbose_name_plural = "Трудовые ресурсы"
        ordering = ("profession",)

    def __str__(self) -> str:
        return f"{self.profession} ({self.qualification})" if self.qualification else self.profession


class MaintenanceRegulation(models.Model):
    """Регламент ТОР для модели оборудования (UC-02)."""

    model = models.ForeignKey(
        "equipment.EquipmentModel",
        verbose_name="Модель оборудования",
        on_delete=models.CASCADE,
        related_name="regulations",
    )
    name = models.CharField("Наименование", max_length=200)
    version = models.CharField("Версия", max_length=30, blank=True)
    description = models.TextField("Описание", blank=True)
    valid_from = models.DateField("Действует с", null=True, blank=True)
    valid_to = models.DateField("Действует по", null=True, blank=True)

    class Meta:
        verbose_name = "Регламент ТОР"
        verbose_name_plural = "Регламенты ТОР"
        ordering = ("name", "version")
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(valid_from__isnull=True)
                    | models.Q(valid_to__isnull=True)
                    | models.Q(valid_from__lte=models.F("valid_to"))
                ),
                name="regulation_valid_period",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.model.designation})"


class RegulationPosition(models.Model):
    """Позиция регламента: упорядоченная операция."""

    regulation = models.ForeignKey(
        MaintenanceRegulation,
        verbose_name="Регламент",
        on_delete=models.CASCADE,
        related_name="positions",
    )
    work_type = models.ForeignKey(
        WorkType, verbose_name="Вид работ", on_delete=models.PROTECT, related_name="positions"
    )
    sequence_number = models.PositiveIntegerField("Порядковый номер")
    interval_value = models.DecimalField(
        "Периодичность", max_digits=12, decimal_places=2, null=True, blank=True
    )
    interval_unit = models.CharField("Единица периодичности", max_length=30, blank=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Позиция регламента"
        verbose_name_plural = "Позиции регламента"
        ordering = ("regulation", "sequence_number")
        constraints = [
            models.UniqueConstraint(
                fields=("regulation", "sequence_number"),
                name="uniq_regulation_position_number",
            ),
            models.CheckConstraint(
                condition=models.Q(sequence_number__gt=0),
                name="position_sequence_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sequence_number}. {self.work_type}"


class RequiredMaterial(models.Model):
    position = models.ForeignKey(
        RegulationPosition,
        verbose_name="Позиция",
        on_delete=models.CASCADE,
        related_name="required_materials",
    )
    material = models.ForeignKey(
        MaterialResource, verbose_name="Материал", on_delete=models.PROTECT,
        related_name="requirements",
    )
    quantity = models.DecimalField("Количество", max_digits=12, decimal_places=3)

    class Meta:
        verbose_name = "Нормативная потребность в материале"
        verbose_name_plural = "Нормативная потребность в материалах"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="required_material_quantity_positive"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.material} × {self.quantity}"


class RequiredLabor(models.Model):
    position = models.ForeignKey(
        RegulationPosition,
        verbose_name="Позиция",
        on_delete=models.CASCADE,
        related_name="required_labors",
    )
    labor = models.ForeignKey(
        LaborResource, verbose_name="Трудовой ресурс", on_delete=models.PROTECT,
        related_name="requirements",
    )
    labor_intensity = models.DecimalField("Трудоёмкость, ч", max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Нормативная трудоёмкость"
        verbose_name_plural = "Нормативные трудозатраты"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(labor_intensity__gt=0),
                name="required_labor_intensity_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.labor} — {self.labor_intensity} ч"


class MaintenancePlan(models.Model):
    """План ТОР. Состояние плана задаётся ссылкой на WorkflowState."""

    name = models.CharField("Наименование", max_length=200)
    period_start = models.DateField("Начало периода")
    period_end = models.DateField("Окончание периода")
    state = models.ForeignKey(
        "workflow.WorkflowState",
        verbose_name="Состояние",
        on_delete=models.PROTECT,
        related_name="plans",
        limit_choices_to={"workflow__entity_type": "PLAN"},
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Создал",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_plans",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "План ТОР"
        verbose_name_plural = "Планы ТОР"
        ordering = ("-period_start",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(period_start__lte=models.F("period_end")),
                name="plan_period_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class MaintenanceWork(models.Model):
    """Работа ТОР по конкретному экземпляру оборудования (UC-04, UC-05, UC-06)."""

    class Category(models.TextChoices):
        PLANNED = "PLANNED", "Плановая"
        UNPLANNED = "UNPLANNED", "Внеплановая"

    instance = models.ForeignKey(
        "equipment.EquipmentInstance",
        verbose_name="Экземпляр оборудования",
        on_delete=models.CASCADE,
        related_name="works",
    )
    plan = models.ForeignKey(
        MaintenancePlan,
        verbose_name="План",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="works",
    )
    position = models.ForeignKey(
        RegulationPosition,
        verbose_name="Позиция регламента",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="works",
    )
    work_type = models.ForeignKey(
        WorkType, verbose_name="Вид работ", on_delete=models.PROTECT, related_name="works"
    )
    work_category = models.CharField(
        "Категория", max_length=20, choices=Category.choices, default=Category.PLANNED
    )
    planned_start = models.DateField("Плановое начало", null=True, blank=True)
    planned_end = models.DateField("Плановое окончание", null=True, blank=True)
    actual_start = models.DateTimeField("Фактическое начало", null=True, blank=True)
    actual_end = models.DateTimeField("Фактическое окончание", null=True, blank=True)
    state = models.ForeignKey(
        "workflow.WorkflowState",
        verbose_name="Состояние",
        on_delete=models.PROTECT,
        related_name="works",
        limit_choices_to={"workflow__entity_type": "WORK"},
    )
    description = models.TextField("Описание", blank=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Работа ТОР"
        verbose_name_plural = "Работы ТОР"
        ordering = ("-planned_start", "-id")
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(planned_start__isnull=True)
                    | models.Q(planned_end__isnull=True)
                    | models.Q(planned_start__lte=models.F("planned_end"))
                ),
                name="work_planned_period_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.work_type} — {self.instance}"


class WorkAssignment(models.Model):
    """Назначение сотрудника на работу: исполнитель или проверяющий (FR-24)."""

    class Role(models.TextChoices):
        PERFORMER = "PERFORMER", "Исполнитель"
        INSPECTOR = "INSPECTOR", "Проверяющий"

    work = models.ForeignKey(
        MaintenanceWork, verbose_name="Работа", on_delete=models.CASCADE,
        related_name="assignments",
    )
    employee = models.ForeignKey(
        "accounts.Employee", verbose_name="Сотрудник", on_delete=models.PROTECT,
        related_name="assignments",
    )
    assignment_role = models.CharField(
        "Роль", max_length=30, choices=Role.choices, default=Role.PERFORMER
    )

    class Meta:
        verbose_name = "Назначение на работу"
        verbose_name_plural = "Назначения на работы"
        constraints = [
            models.UniqueConstraint(
                fields=("work", "employee", "assignment_role"),
                name="uniq_work_employee_role",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.employee} — {self.get_assignment_role_display()}"


class WorkMaterialConsumption(models.Model):
    work = models.ForeignKey(
        MaintenanceWork, verbose_name="Работа", on_delete=models.CASCADE,
        related_name="material_consumptions",
    )
    material = models.ForeignKey(
        MaterialResource, verbose_name="Материал", on_delete=models.PROTECT,
        related_name="consumptions",
    )
    quantity = models.DecimalField("Количество", max_digits=12, decimal_places=3)

    class Meta:
        verbose_name = "Расход материала"
        verbose_name_plural = "Расход материалов"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=0),
                name="material_consumption_non_negative",
            ),
        ]


class WorkLaborConsumption(models.Model):
    work = models.ForeignKey(
        MaintenanceWork, verbose_name="Работа", on_delete=models.CASCADE,
        related_name="labor_consumptions",
    )
    employee = models.ForeignKey(
        "accounts.Employee", verbose_name="Сотрудник", on_delete=models.PROTECT,
        related_name="labor_consumptions",
    )
    labor_hours = models.DecimalField("Трудозатраты, ч", max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Фактические трудозатраты"
        verbose_name_plural = "Фактические трудозатраты"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(labor_hours__gte=0),
                name="labor_consumption_non_negative",
            ),
        ]


class FaultType(models.Model):
    name = models.CharField("Наименование", max_length=200, unique=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Тип неисправности"
        verbose_name_plural = "Классификатор неисправностей"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Diagnosis(models.Model):
    """Результаты диагностики экземпляра (UC-07)."""

    instance = models.ForeignKey(
        "equipment.EquipmentInstance",
        verbose_name="Экземпляр оборудования",
        on_delete=models.CASCADE,
        related_name="diagnoses",
    )
    employee = models.ForeignKey(
        "accounts.Employee", verbose_name="Сотрудник", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="diagnoses",
    )
    work = models.ForeignKey(
        MaintenanceWork, verbose_name="Работа", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="diagnoses",
    )
    diagnosis_date = models.DateTimeField("Дата диагностики", auto_now_add=True)
    conclusion = models.TextField("Заключение", blank=True)

    class Meta:
        verbose_name = "Диагностика"
        verbose_name_plural = "Диагностика"
        ordering = ("-diagnosis_date",)

    def __str__(self) -> str:
        return f"Диагностика {self.instance} от {self.diagnosis_date:%d.%m.%Y}"


class ParameterMeasurement(models.Model):
    """Фактическое значение параметра с отметкой о соответствии норме."""

    diagnosis = models.ForeignKey(
        Diagnosis, verbose_name="Диагностика", on_delete=models.CASCADE,
        related_name="measurements",
    )
    model_parameter = models.ForeignKey(
        "equipment.ModelParameter", verbose_name="Параметр модели",
        on_delete=models.CASCADE, related_name="measurements",
    )
    measured_value = models.DecimalField(
        "Значение", max_digits=14, decimal_places=3, null=True, blank=True
    )
    measured_text = models.CharField("Текстовое значение", max_length=200, blank=True)
    is_within_norm = models.BooleanField("В пределах нормы", null=True, blank=True)
    measurement_date = models.DateTimeField("Дата измерения", auto_now_add=True)

    class Meta:
        verbose_name = "Результат измерения"
        verbose_name_plural = "Результаты измерений"
        ordering = ("id",)

    def evaluate(self) -> bool | None:
        """Сравнение с нормативными ограничениями (FR-28).

        Для числовых значений используется PL/pgSQL-функция check_parameter_value
        (разд. 4.4.6 отчёта), для текстовых — сравнение с allowed_value.
        """
        restriction = self.model_parameter.restrictions.first()
        if restriction is None:
            return None

        if restriction.allowed_value:
            value = self.measured_text
            if value == "":
                return None
            return value.strip().lower() == restriction.allowed_value.strip().lower()

        if self.measured_value is None:
            return None

        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT check_parameter_value(%s, %s)",
                [self.model_parameter_id, self.measured_value],
            )
            return bool(cursor.fetchone()[0])

    def save(self, *args, **kwargs):
        self.is_within_norm = self.evaluate()
        super().save(*args, **kwargs)


class DetectedFault(models.Model):
    """Выявленная неисправность (UC-05, UC-07)."""

    instance = models.ForeignKey(
        "equipment.EquipmentInstance",
        verbose_name="Экземпляр оборудования",
        on_delete=models.CASCADE,
        related_name="faults",
    )
    work = models.ForeignKey(
        MaintenanceWork, verbose_name="Работа", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="faults",
    )
    fault_type = models.ForeignKey(
        FaultType, verbose_name="Тип неисправности", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="faults",
    )
    detection_date = models.DateTimeField("Дата обнаружения", auto_now_add=True)
    description = models.TextField("Описание")
    state = models.ForeignKey(
        "workflow.WorkflowState",
        verbose_name="Состояние",
        on_delete=models.PROTECT,
        related_name="faults",
        limit_choices_to={"workflow__entity_type": "FAULT"},
    )

    class Meta:
        verbose_name = "Выявленная неисправность"
        verbose_name_plural = "Выявленные неисправности"
        ordering = ("-detection_date",)

    def __str__(self) -> str:
        return f"{self.fault_type or 'Неисправность'} — {self.instance}"
