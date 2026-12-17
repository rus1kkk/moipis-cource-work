"""Модели оборудования, его состава и контролируемых параметров.

Соответствует разд. 3.3.2 (таблицы 3.5, 3.6) и листингам 4.2–4.3 документа.
"""
from django.db import models


class Manufacturer(models.Model):
    name = models.CharField("Наименование", max_length=200)
    country = models.CharField("Страна", max_length=100, blank=True)

    class Meta:
        verbose_name = "Изготовитель"
        verbose_name_plural = "Изготовители"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class UnitOfMeasure(models.Model):
    name = models.CharField("Наименование", max_length=100)
    symbol = models.CharField("Обозначение", max_length=20, unique=True)

    class Meta:
        verbose_name = "Единица измерения"
        verbose_name_plural = "Единицы измерения"
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name} ({self.symbol})"


class EquipmentModel(models.Model):
    """Модель (тип) оборудования — например, сервер «Гравитон» C2242AA."""

    name = models.CharField("Наименование", max_length=200)
    designation = models.CharField("Обозначение", max_length=100, unique=True)
    description = models.TextField("Описание", blank=True)
    manufacturer = models.ForeignKey(
        Manufacturer,
        verbose_name="Изготовитель",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="models",
    )

    class Meta:
        verbose_name = "Модель оборудования"
        verbose_name_plural = "Модели оборудования"
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name} ({self.designation})"


class EquipmentComponent(models.Model):
    """Состав модели: какая модель-компонент и в каком количестве входит."""

    parent_model = models.ForeignKey(
        EquipmentModel,
        verbose_name="Модель",
        on_delete=models.CASCADE,
        related_name="components",
    )
    component_model = models.ForeignKey(
        EquipmentModel,
        verbose_name="Компонент",
        on_delete=models.PROTECT,
        related_name="included_in",
    )
    quantity = models.PositiveIntegerField("Количество", default=1)

    class Meta:
        verbose_name = "Позиция состава"
        verbose_name_plural = "Состав оборудования"
        constraints = [
            models.UniqueConstraint(
                fields=("parent_model", "component_model"),
                name="uniq_component_in_model",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="component_quantity_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.parent_model} ← {self.component_model} × {self.quantity}"


class EquipmentInstance(models.Model):
    """Физический экземпляр оборудования."""

    model = models.ForeignKey(
        EquipmentModel,
        verbose_name="Модель",
        on_delete=models.PROTECT,
        related_name="instances",
    )
    serial_number = models.CharField(
        "Заводской номер", max_length=100, unique=True, null=True, blank=True
    )
    inventory_number = models.CharField(
        "Инвентарный номер", max_length=100, unique=True, null=True, blank=True
    )
    commissioning_date = models.DateField("Дата ввода в эксплуатацию", null=True, blank=True)
    department = models.ForeignKey(
        "accounts.Department",
        verbose_name="Подразделение",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="instances",
    )
    location = models.CharField("Место установки", max_length=200, blank=True)
    operating_condition = models.CharField("Условия эксплуатации", max_length=100, blank=True)

    class Meta:
        verbose_name = "Экземпляр оборудования"
        verbose_name_plural = "Экземпляры оборудования"
        ordering = ("inventory_number",)

    def __str__(self) -> str:
        return self.inventory_number or self.serial_number or f"Экземпляр #{self.pk}"


class Parameter(models.Model):
    """Классификатор технических параметров."""

    class DataType(models.TextChoices):
        NUMERIC = "NUMERIC", "Числовой"
        TEXT = "TEXT", "Текстовый"
        BOOLEAN = "BOOLEAN", "Логический"

    name = models.CharField("Наименование", max_length=200)
    description = models.TextField("Описание", blank=True)
    unit = models.ForeignKey(
        UnitOfMeasure,
        verbose_name="Единица измерения",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parameters",
    )
    data_type = models.CharField(
        "Тип данных", max_length=20, choices=DataType.choices, default=DataType.NUMERIC
    )

    class Meta:
        verbose_name = "Параметр"
        verbose_name_plural = "Параметры"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class ModelParameter(models.Model):
    """Параметр, применимый к конкретной модели оборудования."""

    model = models.ForeignKey(
        EquipmentModel,
        verbose_name="Модель",
        on_delete=models.CASCADE,
        related_name="model_parameters",
    )
    parameter = models.ForeignKey(
        Parameter,
        verbose_name="Параметр",
        on_delete=models.CASCADE,
        related_name="model_parameters",
    )
    is_required = models.BooleanField("Обязательный", default=False)

    class Meta:
        verbose_name = "Параметр модели"
        verbose_name_plural = "Параметры моделей"
        constraints = [
            models.UniqueConstraint(
                fields=("model", "parameter"), name="uniq_model_parameter"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.model} — {self.parameter}"


class ParameterRestriction(models.Model):
    """Нормативное ограничение значения параметра (FR-13)."""

    model_parameter = models.ForeignKey(
        ModelParameter,
        verbose_name="Параметр модели",
        on_delete=models.CASCADE,
        related_name="restrictions",
    )
    min_value = models.DecimalField(
        "Минимум", max_digits=14, decimal_places=3, null=True, blank=True
    )
    max_value = models.DecimalField(
        "Максимум", max_digits=14, decimal_places=3, null=True, blank=True
    )
    allowed_value = models.CharField("Допустимое значение", max_length=200, blank=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Ограничение параметра"
        verbose_name_plural = "Ограничения параметров"
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(min_value__isnull=True)
                    | models.Q(max_value__isnull=True)
                    | models.Q(min_value__lte=models.F("max_value"))
                ),
                name="restriction_min_le_max",
            ),
        ]

    def check_value(self, value) -> bool:
        """Проверка фактического значения на соответствие ограничению (FR-28)."""
        if self.allowed_value:
            return str(value).strip().lower() == self.allowed_value.strip().lower()
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return False
        if self.min_value is not None and numeric < float(self.min_value):
            return False
        if self.max_value is not None and numeric > float(self.max_value):
            return False
        return True

    def __str__(self) -> str:
        if self.allowed_value:
            return f"= {self.allowed_value}"
        return f"[{self.min_value if self.min_value is not None else '−∞'}; " \
               f"{self.max_value if self.max_value is not None else '+∞'}]"
