from rest_framework.routers import DefaultRouter

from .views import (
    WorkflowStateViewSet,
    WorkflowTransitionLogViewSet,
    WorkflowTransitionViewSet,
    WorkflowViewSet,
)

router = DefaultRouter()
router.register("workflows", WorkflowViewSet, basename="workflow")
router.register("workflow-states", WorkflowStateViewSet, basename="workflow-state")
router.register("workflow-transitions", WorkflowTransitionViewSet, basename="workflow-transition")
router.register("workflow-logs", WorkflowTransitionLogViewSet, basename="workflow-log")

urlpatterns = router.urls
