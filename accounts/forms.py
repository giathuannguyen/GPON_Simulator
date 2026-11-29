
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    UserCreationForm,
    PasswordChangeForm,
)

User = get_user_model()


def apply_bootstrap(form):

    for field in form.fields.values():

        if isinstance(field.widget, forms.CheckboxInput):

            field.widget.attrs["class"] = "form-check-input"

        elif isinstance(field.widget, forms.Select):

            field.widget.attrs["class"] = "form-select"

        else:

            field.widget.attrs["class"] = "form-control"


# =====================================
# FORM TẠO KỸ THUẬT VIÊN
# =====================================

class TechnicianCreateForm(UserCreationForm):

    first_name = forms.CharField(
        label="Tên",
        max_length=150,
        required=True
    )

    last_name = forms.CharField(
        label="Họ và tên đệm",
        max_length=150,
        required=True
    )

    email = forms.EmailField(
        label="Email",
        required=True
    )

    class Meta:

        model = User

        fields = [
            "username",
            "last_name",
            "first_name",
            "email",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Tên đăng nhập"
        self.fields["password1"].label = "Mật khẩu"
        self.fields["password2"].label = "Xác nhận mật khẩu"

        apply_bootstrap(self)

    def clean_email(self):

        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():

            raise forms.ValidationError(
                "Email này đã được sử dụng."
            )

        return email


# =====================================
# FORM CẬP NHẬT KỸ THUẬT VIÊN
# =====================================

class TechnicianUpdateForm(forms.ModelForm):

    first_name = forms.CharField(
        label="Tên",
        max_length=150,
        required=True
    )

    last_name = forms.CharField(
        label="Họ và tên đệm",
        max_length=150,
        required=True
    )

    email = forms.EmailField(
        label="Email",
        required=True
    )

    class Meta:

        model = User

        fields = [
            "last_name",
            "first_name",
            "email",
            "is_active",
        ]

        labels = {
            "is_active": "Cho phép tài khoản hoạt động",
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        apply_bootstrap(self)

    def clean_email(self):

        email = self.cleaned_data["email"].strip().lower()

        queryset = User.objects.filter(
            email__iexact=email
        ).exclude(
            pk=self.instance.pk
        )

        if queryset.exists():

            raise forms.ValidationError(
                "Email này đã được sử dụng."
            )

        return email


# =====================================
# FORM ĐỔI MẬT KHẨU CÁ NHÂN
# =====================================

class UserPasswordChangeForm(PasswordChangeForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["old_password"].label = (
            "Mật khẩu hiện tại"
        )

        self.fields["new_password1"].label = (
            "Mật khẩu mới"
        )

        self.fields["new_password2"].label = (
            "Xác nhận mật khẩu mới"
        )

        apply_bootstrap(self)
