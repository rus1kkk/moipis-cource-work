"""Отчёты для руководителя подразделения (UC-09, FR-37)."""
from datetime import date

from django.db.models import Count, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.maintenance.models import (
    DetectedFault,
    MaintenanceWork,
    WorkLaborConsumption,
    WorkMaterialConsumption,
)
from apps.workflow.models import WorkflowTransitionLog


def _parse_date(value, default):
    if not value:
        return default
    try:
        return date.fromisoformat(value)
    except ValueError:
        return default


class SummaryReportView(APIView):
    """Сводка по работам, срокам, неисправностям и затратам."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        qs = MaintenanceWork.objects.select_related("state", "instance", "work_type")
        if request.query_params.get("department"):
            qs = qs.filter(instance__department_id=request.query_params["department"])
        if request.query_params.get("date_from"):
            qs = qs.filter(
                planned_start__gte=_parse_date(request.query_params["date_from"], date.min)
            )
        if request.query_params.get("date_to"):
            qs = qs.filter(
                planned_end__lte=_parse_date(request.query_params["date_to"], date.max)
            )

        by_state = list(
            qs.values("state__code", "state__name", "state__color", "state__is_final")
            .annotate(count=Count("id"))
            .order_by("state__sort_order")
        )
        total = qs.count()
        completed = qs.filter(state__is_final=True).count()

        overdue = qs.filter(
            state__is_final=False,
            planned_end__lt=date.today(),
        ).count()

        materials = list(
            WorkMaterialConsumption.objects.values("material__name", "material__unit__symbol")
            .annotate(total=Sum("quantity"))
            .order_by("-total")
        )
        labor = list(
            WorkLaborConsumption.objects.values("employee__full_name")
            .annotate(total=Sum("labor_hours"))
            .order_by("-total")
        )
        # построчная расшифровка: по каким работам списан расход
        materials_by_work = list(
            WorkMaterialConsumption.objects.select_related(
                "work", "work__work_type", "material", "material__unit"
            )
            .order_by("-work__planned_start")
            .values(
                "work_id",
                "work__work_type__name",
                "material__name",
                "material__unit__symbol",
                "quantity",
            )
        )
        labor_by_work = list(
            WorkLaborConsumption.objects.select_related(
                "work", "work__work_type", "employee"
            )
            .order_by("-work__planned_start")
            .values(
                "work_id",
                "work__work_type__name",
                "employee__full_name",
                "labor_hours",
            )
        )
        written_off_works = len(
            set(WorkMaterialConsumption.objects.values_list("work_id", flat=True))
            | set(WorkLaborConsumption.objects.values_list("work_id", flat=True))
        )

        recent_transitions = list(
            WorkflowTransitionLog.objects.select_related(
                "from_state", "to_state", "user", "user__employee"
            )[:10].values(
                "entity_type",
                "object_id",
                "from_state__name",
                "to_state__name",
                "to_state__color",
                "created_at",
                "user__login",
            )
        )

        return Response(
            {
                "total_works": total,
                "completed_works": completed,
                "in_progress_works": total - completed,
                "overdue_works": overdue,
                "completion_rate": round(completed / total * 100, 1) if total else 0,
                "works_by_state": by_state,
                "open_faults": DetectedFault.objects.filter(state__is_final=False).count(),
                "materials_consumption": materials,
                "labor_consumption": labor,
                "materials_by_work": materials_by_work,
                "labor_by_work": labor_by_work,
                "written_off_works": written_off_works,
                "recent_transitions": recent_transitions,
                "equipment_total": MaintenanceWork.objects.values("instance").distinct().count(),
            }
        )


class EquipmentHistoryView(APIView):
    """История обслуживания экземпляра оборудования (FR-21, FR-32, FR-36)."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, instance_id: int):
        works = MaintenanceWork.objects.filter(instance_id=instance_id).select_related(
            "work_type", "state", "plan"
        )
        diagnoses = (
            DetectedFault.objects.filter(instance_id=instance_id)
            .select_related("fault_type", "state")
        )
        return Response(
            {
                "works": [
                    {
                        "id": w.id,
                        "work_type": w.work_type.name,
                        "category": w.get_work_category_display(),
                        "planned_start": w.planned_start,
                        "actual_start": w.actual_start,
                        "actual_end": w.actual_end,
                        "state": w.state.name,
                        "state_color": w.state.color,
                        "description": w.description,
                    }
                    for w in works.order_by("-planned_start")
                ],
                "faults": [
                    {
                        "id": f.id,
                        "fault_type": f.fault_type.name if f.fault_type else None,
                        "detection_date": f.detection_date,
                        "description": f.description,
                        "state": f.state.name,
                        "state_color": f.state.color,
                    }
                    for f in diagnoses.order_by("-detection_date")
                ],
            }
        )
