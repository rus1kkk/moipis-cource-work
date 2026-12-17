"""Представления оборудования (FR-15…FR-21)."""
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.permissions import CanEditEquipment, CanEditNormalData

from .models import (
    EquipmentComponent,
    EquipmentInstance,
    EquipmentModel,
    Manufacturer,
    ModelParameter,
    Parameter,
    ParameterRestriction,
    UnitOfMeasure,
)
from .serializers import (
    EquipmentComponentSerializer,
    EquipmentInstanceSerializer,
    EquipmentModelSerializer,
    ManufacturerSerializer,
    ModelParameterSerializer,
    ParameterRestrictionSerializer,
    ParameterSerializer,
    UnitOfMeasureSerializer,
)


class EquipmentModelViewSet(viewsets.ModelViewSet):
    queryset = EquipmentModel.objects.select_related("manufacturer")
    serializer_class = EquipmentModelSerializer
    permission_classes = (CanEditEquipment,)
    search_fields = ("name", "designation")
    filterset_fields = ("manufacturer",)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()

    @action(detail=True, methods=["get"])
    def composition(self, request, pk=None):
        qs = self.get_object().components.select_related("component_model")
        return Response(EquipmentComponentSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def parameters(self, request, pk=None):
        qs = self.get_object().model_parameters.select_related("parameter", "parameter__unit")
        return Response(ModelParameterSerializer(qs, many=True).data)


class EquipmentComponentViewSet(viewsets.ModelViewSet):
    queryset = EquipmentComponent.objects.select_related("parent_model", "component_model")
    serializer_class = EquipmentComponentSerializer
    permission_classes = (IsAuthenticated,)
    filterset_fields = ("parent_model",)


class EquipmentInstanceViewSet(viewsets.ModelViewSet):
    queryset = EquipmentInstance.objects.select_related("model", "department")
    serializer_class = EquipmentInstanceSerializer
    permission_classes = (CanEditEquipment,)
    search_fields = ("inventory_number", "serial_number", "location")
    filterset_fields = ("model", "department")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class ManufacturerViewSet(viewsets.ModelViewSet):
    queryset = Manufacturer.objects.all()
    serializer_class = ManufacturerSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("name",)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class UnitOfMeasureViewSet(viewsets.ModelViewSet):
    queryset = UnitOfMeasure.objects.all()
    serializer_class = UnitOfMeasureSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("name", "symbol")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class ParameterViewSet(viewsets.ModelViewSet):
    queryset = Parameter.objects.select_related("unit")
    serializer_class = ParameterSerializer
    permission_classes = (CanEditNormalData,)
    search_fields = ("name",)
    filterset_fields = ("data_type",)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class ModelParameterViewSet(viewsets.ModelViewSet):
    queryset = ModelParameter.objects.select_related("model", "parameter").prefetch_related("restrictions")
    serializer_class = ModelParameterSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("model", "parameter")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class ParameterRestrictionViewSet(viewsets.ModelViewSet):
    queryset = ParameterRestriction.objects.select_related("model_parameter")
    serializer_class = ParameterRestrictionSerializer
    permission_classes = (CanEditNormalData,)
    filterset_fields = ("model_parameter",)

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()
