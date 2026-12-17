"""Тесты механизма переходов состояний.

Проверяем главное требование работы: состояния и переходы хранятся в БД,
редактируются через API и не зашиты в код.
"""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Employee, RoleCode, SystemUser, UserRole
from apps.equipment.models import EquipmentInstance, EquipmentModel
from apps.maintenance.models import MaintenanceWork, WorkType
from apps.workflow.models import (
    EntityType,
    Workflow,
    WorkflowState,
    WorkflowTransition,
    WorkflowTransitionLog,
)


def make_user(login: str, *roles: str) -> SystemUser:
    user = SystemUser.objects.create_user(login=login, password="pass12345")
    employee = Employee.objects.create(full_name=f"Сотрудник {login}")
    user.employee = employee
    user.save()
    for code in roles:
        role, _ = UserRole.objects.get_or_create(code=code, defaults={"name": code})
        user.roles.add(role)
    return user


def make_workflow(suffix: str = "") -> Workflow:
    workflow = Workflow.objects.create(
        code=f"work{suffix}", name="Жизненный цикл работы", entity_type=EntityType.WORK
    )
    planned = WorkflowState.objects.create(
        workflow=workflow, code=f"planned{suffix}", name="Запланирована",
        is_initial=True, sort_order=1,
    )
    in_work = WorkflowState.objects.create(
        workflow=workflow, code=f"in_work{suffix}", name="В работе", sort_order=2
    )
    done = WorkflowState.objects.create(
        workflow=workflow, code=f"done{suffix}", name="Завершена",
        is_final=True, sort_order=3,
    )
    WorkflowTransition.objects.create(
        workflow=workflow, code=f"start{suffix}", name="Начать работу",
        from_state=planned, to_state=in_work,
    )
    return workflow


class TransitionBaseTest(APITestCase):
    def setUp(self):
        self.workflow = make_workflow()
        self.planned = self.workflow.states.get(code="planned")
        self.in_work = self.workflow.states.get(code="in_work")
        self.done = self.workflow.states.get(code="done")

        self.start_transition = self.workflow.transitions.get(code="start")
        self.start_transition.allowed_roles.add(
            UserRole.objects.create(code=RoleCode.TOR_SPECIALIST, name="Специалист по ТОР")
        )
        self.finish_transition = WorkflowTransition.objects.create(
            workflow=self.workflow, code="finish", name="Завершить",
            from_state=self.in_work, to_state=self.done,
        )
        self.finish_transition.allowed_roles.add(
            UserRole.objects.create(code=RoleCode.MANAGER, name="Руководитель")
        )

        model = EquipmentModel.objects.create(name="Сервер", designation="TEST-1")
        instance = EquipmentInstance.objects.create(model=model, inventory_number="INV-1")
        self.work = MaintenanceWork.objects.create(
            instance=instance,
            work_type=WorkType.objects.create(name="Осмотр"),
            state=self.planned,
        )

        self.specialist = make_user("spec", RoleCode.TOR_SPECIALIST)
        self.manager = make_user("mgr", RoleCode.MANAGER)
        self.normative = make_user("norm", RoleCode.NORMATIVE_SPECIALIST)

    def transition_url(self, work=None):
        return reverse("work-perform-state-transition", args=[(work or self.work).pk])

    def transitions_url(self, work=None):
        return reverse("work-transitions", args=[(work or self.work).pk])


class TransitionPermissionTests(TransitionBaseTest):
    def test_transition_allowed_for_role(self):
        self.client.force_authenticate(self.specialist)
        response = self.client.post(
            self.transition_url(), {"transition_id": self.start_transition.pk}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.work.refresh_from_db()
        self.assertEqual(self.work.state, self.in_work)

    def test_transition_denied_for_wrong_role(self):
        self.client.force_authenticate(self.manager)
        response = self.client.post(
            self.transition_url(), {"transition_id": self.start_transition.pk}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["code"], "role_denied")
        self.work.refresh_from_db()
        self.assertEqual(self.work.state, self.planned)

    def test_transition_not_available_from_current_state(self):
        self.client.force_authenticate(self.manager)
        response = self.client.post(
            self.transition_url(), {"transition_id": self.finish_transition.pk}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["code"], "state_changed")

    def test_requires_comment(self):
        self.start_transition.requires_comment = True
        self.start_transition.save()
        self.client.force_authenticate(self.specialist)
        response = self.client.post(
            self.transition_url(), {"transition_id": self.start_transition.pk}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["code"], "comment_required")

        response = self.client.post(
            self.transition_url(),
            {"transition_id": self.start_transition.pk, "comment": "Приступаю"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_available_transitions_flag_permissions(self):
        self.client.force_authenticate(self.specialist)
        response = self.client.get(self.transitions_url())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertTrue(response.data[0]["allowed"])

    def test_history_records_who_and_when(self):
        self.client.force_authenticate(self.specialist)
        self.client.post(
            self.transition_url(), {"transition_id": self.start_transition.pk}, format="json"
        )
        response = self.client.get(reverse("work-state-history", args=[self.work.pk]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["to_state_code"], "in_work")
        self.assertEqual(
            WorkflowTransitionLog.objects.filter(object_id=self.work.pk).count(), 1
        )


class NoHardcodeTests(TransitionBaseTest):
    """Новое состояние и переход создаются через API и сразу работают."""

    def test_create_state_and_transition_via_api(self):
        self.client.force_authenticate(self.normative)
        state_response = self.client.post(
            "/api/workflow-states/",
            {
                "workflow": self.workflow.pk,
                "code": "approval",
                "name": "На согласовании",
                "color": "#f59e0b",
                "sort_order": 3,
            },
            format="json",
        )
        self.assertEqual(state_response.status_code, status.HTTP_201_CREATED, state_response.data)
        new_state_id = state_response.data["id"]

        transition_response = self.client.post(
            "/api/workflow-transitions/",
            {
                "workflow": self.workflow.pk,
                "code": "send_to_approval",
                "name": "Отправить на согласование",
                "from_state": self.planned.pk,
                "to_state": new_state_id,
                "allowed_role_codes": [RoleCode.TOR_SPECIALIST],
            },
            format="json",
        )
        self.assertEqual(
            transition_response.status_code, status.HTTP_201_CREATED, transition_response.data
        )

        self.client.force_authenticate(self.specialist)
        transitions = self.client.get(self.transitions_url()).data
        codes = {t["code"] for t in transitions}
        self.assertIn("send_to_approval", codes)

        response = self.client.post(
            self.transition_url(),
            {"transition_id": transition_response.data["id"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.work.refresh_from_db()
        self.assertEqual(self.work.state_id, new_state_id)

    def test_delete_state_in_use_is_blocked(self):
        self.client.force_authenticate(self.normative)
        response = self.client.delete(f"/api/workflow-states/{self.planned.pk}/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_create_second_initial_state(self):
        self.client.force_authenticate(self.normative)
        response = self.client.post(
            "/api/workflow-states/",
            {
                "workflow": self.workflow.pk,
                "code": "another_initial",
                "name": "Ещё одно начальное",
                "is_initial": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_normative_can_edit_states(self):
        self.client.force_authenticate(self.specialist)
        response = self.client.post(
            "/api/workflow-states/",
            {"workflow": self.workflow.pk, "code": "x", "name": "X"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
