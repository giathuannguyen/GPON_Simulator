
from devices.forms import BaseModelForm
from .models import FiberSegment


class FiberSegmentForm(BaseModelForm):

    class Meta:
        model = FiberSegment
        fields = "__all__"
