
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import Group, Permission
from django.db import transaction


class Command(BaseCommand):

    help = "Khởi tạo nhóm quyền kỹ thuật viên GPON"

    @transaction.atomic
    def handle(self, *args, **options):

        technician_group, created = Group.objects.get_or_create(
            name="Technician"
        )

        permission_map = {

            "devices": [
                "view_area",
                "view_olt",
                "view_ponport",
                "view_odf",
                "view_odfport",
                "view_splitter",
                "view_splitterport",
                "view_ont",
            ],

            "subscribers": [
                "view_subscriber",
            ],

            "topology": [
                "view_networknode",
                "view_connection",
                "view_fibersegment",
            ],

            "simulation": [
                "view_faultsimulationhistory",
                "add_faultsimulationhistory",
            ],

            "alerts": [
                "view_alert",
                "change_alert",
            ],

            "incidents": [
                "view_incident",
                "add_incident",
                "change_incident",
                "view_incidentlog",
                "view_maintenance",
                "change_maintenance",
            ],
        }

        permissions = []
        missing_permissions = []

        for app_label, codenames in permission_map.items():

            for codename in codenames:

                permission = Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename=codename
                ).first()

                if permission:

                    permissions.append(permission)

                else:

                    missing_permissions.append(
                        f"{app_label}.{codename}"
                    )

        if missing_permissions:

            raise CommandError(
                "Thiếu quyền: " + ", ".join(missing_permissions)
            )

        technician_group.permissions.set(permissions)

        self.stdout.write(
            self.style.SUCCESS(
                "Khoi tao nhom Technician thanh cong!"
            )
        )

        self.stdout.write(
            f"Tong so quyen: {len(permissions)}"
        )

        for permission in permissions:

            self.stdout.write(
                f" - {permission.content_type.app_label}."
                f"{permission.codename}"
            )
