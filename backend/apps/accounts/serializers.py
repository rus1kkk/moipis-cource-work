"""Сериализаторы пользователей, ролей и сотрудников."""
from django.db import transaction
from rest_framework import serializers

from .models import Department, Employee, SystemUser, UserRole, UserRoleAssignment


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = ("id", "code", "name", "description")


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ("id", "name", "description")


class EmployeeSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Employee
        fields = (
            "id", "full_name", "department", "department_name",
            "profession", "qualification",
        )


class SystemUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    role_codes = serializers.ListField(
        child=serializers.CharField(), write_only=True, required=False
    )
    roles = UserRoleSerializer(many=True, read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = SystemUser
        fields = (
            "id", "login", "password", "employee", "employee_name", "is_active",
            "is_staff", "roles", "role_codes", "display_name",
        )
        read_only_fields = ("id",)

    def get_display_name(self, obj) -> str:
        return obj.employee.full_name if obj.employee else obj.login

    def validate_role_codes(self, value):
        if not value:
            return value
        found = set(UserRole.objects.filter(code__in=value).values_list("code", flat=True))
        missing = set(value) - found
        if missing:
            raise serializers.ValidationError(
                f"Неизвестные роли: {', '.join(sorted(missing))}"
            )
        return value

    def _apply_roles(self, user, codes):
        if codes is None:
            return
        roles = UserRole.objects.filter(code__in=codes)
        UserRoleAssignment.objects.filter(user=user).delete()
        UserRoleAssignment.objects.bulk_create(
            [UserRoleAssignment(user=user, role=role) for role in roles]
        )

    @transaction.atomic
    def create(self, validated_data):
        codes = validated_data.pop("role_codes", [])
        password = validated_data.pop("password", None) or None
        user = SystemUser(**validated_data)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save()
        self._apply_roles(user, codes)
        return user

    @transaction.atomic
    def update(self, instance, validated_data):
        codes = validated_data.pop("role_codes", None)
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
        instance.save()
        self._apply_roles(instance, codes)
        return instance


class MeSerializer(serializers.ModelSerializer):
    """Профиль текущего пользователя — фронтенд строит по нему меню и права."""

    roles = serializers.SerializerMethodField()
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    department = serializers.CharField(
        source="employee.department.name", read_only=True, default=None
    )

    class Meta:
        model = SystemUser
        fields = ("id", "login", "employee_name", "department", "is_superuser", "roles")

    def get_roles(self, obj) -> list[str]:
        return sorted(obj.role_codes)
