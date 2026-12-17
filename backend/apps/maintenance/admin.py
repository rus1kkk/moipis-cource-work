from django.contrib import admin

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


class RegulationPositionInline(admin.TabularInline):
    model = RegulationPosition
    extra = 0


class WorkAssignmentInline(admin.TabularInline):
    model = WorkAssignment
    extra = 0


@admin.register(MaintenanceRegulation)
class MaintenanceRegulationAdmin(admin.ModelAdmin):
    list_display = ("name", "model", "version", "valid_from", "valid_to")
    list_filter = ("model",)
    inlines = (RegulationPositionInline,)


@admin.register(MaintenanceWork)
class MaintenanceWorkAdmin(admin.ModelAdmin):
    list_display = (
        "id", "work_type", "instance", "work_category", "planned_start", "state",
    )
    list_filter = ("state", "work_category", "work_type")
    inlines = (WorkAssignmentInline,)


@admin.register(MaintenancePlan)
class MaintenancePlanAdmin(admin.ModelAdmin):
    list_display = ("name", "period_start", "period_end", "state")
    list_filter = ("state",)


@admin.register(DetectedFault)
class DetectedFaultAdmin(admin.ModelAdmin):
    list_display = ("id", "instance", "fault_type", "detection_date", "state")
    list_filter = ("state", "fault_type")


@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = ("id", "instance", "employee", "diagnosis_date")
    list_filter = ("instance",)


admin.site.register(WorkType)
admin.site.register(MaterialResource)
admin.site.register(LaborResource)
admin.site.register(RequiredMaterial)
admin.site.register(RequiredLabor)
admin.site.register(WorkMaterialConsumption)
admin.site.register(WorkLaborConsumption)
admin.site.register(FaultType)
admin.site.register(ParameterMeasurement)
admin.site.register(WorkAssignment)
admin.site.register(RegulationPosition)
