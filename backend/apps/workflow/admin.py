from django.contrib import admin

from .models import Workflow, WorkflowState, WorkflowTransition, WorkflowTransitionLog


class WorkflowStateInline(admin.TabularInline):
    model = WorkflowState
    extra = 0


class WorkflowTransitionInline(admin.TabularInline):
    model = WorkflowTransition
    fk_name = "workflow"
    extra = 0
    filter_horizontal = ("allowed_roles",)


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "entity_type", "is_active")
    list_filter = ("entity_type", "is_active")
    inlines = (WorkflowStateInline, WorkflowTransitionInline)


@admin.register(WorkflowState)
class WorkflowStateAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "workflow", "is_initial", "is_final", "is_active")
    list_filter = ("workflow", "is_initial", "is_final", "is_active")


@admin.register(WorkflowTransition)
class WorkflowTransitionAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "from_state", "to_state", "is_active")
    list_filter = ("workflow", "is_active")
    filter_horizontal = ("allowed_roles",)


@admin.register(WorkflowTransitionLog)
class WorkflowTransitionLogAdmin(admin.ModelAdmin):
    list_display = ("entity_type", "object_id", "from_state", "to_state", "user", "created_at")
    list_filter = ("entity_type", "workflow")
    readonly_fields = ("created_at",)
