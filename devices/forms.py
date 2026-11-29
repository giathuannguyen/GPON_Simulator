
from django import forms
from .models import (
    Area, OLT, PONPort, ODF,
    ODFPort, Splitter, SplitterPort, ONT
)


class BaseModelForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"

            elif isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"

            else:
                field.widget.attrs["class"] = "form-control"

            if isinstance(field.widget, forms.Textarea):
                field.widget.attrs["rows"] = 3


class AreaForm(BaseModelForm):
    class Meta:
        model = Area
        fields = "__all__"


class OLTForm(BaseModelForm):
    class Meta:
        model = OLT
        fields = "__all__"


class PONPortForm(BaseModelForm):
    class Meta:
        model = PONPort
        fields = "__all__"

    def clean(self):
        data = super().clean()
        olt = data.get("olt")
        number = data.get("port_number")

        if olt and number is not None:
            if not 1 <= number <= olt.pon_port_count:
                self.add_error(
                    "port_number",
                    "Số cổng vượt giới hạn của OLT."
                )

        return data


class ODFForm(BaseModelForm):
    class Meta:
        model = ODF
        fields = "__all__"


class ODFPortForm(BaseModelForm):
    class Meta:
        model = ODFPort
        fields = "__all__"

    def clean(self):
        data = super().clean()
        odf = data.get("odf")
        number = data.get("port_number")

        if odf and number is not None:
            if not 1 <= number <= odf.port_count:
                self.add_error(
                    "port_number",
                    "Số cổng vượt giới hạn của ODF."
                )

        return data


class SplitterForm(BaseModelForm):
    class Meta:
        model = Splitter
        fields = "__all__"


class SplitterPortForm(BaseModelForm):
    class Meta:
        model = SplitterPort
        fields = "__all__"

    def clean(self):
        data = super().clean()

        splitter = data.get("splitter")
        number = data.get("port_number")
        port_type = data.get("port_type")

        if splitter and number is not None:

            if port_type == "input" and number != 1:
                self.add_error(
                    "port_number",
                    "Splitter chỉ có một cổng đầu vào."
                )

            if port_type == "output":
                if not 1 <= number <= splitter.split_ratio:
                    self.add_error(
                        "port_number",
                        "Số cổng vượt tỷ lệ chia quang."
                    )

        return data


class ONTForm(BaseModelForm):
    class Meta:
        model = ONT
        fields = "__all__"
