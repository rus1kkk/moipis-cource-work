from django.contrib import admin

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


class EquipmentComponentInline(admin.TabularInline):
    model = EquipmentComponent
    fk_name = "parent_model"
    extra = 1


class ModelParameterInline(admin.TabularInline):
    model = ModelParameter
    extra = 1


@admin.register(EquipmentModel)
class EquipmentModelAdmin(admin.ModelAdmin):
    list_display = ("name", "designation", "manufacturer")
    search_fields = ("name", "designation")
    inlines = (EquipmentComponentInline, ModelParameterInline)


@admin.register(EquipmentInstance)
class EquipmentInstanceAdmin(admin.ModelAdmin):
    list_display = ("inventory_number", "serial_number", "model", "department", "location")
    search_fields = ("inventory_number", "serial_number")
    list_filter = ("model", "department")


@admin.register(Parameter)
class ParameterAdmin(admin.ModelAdmin):
    list_display = ("name", "unit", "data_type")
    search_fields = ("name",)


admin.site.register(Manufacturer)
admin.site.register(UnitOfMeasure)
admin.site.register(EquipmentComponent)
admin.site.register(ModelParameter)
admin.site.register(ParameterRestriction)
