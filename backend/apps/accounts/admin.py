from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Department, Employee, SystemUser, UserRole, UserRoleAssignment


class UserRoleAssignmentInline(admin.TabularInline):
    model = UserRoleAssignment
    extra = 1
    autocomplete_fields = ("role",)


@admin.register(SystemUser)
class SystemUserAdmin(DjangoUserAdmin):
    ordering = ("login",)
    list_display = ("login", "employee", "is_active", "is_staff")
    search_fields = ("login", "employee__full_name")
    inlines = (UserRoleAssignmentInline,)
    fieldsets = (
        (None, {"fields": ("login", "password")}),
        ("Профиль", {"fields": ("employee", "is_active", "is_staff", "is_superuser")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("login", "password1", "password2", "employee"),
        }),
    )


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("full_name", "department", "profession", "qualification")
    search_fields = ("full_name",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


admin.site.register(UserRoleAssignment)
