from django.urls import path

from .views import EquipmentHistoryView, SummaryReportView

urlpatterns = [
    path("reports/summary/", SummaryReportView.as_view(), name="report-summary"),
    path(
        "reports/equipment/<int:instance_id>/history/",
        EquipmentHistoryView.as_view(),
        name="report-equipment-history",
    ),
]
