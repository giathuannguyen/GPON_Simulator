
from django import forms
from devices.forms import BaseModelForm
from .models import Subscriber


class SubscriberForm(BaseModelForm):

    class Meta:
        model = Subscriber
        fields = "__all__"

        widgets = {
            "installation_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d"
            )
        }

    def clean(self):
        data = super().clean()

        area = data.get("area")
        ont = data.get("ont")

        if area and ont:
            if ont.area_id != area.id:
                self.add_error(
                    "ont",
                    "Thiết bị ONT phải thuộc cùng khu vực với thuê bao."
                )

        return data
