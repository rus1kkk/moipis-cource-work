"""Классы прав доступа на основе ролей."""
from rest_framework.permissions import BasePermission

from apps.accounts.models import RoleCode


class HasAnyRole(BasePermission):
    """Пользователь должен иметь хотя бы одну из указанных ролей.

    Суперпользователь Django проходит проверку всегда.
    Подклассы задают атрибут ``roles``.
    """

    roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return user.has_any_role(self.roles)


def roles_required(*roles: str):
    """Фабрика классов прав для использования в ``permission_classes``."""

    return type(
        "HasRoles_" + "_".join(roles),
        (HasAnyRole,),
        {"roles": tuple(roles)},
    )


class IsAdmin(HasAnyRole):
    roles = (RoleCode.ADMIN,)


class CanEditNormalData(HasAnyRole):
    """Нормативные данные ведут администратор и специалист по НТД."""

    roles = (RoleCode.ADMIN, RoleCode.NORMATIVE_SPECIALIST)


class CanEditEquipment(HasAnyRole):
    roles = (
        RoleCode.ADMIN,
        RoleCode.EQUIPMENT_SPECIALIST,
        RoleCode.NORMATIVE_SPECIALIST,
    )


class CanManageWorks(HasAnyRole):
    roles = (
        RoleCode.ADMIN,
        RoleCode.TOR_SPECIALIST,
        RoleCode.NORMATIVE_SPECIALIST,
    )


class IsReadOnlyOrCanEditNormalData(HasAnyRole):
    roles = (RoleCode.ADMIN, RoleCode.NORMATIVE_SPECIALIST)
