"""Сериализаторы оборудования и параметров."""
from rest_framework import serializers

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


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = ("id", "name", "country")


class UnitOfMeasureSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitOfMeasure
        fields = ("id", "name", "symbol")


class EquipmentModelSerializer(serializers.ModelSerializer):
    manufacturer_name = serializers.CharField(source="manufacturer.name", read_only=True)

    class Meta:
        model = EquipmentModel
        fields = (
            "id", "name", "designation", "description",
            "manufacturer", "manufacturer_name",
        )


class EquipmentComponentSerializer(serializers.ModelSerializer):
    component_name = serializers.CharField(source="component_model.name", read_only=True)
    component_designation = serializers.CharField(
        source="component_model.designation", read_only=True
    )

    class Meta:
        model = EquipmentComponent
        fields = (
            "id", "parent_model", "component_model",
            "component_name", "component_designation", "quantity",
        )

    def validate(self, attrs):
        parent = attrs.get("parent_model") or getattr(self.instance, "parent_model", None)
        component = attrs.get("component_model") or getattr(
            self.instance, "component_model", None
        )
        if parent and component and parent.pk == component.pk:
            raise serializers.ValidationError(
                "Модель не может содержать саму себя в составе."
            )
        return attrs


class EquipmentInstanceSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)
    model_designation = serializers.CharField(source="model.designation", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = EquipmentInstance
        fields = (
            "id", "model", "model_name", "model_designation",
            "serial_number", "inventory_number", "commissioning_date",
            "department", "department_name", "location", "operating_condition",
        )


class ParameterSerializer(serializers.ModelSerializer):
    unit_symbol = serializers.CharField(source="unit.symbol", read_only=True)

    class Meta:
        model = Parameter
        fields = ("id", "name", "description", "unit", "unit_symbol", "data_type")


class ParameterRestrictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParameterRestriction
        fields = (
            "id", "model_parameter", "min_value", "max_value",
            "allowed_value", "description",
        )


class ModelParameterSerializer(serializers.ModelSerializer):
    parameter_name = serializers.CharField(source="parameter.name", read_only=True)
    unit_symbol = serializers.CharField(source="parameter.unit.symbol", read_only=True)
    data_type = serializers.CharField(source="parameter.data_type", read_only=True)
    restrictions = ParameterRestrictionSerializer(many=True, read_only=True)

    class Meta:
        model = ModelParameter
        fields = (
            "id", "model", "parameter", "parameter_name", "unit_symbol",
            "data_type", "is_required", "restrictions",
        )
