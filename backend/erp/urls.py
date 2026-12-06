from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("products", views.ProductViewSet, basename="product")
router.register("customers", views.CustomerViewSet, basename="customer")
router.register("expenses", views.ExpenseViewSet, basename="expense")
router.register("invoices", views.InvoiceViewSet, basename="invoice")

urlpatterns = router.urls + [
    path("sync/push/", views.sync_push),
    path("sync/pull/", views.sync_pull),
    path("sync/status/", views.sync_status),
    path("dashboard/", views.dashboard),
    path("reports/summary/", views.report_summary),
]
