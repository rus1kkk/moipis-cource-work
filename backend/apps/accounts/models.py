"""Модели сотрудников, подразделений, учётных записей и ролей.

Структура соответствует разд. 3.3.2 (таблица 3.9) документа:
Department, Employee, SystemUser, UserRole, UserRoleAssignment.
"""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class RoleCode(models.TextChoices):
    """Системные коды ролей (таблица 2.1 документа)."""

    ADMIN = "ADMIN", "Системный администратор"
    NORMATIVE_SPECIALIST = "NORMATIVE_SPECIALIST", "Специалист по нормативным данным ТОР"
    EQUIPMENT_SPECIALIST = "EQUIPMENT_SPECIALIST", "Специалист по эксплуатации оборудования"
    TOR_SPECIALIST = "TOR_SPECIALIST", "Специалист по ТОР"
    MANAGER = "MANAGER", "Руководитель подразделения"


class Department(models.Model):
    name = models.CharField("Наименование", max_length=200)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Подразделение"
        verbose_name_plural = "Подразделения"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Employee(models.Model):
    full_name = models.CharField("ФИО", max_length=200)
    department = models.ForeignKey(
        Department,
        verbose_name="Подразделение",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    profession = models.CharField("Профессия", max_length=150, blank=True)
    qualification = models.CharField("Квалификация", max_length=100, blank=True)

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"
        ordering = ("full_name",)

    def __str__(self) -> str:
        return self.full_name


class UserRole(models.Model):
    """Роль пользователя. Справочник, редактируется администратором."""

    code = models.CharField("Код", max_length=50, unique=True)
    name = models.CharField("Наименование", max_length=100)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Роль"
        verbose_name_plural = "Роли"
        ordering = ("code",)

    def __str__(self) -> str:
        return self.name


class SystemUserManager(BaseUserManager):
    def create_user(self, login, password=None, **extra_fields):
        if not login:
            raise ValueError("Логин обязателен")
        user = self.model(login=login, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(login, password, **extra_fields)


class SystemUser(AbstractBaseUser, PermissionsMixin):
    """Учётная запись системы (таблица system_user)."""

    login = models.CharField("Логин", max_length=100, unique=True)
    employee = models.ForeignKey(
        Employee,
        verbose_name="Сотрудник",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accounts",
    )
    is_active = models.BooleanField("Активна", default=True)
    is_staff = models.BooleanField("Доступ в админку", default=False)
    roles = models.ManyToManyField(
        UserRole,
        through="UserRoleAssignment",
        related_name="users",
        verbose_name="Роли",
        blank=True,
    )

    objects = SystemUserManager()

    USERNAME_FIELD = "login"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ("login",)

    def __str__(self) -> str:
        return self.login

    @property
    def role_codes(self) -> set[str]:
        return set(self.roles.values_list("code", flat=True))

    def has_role(self, *codes: str) -> bool:
        return bool(self.role_codes & set(codes))

    def has_any_role(self, codes) -> bool:
        return bool(self.role_codes & set(codes))


class UserRoleAssignment(models.Model):
    user = models.ForeignKey(
        SystemUser, on_delete=models.CASCADE, related_name="role_assignments"
    )
    role = models.ForeignKey(
        UserRole, on_delete=models.CASCADE, related_name="assignments"
    )

    class Meta:
        verbose_name = "Назначение роли"
        verbose_name_plural = "Назначения ролей"
        constraints = [
            models.UniqueConstraint(fields=("user", "role"), name="uniq_user_role"),
        ]

    def __str__(self) -> str:
        return f"{self.user} — {self.role}"
