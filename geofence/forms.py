from django import forms

from geofence.models import Geofence


class GeofenceForm(forms.ModelForm):
    class Meta:
        model = Geofence
        fields = ('name', 'zone_type', 'latitude', 'longitude', 'radius_meters', 'notify_on_enter', 'notify_on_exit')
        widgets = {
            'latitude': forms.HiddenInput(),
            'longitude': forms.HiddenInput(),
        }
