
from django import forms
from django.contrib.auth import get_user_model

from .models import Incident, Maintenance
from devices.models import OLT, ODF, Splitter, ONT
from topology.models import FiberSegment


User = get_user_model()


DEVICE_TYPES = [
    ("", "-- Chọn loại thiết bị --"),
    ("olt", "Thiết bị OLT"),
    ("odf", "Thiết bị ODF"),
    ("splitter", "Bộ chia quang"),
    ("ont", "Thiết bị ONT"),
    ("fiber", "Tuyến cáp quang"),
]


DEVICE_MODELS = {
    "olt": OLT,
    "odf": ODF,
    "splitter": Splitter,
    "ont": ONT,
    "fiber": FiberSegment,
}


def technician_queryset():

    return User.objects.filter(
        is_active=True,
        is_staff=True
    ).order_by("username")


# =====================================
# FORM CƠ SỞ
# =====================================

class BaseForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():

            if isinstance(field.widget, forms.Select):

                field.widget.attrs["class"] = "form-select"

            else:

                field.widget.attrs["class"] = "form-control"

            if isinstance(field.widget, forms.Textarea):

                field.widget.attrs["rows"] = 4


# =====================================
# KIỂM TRA THIẾT BỊ
# =====================================

def validate_device(form, cleaned_data):

    device_type = cleaned_data.get("device_type")
    device_code = cleaned_data.get("device_code", "").strip()
    area = cleaned_data.get("area")

    if not device_type and not device_code:
        return

    if not device_type:

        form.add_error(
            "device_type",
            "Vui lòng chọn loại thiết bị."
        )

        return

    if not device_code:

        form.add_error(
            "device_code",
            "Vui lòng nhập mã thiết bị."
        )

        return

    model = DEVICE_MODELS.get(device_type)

    if model is None:

        form.add_error(
            "device_type",
            "Loại thiết bị không hợp lệ."
        )

        return

    device = model.objects.filter(
        code=device_code
    ).first()

    if device is None:

        form.add_error(
            "device_code",
            "Không tìm thấy thiết bị trong hệ thống."
        )

        return

    if area and device.area_id != area.id:

        form.add_error(
            "device_code",
            "Thiết bị không thuộc khu vực đã chọn."
        )

    cleaned_data["device_code"] = device.code


# =====================================
# FORM TẠO SỰ CỐ
# =====================================

class IncidentForm(BaseForm):

    device_type = forms.ChoiceField(
        label="Loại thiết bị",
        choices=DEVICE_TYPES,
        required=False
    )

    class Meta:

        model = Incident

        fields = [
            "title",
            "description",
            "area",
            "device_type",
            "device_code",
            "priority",
            "affected_onts",
            "affected_subscribers",
        ]

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Nhập tên sự cố"
                }
            ),

            "device_code": forms.TextInput(
                attrs={
                    "placeholder": "Ví dụ: FEEDER-PT-01"
                }
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        validate_device(self, cleaned_data)

        return cleaned_data


# =====================================
# FORM PHÂN CÔNG KỸ THUẬT VIÊN
# =====================================

class IncidentAssignForm(forms.Form):

    assigned_to = forms.ModelChoiceField(

        label="Kỹ thuật viên",

        queryset=User.objects.none(),

        empty_label="-- Chọn kỹ thuật viên --",

        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    note = forms.CharField(

        label="Ghi chú phân công",

        required=False,

        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3
            }
        )
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["assigned_to"].queryset = (
            technician_queryset()
        )


# =====================================
# FORM KHẮC PHỤC SỰ CỐ
# =====================================

class IncidentResolveForm(forms.Form):

    root_cause = forms.CharField(

        label="Nguyên nhân sự cố",

        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Nhập nguyên nhân sự cố"
            }
        )
    )

    resolution = forms.CharField(

        label="Phương án khắc phục",

        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Nhập phương án khắc phục"
            }
        )
    )


# =====================================
# FORM LẬP LỊCH BẢO TRÌ
# =====================================

class MaintenanceForm(BaseForm):

    device_type = forms.ChoiceField(
        label="Loại thiết bị",
        choices=DEVICE_TYPES,
        required=False
    )

    class Meta:

        model = Maintenance

        fields = [
            "title",
            "maintenance_type",
            "area",
            "device_type",
            "device_code",
            "description",
            "assigned_to",
            "scheduled_start",
            "scheduled_end",
        ]

        widgets = {

            "scheduled_start": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={"type": "datetime-local"}
            ),

            "scheduled_end": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={"type": "datetime-local"}
            ),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["assigned_to"].queryset = (
            technician_queryset()
        )

    def clean(self):

        cleaned_data = super().clean()

        validate_device(self, cleaned_data)

        start = cleaned_data.get("scheduled_start")
        end = cleaned_data.get("scheduled_end")

        if start and end and end <= start:

            self.add_error(
                "scheduled_end",
                "Thời gian kết thúc phải sau thời gian bắt đầu."
            )

        return cleaned_data


# =====================================
# FORM HOÀN THÀNH BẢO TRÌ
# =====================================

class MaintenanceCompleteForm(forms.Form):

    result = forms.CharField(

        label="Kết quả bảo trì",

        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Nhập kết quả bảo trì"
            }
        )
    )
