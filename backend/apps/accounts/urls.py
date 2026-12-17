from rest_framework.routers import DefaultRouter

from .views import DepartmentViewSet, EmployeeViewSet, SystemUserViewSet, UserRoleViewSet

router = DefaultRouter()
router.register("users", SystemUserViewSet, basename="user")
router.register("roles", UserRoleViewSet, basename="role")
router.register("employees", EmployeeViewSet, basename="employee")
router.register("departments", DepartmentViewSet, basename="department")

urlpatterns = router.urls
