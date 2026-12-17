from rest_framework.routers import DefaultRouter

from .views import (
    DetectedFaultViewSet,
    DiagnosisViewSet,
    FaultTypeViewSet,
    LaborResourceViewSet,
    MaintenancePlanViewSet,
    MaintenanceRegulationViewSet,
    MaintenanceWorkViewSet,
    MaterialResourceViewSet,
    ParameterMeasurementViewSet,
    RegulationPositionViewSet,
    RequiredLaborViewSet,
    RequiredMaterialViewSet,
    WorkAssignmentViewSet,
    WorkLaborConsumptionViewSet,
    WorkMaterialConsumptionViewSet,
    WorkTypeViewSet,
)

router = DefaultRouter()
router.register("work-types", WorkTypeViewSet, basename="work-type")
router.register("materials", MaterialResourceViewSet, basename="material")
router.register("labors", LaborResourceViewSet, basename="labor")
router.register("regulations", MaintenanceRegulationViewSet, basename="regulation")
router.register("regulation-positions", RegulationPositionViewSet, basename="regulation-position")
router.register("required-materials", RequiredMaterialViewSet, basename="required-material")
router.register("required-labors", RequiredLaborViewSet, basename="required-labor")
router.register("plans", MaintenancePlanViewSet, basename="plan")
router.register("works", MaintenanceWorkViewSet, basename="work")
router.register("assignments", WorkAssignmentViewSet, basename="assignment")
router.register("material-consumptions", WorkMaterialConsumptionViewSet, basename="material-consumption")
router.register("labor-consumptions", WorkLaborConsumptionViewSet, basename="labor-consumption")
router.register("fault-types", FaultTypeViewSet, basename="fault-type")
router.register("diagnoses", DiagnosisViewSet, basename="diagnosis")
router.register("measurements", ParameterMeasurementViewSet, basename="measurement")
router.register("faults", DetectedFaultViewSet, basename="fault")

urlpatterns = router.urls
