
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from openpyxl import load_workbook

from reports.services import export_excel


User = get_user_model()


class ReportTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        call_command("seed_demo")

        cls.admin = User.objects.create_superuser(
            username="test_report_admin",
            password="TestAdmin@2026"
        )

        cls.normal_user = User.objects.create_user(
            username="test_report_user",
            password="TestUser@2026"
        )

    # =====================================
    # KIỂM THỬ PHÂN QUYỀN
    # =====================================

    def test_admin_access_report(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("reports:index")
        )

        self.assertEqual(
            response.status_code, 200
        )

    def test_normal_user_cannot_access_report(self):

        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("reports:index")
        )

        self.assertEqual(
            response.status_code, 403
        )

    def test_anonymous_user_redirect(self):

        response = self.client.get(
            reverse("reports:index")
        )

        self.assertEqual(
            response.status_code, 302
        )

    def test_normal_user_cannot_download_excel(self):

        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse(
                "reports:download",
                args=["all"]
            )
        )

        self.assertEqual(
            response.status_code, 403
        )

    # =====================================
    # KIỂM THỬ XUẤT EXCEL
    # =====================================

    def test_export_all_reports(self):

        output = export_excel("all")

        workbook = load_workbook(output)

        self.assertEqual(
            len(workbook.sheetnames), 9
        )

        self.assertIn(
            "Thiết bị GPON",
            workbook.sheetnames
        )

        self.assertIn(
            "Suy hao quang",
            workbook.sheetnames
        )

        workbook.close()

    def test_export_device_report(self):

        output = export_excel("devices")

        workbook = load_workbook(output)

        self.assertEqual(
            len(workbook.sheetnames), 1
        )

        sheet = workbook["Thiết bị GPON"]

        self.assertEqual(
            sheet["A6"].value,
            "Loại thiết bị"
        )

        self.assertEqual(
            sheet.max_row - 6,
            71
        )

        workbook.close()

    def test_admin_download_excel(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "reports:download",
                args=["devices"]
            )
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        content = b"".join(response.streaming_content)

        self.assertTrue(content.startswith(b"PK"))
    def test_invalid_report_type(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "reports:detail",
                args=["invalid"]
            )
        )

        self.assertEqual(
            response.status_code, 404
        )
