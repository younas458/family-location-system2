from django import forms

from family.models import Family, Invitation, FamilyMember


class FamilyCreateForm(forms.ModelForm):
    class Meta:
        model = Family
        fields = ('name', 'description')


class InvitationCreateForm(forms.ModelForm):
    class Meta:
        model = Invitation
        fields = ('invited_email', 'invited_role', 'max_uses')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['invited_email'].required = False
        self.fields['max_uses'].initial = 1


class JoinFamilyForm(forms.Form):
    code = forms.CharField(max_length=12, label='Invitation Code')


class MemberPermissionForm(forms.ModelForm):
    class Meta:
        model = FamilyMember
        fields = (
            'role', 'can_view_all_locations', 'can_view_history',
            'can_manage_geofences', 'can_invite_members', 'can_remove_members',
        )
