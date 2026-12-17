"""Сервисные операции учёта ТОР: списание материалов и трудозатрат.

Фактический расход формируется из нормативной потребности позиции регламента,
к которой привязана работа. Так сводный отчёт по материалам и трудозатратам
считается не «из воздуха», а на основании регламента и назначенных исполнителей.
"""
from decimal import Decimal

from .models import WorkAssignment, WorkLaborConsumption, WorkMaterialConsumption


def _performer(work):
    return (
        work.assignments.filter(assignment_role=WorkAssignment.Role.PERFORMER)
        .select_related("employee")
        .first()
    )


def apply_regulation_consumption(work, employee=None) -> tuple[int, int]:
    """Списать расход по нормативной позиции регламента.

    Возвращает количество созданных/обновлённых строк (материалы, трудозатраты).
    Операция идемпотентна: повторный вызов не удваивает расход.
    """
    position = work.position
    if position is None:
        return 0, 0

    material_rows = 0
    for required in position.required_materials.select_related("material"):
        WorkMaterialConsumption.objects.update_or_create(
            work=work,
            material=required.material,
            defaults={"quantity": required.quantity},
        )
        material_rows += 1

    performer = _performer(work)
    employee = employee or (performer.employee if performer else None)
    if employee is None:
        return material_rows, 0

    total_hours = sum(
        (required.labor_intensity for required in position.required_labors.all()),
        Decimal("0"),
    )
    if total_hours <= 0:
        return material_rows, 0

    WorkLaborConsumption.objects.update_or_create(
        work=work,
        employee=employee,
        defaults={"labor_hours": total_hours},
    )
    return material_rows, 1
