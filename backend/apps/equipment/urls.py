from rest_framework.routers import DefaultRouter

from .views import (
    EquipmentComponentViewSet,
    EquipmentInstanceViewSet,
    EquipmentModelViewSet,
    ManufacturerViewSet,
    ModelParameterViewSet,
    ParameterRestrictionViewSet,
    ParameterViewSet,
    UnitOfMeasureViewSet,
)

router = DefaultRouter()
router.register("manufacturers", ManufacturerViewSet, basename="manufacturer")
router.register("units", UnitOfMeasureViewSet, basename="unit")
router.register("equipment-models", EquipmentModelViewSet, basename="equipment-model")
router.register("equipment-components", EquipmentComponentViewSet, basename="equipment-component")
router.register("equipment-instances", EquipmentInstanceViewSet, basename="equipment-instance")
router.register("parameters", ParameterViewSet, basename="parameter")
router.register("model-parameters", ModelParameterViewSet, basename="model-parameter")
router.register("parameter-restrictions", ParameterRestrictionViewSet, basename="parameter-restriction")

urlpatterns = router.urls
