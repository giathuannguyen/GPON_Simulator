from django.urls import path
from . import views


app_name = "simulation"


urlpatterns = [

    # Tính toán suy hao quang

    path(
        "optical-budget/",
        views.optical_budget,
        name="optical_budget"
    ),

    # Giao diện mô phỏng sự cố

    path(
        "fault/",
        views.fault_simulation,
        name="fault_simulation"
    ),

    # API danh sách thiết bị

    path(
        "fault/targets/",
        views.fault_targets,
        name="fault_targets"
    ),

    # API kết quả mô phỏng

    path(
        "fault/result/",
        views.fault_result,
        name="fault_result"
    ),

    # Danh sách lịch sử mô phỏng

    path(
        "fault/history/",
        views.fault_history,
        name="fault_history"
    ),

    # Chi tiết lịch sử mô phỏng

    path(
        "fault/history/<int:pk>/",
        views.fault_history_detail,
        name="fault_history_detail"
    ),

    # Tạo cảnh báo từ lịch sử mô phỏng

    path(
        "fault/history/<int:pk>/create-alert/",
        views.fault_create_alert,
        name="fault_create_alert"
    ),

]