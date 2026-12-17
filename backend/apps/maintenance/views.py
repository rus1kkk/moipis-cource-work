"""Представления нормативных данных, планов, работ, диагностики и неисправностей."""
from django.http import Http404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.permissions import CanEditEquipment, CanEditNormalData, CanManageWorks
from apps.workflow.actions import TransitionMixin
from apps.workflow.errors import WorkflowError
from apps.workflow.models import EntityType
from apps.workflow.services import initial_state, log_initial_state, perform_transition

from .models import (
    DetectedFault,
    Diagnosis,
    FaultType,
    LaborResource,
    MaintenancePlan,
    MaintenanceRegulation,
    MaintenanceWork,
    MaterialResource,
    ParameterMeasurement,
    RegulationPosition,
    RequiredLabor,
    RequiredMaterial,
    WorkAssignment,
    WorkLaborConsumption,
    WorkMaterialConsumption,
    WorkType,
)
from .serializers import (
    DetectedFaultSerializer,
    DiagnosisSerializer,
    FaultTypeSerializer,
    LaborResourceSerializer,
    MaintenancePlanSerializer,
    MaintenanceRegulationSerializer,
    MaintenanceWorkSerializer,
    MaterialResourceSerializer,
    ParameterMeasurementSerializer,
    RegulationPositionSerializer,
    RequiredLaborSerializer,
    RequiredMaterialSerializer,
    WorkAssignmentSerializer,
    WorkLaborConsumptionSerializer,
    WorkMaterialConsumptionSerializer,
    WorkTypeSerializer,
)


class ReadOnlyForOthersMixin:
    """Чтение — всем авторизованным, изменения — только ролям из permission_classes."""

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class StatefulCreateMixin:
    """При создании объекта подставляет начальное состояние из схемы."""

    entity_type: str = ""

    def perform_create(self, serializer):
        if "state" not in serializer.validated_data:
            state = initial_state(self.entity_type)
            if state is None:
                from rest_framework.exceptions import ValidationError

                raise ValidationError(
                    {"state": "Для этого типа объекта не настроена схема состояний."}
                )
            serializer.save(state=state)
        else:
            serializer.save()
        log_initial_state(serializer.instance, self.request.user)


class WorkTypeViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = WorkType.objects.all()
    serializer_class = WorkTypeSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("name",)


class MaterialResourceViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = MaterialResource.objects.select_related("unit")
    serializer_class = MaterialResourceSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("name",)


class LaborResourceViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = LaborResource.objects.all()
    serializer_class = LaborResourceSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("profession",)


class MaintenanceRegulationViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = (
        MaintenanceRegulation.objects.select_related("model")
        .prefetch_related(
            "positions",
            "positions__work_type",
            "positions__required_materials__material",
            "positions__required_labors__labor",
        )
    )
    serializer_class = MaintenanceRegulationSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("model",)
    search_fields = ("name", "version")


class RegulationPositionViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = RegulationPosition.objects.select_related("regulation", "work_type")
    serializer_class = RegulationPositionSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("regulation", "work_type")


class RequiredMaterialViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = RequiredMaterial.objects.select_related("material", "position")
    serializer_class = RequiredMaterialSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("position",)


class RequiredLaborViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = RequiredLabor.objects.select_related("labor", "position")
    serializer_class = RequiredLaborSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("position",)


class MaintenancePlanViewSet(
    TransitionMixin, ReadOnlyForOthersMixin, StatefulCreateMixin, viewsets.ModelViewSet
):
    """Планы ТОР с переходами состояний (например Черновик → Утверждён)."""

    queryset = MaintenancePlan.objects.select_related("state", "created_by")
    serializer_class = MaintenancePlanSerializer
    permission_classes = (CanManageWorks,)
    entity_type = EntityType.PLAN
    filterset_fields = ("state",)
    search_fields = ("name",)
    ordering_fields = ("period_start", "period_end", "created_at")

    def perform_create(self, serializer):
        state = serializer.validated_data.get("state") or initial_state(self.entity_type)
        serializer.save(created_by=self.request.user, state=state)
        log_initial_state(serializer.instance, self.request.user)


