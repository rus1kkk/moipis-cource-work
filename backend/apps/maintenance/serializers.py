"""Сериализаторы нормативных данных, планирования и учёта ТОР."""
from rest_framework import serializers

from apps.equipment.models import ModelParameter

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


class WorkTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkType
        fields = ("id", "name", "description")


class MaterialResourceSerializer(serializers.ModelSerializer):
    unit_symbol = serializers.CharField(source="unit.symbol", read_only=True)

    class Meta:
        model = MaterialResource
        fields = ("id", "name", "unit", "unit_symbol", "description")


class LaborResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = LaborResource
        fields = ("id", "profession", "qualification")


class RequiredMaterialSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    unit_symbol = serializers.CharField(source="material.unit.symbol", read_only=True)

    class Meta:
        model = RequiredMaterial
        fields = ("id", "position", "material", "material_name", "unit_symbol", "quantity")


class RequiredLaborSerializer(serializers.ModelSerializer):
    labor_name = serializers.CharField(source="labor.profession", read_only=True)

    class Meta:
        model = RequiredLabor
        fields = ("id", "position", "labor", "labor_name", "labor_intensity")


class RegulationPositionSerializer(serializers.ModelSerializer):
    work_type_name = serializers.CharField(source="work_type.name", read_only=True)
    required_materials = RequiredMaterialSerializer(many=True, read_only=True)
    required_labors = RequiredLaborSerializer(many=True, read_only=True)

    class Meta:
        model = RegulationPosition
        fields = (
            "id", "regulation", "work_type", "work_type_name", "sequence_number",
            "interval_value", "interval_unit", "description",
            "required_materials", "required_labors",
        )


class MaintenanceRegulationSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)
    model_designation = serializers.CharField(source="model.designation", read_only=True)
    positions = RegulationPositionSerializer(many=True, read_only=True)

    class Meta:
        model = MaintenanceRegulation
        fields = (
            "id", "model", "model_name", "model_designation", "name", "version",
            "description", "valid_from", "valid_to", "positions",
        )


class StateBriefSerializer(serializers.Serializer):
    """Краткие сведения о состоянии для отображения в списках."""

    id = serializers.IntegerField()
    code = serializers.CharField()
    name = serializers.CharField()
    color = serializers.CharField()
    is_final = serializers.BooleanField()


class WorkAssignmentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    role_display = serializers.CharField(source="get_assignment_role_display", read_only=True)

    class Meta:
        model = WorkAssignment
        fields = (
            "id", "work", "employee", "employee_name", "assignment_role", "role_display",
        )


class WorkMaterialConsumptionSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    unit_symbol = serializers.CharField(source="material.unit.symbol", read_only=True)

    class Meta:
        model = WorkMaterialConsumption
        fields = (
            "id", "work", "material", "material_name", "unit_symbol", "quantity",
        )


class WorkLaborConsumptionSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = WorkLaborConsumption
        fields = ("id", "work", "employee", "employee_name", "labor_hours")


class MaintenancePlanSerializer(serializers.ModelSerializer):
    state_info = StateBriefSerializer(source="state", read_only=True)
    created_by_name = serializers.CharField(source="created_by.login", read_only=True)
    works_count = serializers.IntegerField(source="works.count", read_only=True)

    class Meta:
        model = MaintenancePlan
        fields = (
            "id", "name", "period_start", "period_end", "description",
            "state", "state_info", "created_by", "created_by_name",
            "created_at", "works_count",
        )
        read_only_fields = ("created_by", "created_at")
        # состояние не обязательно: при создании его подставляет
        # perform_create из начального состояния схемы workflow
        extra_kwargs = {"state": {"required": False}}


class MaintenanceWorkSerializer(serializers.ModelSerializer):
    instance_label = serializers.SerializerMethodField()
    model_name = serializers.CharField(source="instance.model.name", read_only=True)
    work_type_name = serializers.CharField(source="work_type.name", read_only=True)
    state_info = StateBriefSerializer(source="state", read_only=True)
    assignments = WorkAssignmentSerializer(many=True, read_only=True)
    material_consumptions = WorkMaterialConsumptionSerializer(many=True, read_only=True)
    labor_consumptions = WorkLaborConsumptionSerializer(many=True, read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True)
    category_display = serializers.CharField(source="get_work_category_display", read_only=True)
    is_overdue = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceWork
        fields = (
            "id", "instance", "instance_label", "model_name", "plan", "plan_name",
            "position", "work_type", "work_type_name", "work_category",
            "category_display", "planned_start", "planned_end", "actual_start",
            "actual_end", "state", "state_info", "description", "created_at",
            "assignments", "material_consumptions", "labor_consumptions", "is_overdue",
        )
        read_only_fields = ("created_at",)
        # состояние не обязательно: при создании его подставляет
        # perform_create из начального состояния схемы workflow
        extra_kwargs = {"state": {"required": False}}

    def get_instance_label(self, obj) -> str:
        return str(obj.instance)

    def get_is_overdue(self, obj) -> bool:
        from django.utils import timezone

        if obj.state and obj.state.is_final:
            return False
        if not obj.planned_end:
            return False
        return obj.planned_end < timezone.localdate()


class FaultTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = FaultType
        fields = ("id", "name", "description")


class ParameterMeasurementSerializer(serializers.ModelSerializer):
    parameter_name = serializers.CharField(
        source="model_parameter.parameter.name", read_only=True
    )
    unit_symbol = serializers.CharField(
        source="model_parameter.parameter.unit.symbol", read_only=True
    )

    class Meta:
        model = ParameterMeasurement
        fields = (
            "id", "diagnosis", "model_parameter", "parameter_name", "unit_symbol",
            "measured_value", "measured_text", "is_within_norm", "measurement_date",
        )
        read_only_fields = ("is_within_norm", "measurement_date")


class DiagnosisSerializer(serializers.ModelSerializer):
    measurements = ParameterMeasurementSerializer(many=True, read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    instance_label = serializers.SerializerMethodField()

    def get_instance_label(self, obj) -> str:
        return str(obj.instance)

    class Meta:
        model = Diagnosis
        fields = (
            "id", "instance", "instance_label", "employee", "employee_name",
            "work", "diagnosis_date", "conclusion", "measurements",
        )
        read_only_fields = ("diagnosis_date",)


class DetectedFaultSerializer(serializers.ModelSerializer):
    fault_type_name = serializers.CharField(source="fault_type.name", read_only=True)
    state_info = StateBriefSerializer(source="state", read_only=True)
    instance_label = serializers.CharField(source="instance.__str__", read_only=True)

    class Meta:
        model = DetectedFault
        fields = (
            "id", "instance", "instance_label", "work", "fault_type",
            "fault_type_name", "detection_date", "description", "state", "state_info",
        )
        read_only_fields = ("detection_date",)
        # состояние не обязательно: при создании его подставляет
        # perform_create из начального состояния схемы workflow
        extra_kwargs = {"state": {"required": False}}
