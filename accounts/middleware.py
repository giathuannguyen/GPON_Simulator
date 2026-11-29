
from django.core.exceptions import PermissionDenied
from django.urls import reverse


class AdminOnlyMiddleware:

    def __init__(self, get_response):

        self.get_response = get_response

    def __call__(self, request):

        admin_path = reverse("admin:index")

        if request.path_info.startswith(admin_path):

            if (
                request.user.is_authenticated
                and not request.user.is_superuser
            ):

                raise PermissionDenied(
                    "Chỉ quản trị viên được truy cập Django Admin."
                )

        return self.get_response(request)