class MaintenanceWorkViewSet(
    TransitionMixin, ReadOnlyForOthersMixin, StatefulCreateMixin, viewsets.ModelViewSet
):
    """Работы ТОР: создание, учёт выполнения и переходы состояний."""

    queryset = (
        MaintenanceWork.objects.select_related(
            "instance", "instance__model", "work_type", "state", "plan", "position"
        ).prefetch_related(
            "assignments",
            "assignments__employee",
            "material_consumptions__material__unit",
            "labor_consumptions__employee",
        )
    )
    serializer_class = MaintenanceWorkSerializer
    permission_classes = (CanManageWorks,)
    entity_type = EntityType.WORK
    filterset_fields = ("instance", "plan", "work_type", "state", "work_category")
    search_fields = ("description", "work_type__name", "instance__inventory_number")
    ordering_fields = ("planned_start", "planned_end", "created_at")

    def get_queryset(self):
        qs = super().get_queryset()
        mine = self.request.query_params.get("mine")
        if mine in ("1", "true", "True"):
            employee = getattr(self.request.user, "employee", None)
            if employee:
                qs = qs.filter(assignments__employee=employee).distinct()
        return qs

    @action(detail=True, methods=["post"], url_path="register-execution")
    def register_execution(self, request, pk=None):
        """Регистрация фактических дат и результатов (UC-06, FR-25, FR-26)."""
        from django.utils import timezone

        from .services import apply_regulation_consumption

        work = self.get_object()
        actual_start = request.data.get("actual_start")
        actual_end = request.data.get("actual_end")

        if actual_start:
            work.actual_start = actual_start
        elif work.actual_start is None:
            work.actual_start = timezone.now()

        if actual_end:
            work.actual_end = actual_end

        if request.data.get("description"):
            work.description = request.data["description"]

        work.save()

        # при закрытии факта списываем материалы и трудозатраты по регламенту
        if work.actual_end is not None:
            apply_regulation_consumption(work)

        # перечитываем объект, иначе prefetch-кэш вернёт расход до списания
        work = self.get_queryset().get(pk=work.pk)
        return Response(self.get_serializer(work).data)

    @action(detail=True, methods=["post"], url_path="write-off")
    def write_off(self, request, pk=None):
        """Списать материалы и трудозатраты по нормативной позиции регламента."""
        from .services import apply_regulation_consumption

        work = self.get_object()
        if work.position is None:
            return Response(
                {"detail": "Работа не привязана к позиции регламента — списание невозможно."},
                status=400,
            )
        materials, labors = apply_regulation_consumption(work)
        work = self.get_queryset().get(pk=work.pk)
        return Response(
            {
                "materials": materials,
                "labors": labors,
                "work": self.get_serializer(work).data,
            }
        )

    @action(detail=True, methods=["post"], url_path="register-diagnosis")
    def register_diagnosis(self, request, pk=None):
        """Регистрация результатов диагностики в рамках работы (UC-07)."""
        work = self.get_object()
        diagnosis = Diagnosis.objects.create(
            instance=work.instance,
            employee_id=request.data.get("employee") or getattr(request.user, "employee_id", None),
            work=work,
            conclusion=request.data.get("conclusion", ""),
        )
        for measurement in request.data.get("measurements", []):
            ParameterMeasurement.objects.create(
                diagnosis=diagnosis,
                model_parameter_id=measurement["model_parameter"],
                measured_value=measurement.get("measured_value"),
                measured_text=measurement.get("measured_text", ""),
            )
        diagnosis.refresh_from_db()
        return Response(DiagnosisSerializer(diagnosis).data, status=201)


class WorkAssignmentViewSet(viewsets.ModelViewSet):
    queryset = WorkAssignment.objects.select_related("employee", "work")
    serializer_class = WorkAssignmentSerializer
    permission_classes = (CanManageWorks,)
    filterset_fields = ("work", "employee", "assignment_role")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class WorkMaterialConsumptionViewSet(viewsets.ModelViewSet):
    queryset = WorkMaterialConsumption.objects.select_related("material", "work")
    serializer_class = WorkMaterialConsumptionSerializer
    permission_classes = (CanManageWorks,)
    filterset_fields = ("work",)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class WorkLaborConsumptionViewSet(viewsets.ModelViewSet):
    queryset = WorkLaborConsumption.objects.select_related("employee", "work")
    serializer_class = WorkLaborConsumptionSerializer
    permission_classes = (CanManageWorks,)
    filterset_fields = ("work",)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class FaultTypeViewSet(ReadOnlyForOthersMixin, viewsets.ModelViewSet):
    queryset = FaultType.objects.all()
    serializer_class = FaultTypeSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("name",)


class DiagnosisViewSet(viewsets.ModelViewSet):
    queryset = Diagnosis.objects.select_related("instance", "employee").prefetch_related(
        "measurements", "measurements__model_parameter", "measurements__model_parameter__parameter"
    )
    serializer_class = DiagnosisSerializer
    permission_classes = (CanManageWorks,)
    filterset_fields = ("instance", "employee", "work")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class ParameterMeasurementViewSet(viewsets.ModelViewSet):
    queryset = ParameterMeasurement.objects.select_related("model_parameter", "diagnosis")
    serializer_class = ParameterMeasurementSerializer
    permission_classes = (CanManageWorks,)
    filterset_fields = ("diagnosis", "is_within_norm")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class DetectedFaultViewSet(
    TransitionMixin, ReadOnlyForOthersMixin, StatefulCreateMixin, viewsets.ModelViewSet
):
    """Неисправности с переходами состояний (Открыта → В работе → Устранена)."""

    queryset = DetectedFault.objects.select_related("instance", "fault_type", "state", "work")
    serializer_class = DetectedFaultSerializer
    permission_classes = (CanManageWorks,)
    entity_type = EntityType.FAULT
    filterset_fields = ("instance", "fault_type", "state")
    search_fields = ("description",)

    def get_queryset(self):
        qs = super().get_queryset()
        instance = self.request.query_params.get("equipment")
        if instance:
            qs = qs.filter(instance_id=instance)
        return qs