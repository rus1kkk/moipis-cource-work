"""Представления: вход, профиль, управление пользователями и ролями (FR-01…FR-05)."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsAdmin

from .models import Department, Employee, SystemUser, UserRole
from .serializers import (
    DepartmentSerializer,
    EmployeeSerializer,
    MeSerializer,
    SystemUserSerializer,
    UserRoleSerializer,
)


class MeView(APIView):
    """Профиль текущего пользователя с ролями."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response(MeSerializer(request.user).data)


class SystemUserViewSet(viewsets.ModelViewSet):
    """Управление учётными записями и ролями — только администратор."""

    queryset = SystemUser.objects.select_related("employee", "employee__department").prefetch_related("roles")
    serializer_class = SystemUserSerializer
    permission_classes = (IsAdmin,)
    filterset_fields = ("is_active",)
    search_fields = ("login", "employee__full_name")


class UserRoleViewSet(viewsets.ModelViewSet):
    """Справочник ролей.

    Читать может любой авторизованный пользователь (роли нужны, например,
    специалисту по НТД при настройке матрицы доступа переходов), изменять —
    только администратор.
    """

    queryset = UserRole.objects.all().order_by("code")
    serializer_class = UserRoleSerializer
    permission_classes = (IsAdmin,)
    search_fields = ("code", "name")

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return super().get_permissions()


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related("department")
    serializer_class = EmployeeSerializer
    permission_classes = (IsAuthenticated, IsAdmin | IsAuthenticated)
    filterset_fields = ("department",)
    search_fields = ("full_name", "profession")


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    filterset_fields = ("name",)
    search_fields = ("name",)
