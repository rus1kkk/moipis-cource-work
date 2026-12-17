"""Наполнение базы демонстрационными данными по примеру из документа.

Создаёт роли, пользователей, оборудование «Гравитон» C2242AA, параметры,
регламенты, план и работы, а также три схемы состояний с переходами.
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Department, Employee, RoleCode, SystemUser, UserRole
from apps.equipment.models import (
    EquipmentComponent,
    EquipmentInstance,
    EquipmentModel,
    Manufacturer,
    ModelParameter,
    Parameter,
    ParameterRestriction,
    UnitOfMeasure,
)
from apps.maintenance.models import (
    DetectedFault,
    FaultType,
    LaborResource,
    MaintenancePlan,
    MaintenanceRegulation,
    MaintenanceWork,
    MaterialResource,
    RegulationPosition,
    RequiredLabor,
    RequiredMaterial,
    WorkAssignment,
    WorkType,
)
from apps.maintenance.services import apply_regulation_consumption
from apps.workflow.models import (
    EntityType,
    Workflow,
    WorkflowState,
    WorkflowTransition,
    WorkflowTransitionLog,
)

ROLES = [
    (RoleCode.ADMIN, "Системный администратор", "Управление пользователями, ролями и доступом"),
    (RoleCode.NORMATIVE_SPECIALIST, "Специалист по нормативным данным ТОР",
     "Ведение классификаторов, регламентов и схем состояний"),
    (RoleCode.EQUIPMENT_SPECIALIST, "Специалист по эксплуатации оборудования",
     "Регистрация моделей и экземпляров, ведение сведений об эксплуатации"),
    (RoleCode.TOR_SPECIALIST, "Специалист по ТОР",
     "Планирование и учёт работ, регистрация диагностики"),
    (RoleCode.MANAGER, "Руководитель подразделения",
     "Контроль сроков, утверждение и закрытие работ, отчётность"),
]

DEMO_USERS = [
    ("admin", RoleCode.ADMIN, "Администратор ИС", "Отдел ИТ"),
    ("normative", RoleCode.NORMATIVE_SPECIALIST, "Богданова Полина", "Служба нормативов ТОР"),
    ("equipment", RoleCode.EQUIPMENT_SPECIALIST, "Колюх Екатерина", "Серверная"),
    ("tor", RoleCode.TOR_SPECIALIST, "Пивнык Руслан", "Служба ТОР"),
    ("manager", RoleCode.MANAGER, "Ковалёв Сергей", "Серверная"),
]
DEMO_PASSWORD = "demo12345"


class Command(BaseCommand):
    help = "Создаёт демонстрационные данные для курсовой работы"

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Ничего не делать, если в базе уже есть пользователи",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["if_empty"] and SystemUser.objects.exists():
            self.stdout.write("База уже наполнена — демонстрационные данные не создаются.")
            return

        self.stdout.write("Создание ролей и пользователей…")
        roles = self._create_roles()
        departments = self._create_departments_and_users(roles)

        self.stdout.write("Создание оборудования…")
        equipment = self._create_equipment(departments)

        self.stdout.write("Создание нормативных данных…")
        regulatory = self._create_regulations(equipment)

        self.stdout.write("Создание схем состояний…")
        workflows = self._create_workflows(roles)

        self.stdout.write("Создание плана и работ…")
        self._create_plan_and_works(equipment, regulatory, workflows, departments)

        self._create_faults(equipment, workflows)

        self.stdout.write(self.style.SUCCESS("Демонстрационные данные созданы."))
        self.stdout.write("Учётные записи (пароль у всех: %s):" % DEMO_PASSWORD)
        for login, *_ in DEMO_USERS:
            self.stdout.write(f"  {login}")

    # ------------------------------------------------------------------ #

    def _create_roles(self) -> dict[str, UserRole]:
        result = {}
        for code, name, description in ROLES:
            role, _ = UserRole.objects.update_or_create(
                code=code, defaults={"name": name, "description": description}
            )
            result[code] = role
        return result

    def _create_departments_and_users(self, roles) -> dict[str, Department]:
        departments = {}
        for name in ("Серверная", "Служба ТОР", "Служба нормативов ТОР", "Отдел ИТ"):
            department, _ = Department.objects.get_or_create(name=name)
            departments[name] = department

        for login, role_code, full_name, department_name in DEMO_USERS:
            employee, _ = Employee.objects.get_or_create(
                full_name=full_name,
                defaults={
                    "department": departments[department_name],
                    "profession": "Инженер",
                    "qualification": "Высшая категория",
                },
            )
            user, created = SystemUser.objects.get_or_create(
                login=login,
                defaults={"employee": employee, "is_staff": role_code == RoleCode.ADMIN},
            )
            if created or not user.check_password(DEMO_PASSWORD):
                user.set_password(DEMO_PASSWORD)
            user.employee = employee
            if role_code == RoleCode.ADMIN:
                user.is_staff = True
                user.is_superuser = True
            user.save()
            user.roles.set([roles[role_code]])
        return departments

    def _create_equipment(self, departments) -> dict:
        manufacturer, _ = Manufacturer.objects.get_or_create(
            name="Гравитон", defaults={"country": "Россия"}
        )

        server, _ = EquipmentModel.objects.update_or_create(
            designation="S2242AA",
            defaults={
                "name": "Сервер «Гравитон» C2242AA",
                "description": (
                    "Высокопроизводительный сервер пятого поколения: до 2 AMD EPYC "
                    "9004/9005, до 6 ТБ DDR5, до 24 NVMe с горячей заменой."
                ),
                "manufacturer": manufacturer,
            },
        )

        components = {
            "CPU": EquipmentModel.objects.update_or_create(
                designation="AMD-EPYC-9004-9005",
                defaults={"name": "Процессор AMD EPYC 9004/9005", "manufacturer": manufacturer},
            )[0],
            "RAM": EquipmentModel.objects.update_or_create(
                designation="DDR5-RDIMM-ECC",
                defaults={"name": "Модуль памяти DDR5 RDIMM ECC", "manufacturer": manufacturer},
            )[0],
            "NVME": EquipmentModel.objects.update_or_create(
                designation="NVME-DRIVE",
                defaults={"name": "Накопитель NVMe 2,5″", "manufacturer": manufacturer},
            )[0],
            "FAN": EquipmentModel.objects.update_or_create(
                designation="SERVER-FAN",
                defaults={"name": "Вентилятор системы охлаждения 60×60", "manufacturer": manufacturer},
            )[0],
            "BMC": EquipmentModel.objects.update_or_create(
                designation="BMC-AST2600",
                defaults={"name": "Модуль управления BMC Aspeed AST2600", "manufacturer": manufacturer},
            )[0],
        }

        for component, quantity in (
            (components["CPU"], 2), (components["RAM"], 24), (components["NVME"], 24),
            (components["FAN"], 6), (components["BMC"], 1),
        ):
            EquipmentComponent.objects.update_or_create(
                parent_model=server, component_model=component,
                defaults={"quantity": quantity},
            )

        instance, _ = EquipmentInstance.objects.update_or_create(
            inventory_number="TEST-S2242AA-001",
            defaults={
                "model": server,
                "serial_number": "TEST-SERIAL-001",
                "commissioning_date": timezone.localdate() - timedelta(days=365),
                "department": departments["Серверная"],
                "location": "Серверная, стойка 1",
                "operating_condition": "В эксплуатации",
            },
        )

        seconds = UnitOfMeasure.objects.get_or_create(name="Штука", defaults={"symbol": "шт."})[0]
        celsius = UnitOfMeasure.objects.get_or_create(
            name="Градус Цельсия", defaults={"symbol": "°C"}
        )[0]
        rpm = UnitOfMeasure.objects.get_or_create(
            name="Оборот в минуту", defaults={"symbol": "об/мин"}
        )[0]

        temperature = Parameter.objects.get_or_create(
            name="Температура на входе",
            defaults={"unit": celsius, "data_type": Parameter.DataType.NUMERIC},
        )[0]
        fan_speed = Parameter.objects.get_or_create(
            name="Частота вращения вентилятора",
            defaults={"unit": rpm, "data_type": Parameter.DataType.NUMERIC},
        )[0]
        fan_state = Parameter.objects.get_or_create(
            name="Состояние вентилятора",
            defaults={"unit": seconds, "data_type": Parameter.DataType.TEXT},
        )[0]

        for parameter in (temperature, fan_speed, fan_state):
            model_parameter, _ = ModelParameter.objects.update_or_create(
                model=server, parameter=parameter, defaults={"is_required": True}
            )
            if parameter == temperature:
                ParameterRestriction.objects.update_or_create(
                    model_parameter=model_parameter,
                    defaults={
                        "min_value": Decimal("10"),
                        "max_value": Decimal("35"),
                        "description": "Допустимый диапазон по руководству по эксплуатации",
                    },
                )
            elif parameter == fan_speed:
                ParameterRestriction.objects.update_or_create(
                    model_parameter=model_parameter,
                    defaults={
                        "min_value": Decimal("3000"),
                        "max_value": None,
                        "description": "Вентилятор должен вращаться не медленнее 3000 об/мин",
                    },
                )
            else:
                ParameterRestriction.objects.update_or_create(
                    model_parameter=model_parameter,
                    defaults={
                        "allowed_value": "Исправен",
                        "description": "Допустимое состояние — «Исправен»",
                    },
                )

        return {
            "server": server,
            "instance": instance,
            "components": components,
            "units": {"шт": seconds, "°C": celsius, "об/мин": rpm},
            "parameters": {
                "temperature": temperature,
                "fan_speed": fan_speed,
                "fan_state": fan_state,
            },
        }

    def _create_regulations(self, equipment) -> dict:
        work_types = {}
        for name, description in (
            ("Визуальный осмотр", "Проверка внешнего состояния оборудования"),
            ("Диагностика", "Проверка технического состояния и параметров"),
            ("Проверка системы охлаждения", "Контроль состояния охлаждения"),
            ("Замена компонента", "Замена неисправного компонента"),
        ):
            work_types[name] = WorkType.objects.get_or_create(
                name=name, defaults={"description": description}
            )[0]

        material, _ = MaterialResource.objects.get_or_create(
            name="Вентиляторный модуль 60×60",
            defaults={"unit": equipment["units"]["шт"], "description": "Запасной вентилятор"},
        )
        filter_material, _ = MaterialResource.objects.get_or_create(
            name="Фильтр пылевой",
            defaults={"unit": equipment["units"]["шт"], "description": "Расходный фильтр для системы охлаждения"},
        )
        labor, _ = LaborResource.objects.get_or_create(
            profession="Инженер по обслуживанию серверов",
            defaults={"qualification": "Высшая категория"},
        )

        server_regulation, _ = MaintenanceRegulation.objects.update_or_create(
            model=equipment["server"],
            name="Регламент ТОР сервера C2242AA",
            defaults={
                "version": "1.0",
                "description": "Плановое техническое обслуживание сервера",
                "valid_from": timezone.localdate() - timedelta(days=365),
            },
        )
        positions = [
            (1, "Визуальный осмотр", "Осмотр корпуса, индикаторов и внешних элементов"),
            (2, "Проверка системы охлаждения", "Контроль состояния вентиляторов и воздушного потока"),
            (3, "Диагностика", "Снятие значений контролируемых параметров"),
        ]
        for number, work_type, description in positions:
            position, _ = RegulationPosition.objects.update_or_create(
                regulation=server_regulation, sequence_number=number,
                defaults={
                    "work_type": work_types[work_type],
                    "interval_value": Decimal("6"),
                    "interval_unit": "месяцев",
                    "description": description,
                },
            )
            RequiredLabor.objects.update_or_create(
                position=position, labor=labor,
                defaults={"labor_intensity": Decimal("1.5")},
            )
            if work_type == "Проверка системы охлаждения":
                RequiredMaterial.objects.update_or_create(
                    position=position, material=material,
                    defaults={"quantity": Decimal("1")},
                )
                RequiredMaterial.objects.update_or_create(
                    position=position, material=filter_material,
                    defaults={"quantity": Decimal("2")},
                )
            if work_type == "Диагностика":
                RequiredMaterial.objects.update_or_create(
                    position=position, material=filter_material,
                    defaults={"quantity": Decimal("1")},
                )

        fan_regulation, _ = MaintenanceRegulation.objects.update_or_create(
            model=equipment["components"]["FAN"],
            name="Регламент ТОР вентилятора",
            defaults={"version": "1.0", "description": "Шаблон ТОР компонента"},
        )
        for number, description in (
            (1, "Осмотр корпуса и крепления вентилятора"),
            (2, "Проверка работоспособности вентилятора"),
        ):
            RegulationPosition.objects.update_or_create(
                regulation=fan_regulation, sequence_number=number,
                defaults={"work_type": work_types["Визуальный осмотр"], "description": description},
            )

        return {
            "work_types": work_types,
            "materials": {"fan": material},
            "labors": {"engineer": labor},
            "server_regulation": server_regulation,
            "fan_regulation": fan_regulation,
        }

    def _create_workflows(self, roles) -> dict[str, Workflow]:
        """Три редактируемые схемы состояний."""
        workflows = {}

        work_flow = self._workflow(
            code="maintenance_work", name="Жизненный цикл работы ТОР",
            entity_type=EntityType.WORK,
            states=[
                # code, name, color, initial, final, order
                ("PLANNED", "Запланирована", "#64748b", True, False, 1),
                ("ASSIGNED", "Исполнитель назначен", "#0ea5e9", False, False, 2),
                ("IN_PROGRESS", "В работе", "#f59e0b", False, False, 3),
                ("ON_REVIEW", "На проверке", "#8b5cf6", False, False, 4),
                ("COMPLETED", "Завершена", "#10b981", False, True, 5),
                ("REWORK", "На доработке", "#ef4444", False, False, 6),
                ("CANCELLED", "Отменена", "#475569", False, True, 7),
            ],
            transitions=[
                ("ASSIGN", "Назначить исполнителя", "PLANNED", "ASSIGNED",
                 [RoleCode.TOR_SPECIALIST], False),
                ("START", "Приступить к работе", "ASSIGNED", "IN_PROGRESS",
                 [RoleCode.TOR_SPECIALIST], False),
                ("SUBMIT", "Сдать на проверку", "IN_PROGRESS", "ON_REVIEW",
                 [RoleCode.TOR_SPECIALIST], False),
                ("APPROVE", "Принять работу", "ON_REVIEW", "COMPLETED",
                 [RoleCode.MANAGER], False),
                ("RETURN", "Вернуть на доработку", "ON_REVIEW", "REWORK",
                 [RoleCode.MANAGER], True),
                ("RESUME", "Продолжить работу", "REWORK", "IN_PROGRESS",
                 [RoleCode.TOR_SPECIALIST], False),
                ("CANCEL", "Отменить работу", "PLANNED", "CANCELLED",
                 [RoleCode.MANAGER, RoleCode.ADMIN], True),
            ],
        )
        workflows["work"] = work_flow

        plan_flow = self._workflow(
            code="maintenance_plan", name="Жизненный цикл плана ТОР",
            entity_type=EntityType.PLAN,
            states=[
                ("DRAFT", "Черновик", "#64748b", True, False, 1),
                ("APPROVED", "Утверждён", "#0ea5e9", False, False, 2),
                ("CLOSED", "Закрыт", "#10b981", False, True, 3),
            ],
            transitions=[
                ("APPROVE_PLAN", "Утвердить план", "DRAFT", "APPROVED",
                 [RoleCode.MANAGER], False),
                ("CLOSE_PLAN", "Закрыть план", "APPROVED", "CLOSED",
                 [RoleCode.MANAGER], False),
                ("REOPEN_PLAN", "Вернуть в работу", "APPROVED", "DRAFT",
                 [RoleCode.MANAGER, RoleCode.ADMIN], True),
            ],
        )
        workflows["plan"] = plan_flow

        fault_flow = self._workflow(
            code="detected_fault", name="Жизненный цикл неисправности",
            entity_type=EntityType.FAULT,
            states=[
                ("OPEN", "Открыта", "#ef4444", True, False, 1),
                ("IN_WORK", "Устраняется", "#f59e0b", False, False, 2),
                ("FIXED", "Устранена", "#10b981", False, True, 3),
                ("REJECTED", "Отклонена", "#475569", False, True, 4),
            ],
            transitions=[
                ("TAKE_FAULT", "Взять в работу", "OPEN", "IN_WORK",
                 [RoleCode.TOR_SPECIALIST], False),
                ("FIX_FAULT", "Отметить устранённой", "IN_WORK", "FIXED",
                 [RoleCode.TOR_SPECIALIST, RoleCode.MANAGER], True),
                ("REJECT_FAULT", "Отклонить", "OPEN", "REJECTED",
                 [RoleCode.MANAGER], True),
            ],
        )
        workflows["fault"] = fault_flow

        return workflows

    def _workflow(self, code, name, entity_type, states, transitions) -> Workflow:
        workflow, _ = Workflow.objects.update_or_create(
            code=code,
            defaults={"name": name, "entity_type": entity_type, "is_active": True},
        )
        state_map = {}
        for state_code, state_name, color, is_initial, is_final, order in states:
            state, _ = WorkflowState.objects.update_or_create(
                workflow=workflow, code=state_code,
                defaults={
                    "name": state_name, "color": color, "is_initial": is_initial,
                    "is_final": is_final, "sort_order": order, "is_active": True,
                },
            )
            state_map[state_code] = state

        for tr_code, tr_name, from_code, to_code, role_codes, requires_comment in transitions:
            transition, _ = WorkflowTransition.objects.update_or_create(
                workflow=workflow, code=tr_code,
                defaults={
                    "name": tr_name,
                    "from_state": state_map[from_code],
                    "to_state": state_map[to_code],
                    "requires_comment": requires_comment,
                    "is_active": True,
                },
            )
            transition.allowed_roles.set(UserRole.objects.filter(code__in=role_codes))
        return workflow

    def _create_plan_and_works(self, equipment, regulatory, workflows, departments):
        work_states = {
            state.code: state for state in workflows["work"].states.all()
        }
        plan_states = {state.code: state for state in workflows["plan"].states.all()}
        today = timezone.localdate()

        plan, _ = MaintenancePlan.objects.update_or_create(
            name="План ТОР на квартал",
            defaults={
                "period_start": today,
                "period_end": today + timedelta(days=90),
                "state": plan_states["APPROVED"],
                "description": "Демонстрационный план обслуживания серверной",
            },
        )
        self._ensure_initial_log(plan)

        tor_employee = Employee.objects.filter(full_name="Пивнык Руслан").first()
        manager_employee = Employee.objects.filter(full_name="Ковалёв Сергей").first()
        regulation = regulatory["server_regulation"]
        positions = list(regulation.positions.order_by("sequence_number"))

        demo_works = [
            ("Плановый визуальный осмотр сервера", 0, "IN_PROGRESS", -1, False),
            ("Проверка системы охлаждения", 1, "PLANNED", 7, False),
            ("Диагностика параметров сервера", 2, "ON_REVIEW", -2, True),
        ]
        for description, position_index, state_code, day_offset, has_facts in demo_works:
            position = positions[position_index] if position_index < len(positions) else None
            defaults = {
                "plan": plan,
                "position": position,
                "work_type": position.work_type if position else regulatory["work_types"]["Диагностика"],
                "work_category": MaintenanceWork.Category.PLANNED,
                "planned_start": today + timedelta(days=day_offset),
                "planned_end": today + timedelta(days=day_offset + 1),
                "state": work_states[state_code],
            }
            if has_facts:
                started = timezone.now() - timedelta(days=2)
                defaults["actual_start"] = started
                defaults["actual_end"] = started + timedelta(hours=3)
            work, _ = MaintenanceWork.objects.update_or_create(
                instance=equipment["instance"],
                description=description,
                defaults=defaults,
            )
            if tor_employee:
                WorkAssignment.objects.update_or_create(
                    work=work, employee=tor_employee,
                    assignment_role=WorkAssignment.Role.PERFORMER,
                )
            if manager_employee:
                WorkAssignment.objects.update_or_create(
                    work=work, employee=manager_employee,
                    assignment_role=WorkAssignment.Role.INSPECTOR,
                )
            if has_facts:
                apply_regulation_consumption(work)
            self._ensure_initial_log(work)

        # Внеплановая работа по неисправности
        unplanned, _ = MaintenanceWork.objects.update_or_create(
            instance=equipment["instance"],
            description="Внеплановая проверка после ошибки вентилятора",
            defaults={
                "work_type": regulatory["work_types"]["Проверка системы охлаждения"],
                "work_category": MaintenanceWork.Category.UNPLANNED,
                "planned_start": today,
                "planned_end": today + timedelta(days=1),
                "state": work_states["ASSIGNED"],
            },
        )
        if tor_employee:
            WorkAssignment.objects.update_or_create(
                work=unplanned, employee=tor_employee,
                assignment_role=WorkAssignment.Role.PERFORMER,
            )
        apply_regulation_consumption(unplanned)
        self._ensure_initial_log(unplanned)

    def _ensure_initial_log(self, obj) -> None:
        """Добавить запись «Объект создан», если истории ещё нет.

        Нужно для демонстрационных объектов, которые создаются сразу в
        промежуточном состоянии: журнал должен объяснять, откуда взялось это
        состояние.
        """
        if not obj.state_id:
            return
        workflow = obj.state.workflow
        exists = WorkflowTransitionLog.objects.filter(
            workflow=workflow, entity_type=workflow.entity_type, object_id=obj.pk
        ).exists()
        if exists:
            return
        WorkflowTransitionLog.objects.create(
            workflow=workflow,
            entity_type=workflow.entity_type,
            object_id=obj.pk,
            from_state=None,
            to_state=obj.state,
            transition=None,
            comment="Загружено с демонстрационными данными",
        )

    def _create_faults(self, equipment, workflows):
        fault_states = {state.code: state for state in workflows["fault"].states.all()}
        fault_type, _ = FaultType.objects.get_or_create(
            name="Отказ вентилятора", defaults={"description": "Аппаратная ошибка системы охлаждения"}
        )
        DetectedFault.objects.update_or_create(
            instance=equipment["instance"],
            description="BMC зафиксировал снижение оборотов вентилятора ниже нормы",
            defaults={
                "fault_type": fault_type,
                "state": fault_states["OPEN"],
            },
        )
        for fault in DetectedFault.objects.filter(instance=equipment["instance"]):
            self._ensure_initial_log(fault)
