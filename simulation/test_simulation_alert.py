from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse

from alerts.models import Alert

from alerts.services import (
    create_simulation_alert,
    get_simulation_severity,
)

from simulation.models import FaultSimulationHistory


User = get_user_model()


class SimulationAlertTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_superuser(

            username="alert_admin",

            email="admin@example.com",

            password="TestAdmin123!"

        )

        cls.normal_user = User.objects.create_user(

            username="alert_user",

            password="TestUser123!"

        )

        cls.history = FaultSimulationHistory.objects.create(

            user=cls.admin,

            fault_type="fiber",

            target_id=1,

            target_code="FEEDER-PT-01",

            target_name="Tuyến cáp Feeder",

            total_onts=50,

            online_before=50,

            online_after=42,

            affected_onts=8,

            affected_subscribers=8,

            affected_percent=16.0,

            result_data={}

        )

    def get_url(self):

        return reverse(

            "simulation:fault_create_alert",

            kwargs={"pk": self.history.pk}

        )

    # TEST 1: Phân loại mức độ và nguồn cảnh báo

    def test_severity_and_source(self):

        self.assertEqual(
            get_simulation_severity(20),
            "critical"
        )

        self.assertEqual(
            get_simulation_severity(8),
            "high"
        )

        self.assertEqual(
            get_simulation_severity(1),
            "warning"
        )

        self.assertEqual(
            get_simulation_severity(0),
            "info"
        )

        alert, created = create_simulation_alert(
            self.history
        )

        self.assertTrue(created)

        self.assertEqual(alert.source, "simulation")

        self.assertEqual(alert.severity, "high")

        self.assertEqual(alert.affected_onts, 8)

    # TEST 2: Không tạo cảnh báo trùng lặp

    def test_duplicate(self):

        first_alert, first_created = (
            create_simulation_alert(self.history)
        )

        second_alert, second_created = (
            create_simulation_alert(self.history)
        )

        self.assertTrue(first_created)

        self.assertFalse(second_created)

        self.assertEqual(
            first_alert.pk,
            second_alert.pk
        )

        self.assertEqual(

            Alert.objects.filter(
                source="simulation"
            ).count(),

            1

        )

    # TEST 3: Admin được tạo cảnh báo

    def test_admin_post(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            self.get_url()
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertTrue(

            Alert.objects.filter(

                alert_key=(
                    f"simulation:history:{self.history.pk}"
                ),

                source="simulation"

            ).exists()

        )

    # TEST 4: Không cho tạo cảnh báo bằng GET

    def test_get_rejected(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            self.get_url()
        )

        self.assertEqual(
            response.status_code,
            405
        )

        self.assertFalse(
            Alert.objects.exists()
        )

    # TEST 5: Người không có quyền bị từ chối

    def test_missing_permission(self):

        self.client.force_login(
            self.normal_user
        )

        response = self.client.post(
            self.get_url()
        )

        self.assertEqual(
            response.status_code,
            403
        )

        self.assertFalse(
            Alert.objects.exists()
        )

    # TEST 6: Không tạo cảnh báo từ lịch sử người khác

    def test_other_users_history(self):

        permissions = Permission.objects.filter(

            content_type__app_label="simulation",

            codename="view_faultsimulationhistory"

        )

        self.normal_user.user_permissions.add(
            *permissions
        )

        alert_permissions = Permission.objects.filter(

            content_type__app_label="alerts",

            codename__in=[
                "view_alert",
                "add_alert"
            ]

        )

        self.normal_user.user_permissions.add(
            *alert_permissions
        )

        self.client.force_login(
            self.normal_user
        )

        response = self.client.post(
            self.get_url()
        )

        self.assertEqual(
            response.status_code,
            404
        )

        self.assertFalse(
            Alert.objects.exists()
        )