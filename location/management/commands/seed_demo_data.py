"""
Seeds a demo family with a few users, live locations, a geofence, and a
resolved SOS alert, so reviewers can log in and see a populated UI
immediately instead of an empty state.

Usage:
    python manage.py seed_demo_data
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from alerts.models import SOSAlert
from family.models import Family, FamilyMember
from geofence.models import Geofence
from location.models import LiveLocation, LocationHistory


class Command(BaseCommand):
    help = 'Seeds sample demo data: 1 family, 4 users, live locations, a geofence, and a resolved SOS alert.'

    def handle(self, *args, **options):
        if User.objects.filter(username='dad_ahmed').exists():
            self.stdout.write(self.style.WARNING('Demo data already exists. Skipping.'))
            return

        # --- Users --------------------------------------------------------
        dad = User.objects.create_user(
            username='dad_ahmed', email='ahmed@example.com', password='DemoPass123!',
            first_name='Ahmed', last_name='Khan', role=User.Role.PARENT,
        )
        mom = User.objects.create_user(
            username='mom_sara', email='sara@example.com', password='DemoPass123!',
            first_name='Sara', last_name='Khan', role=User.Role.PARENT,
        )
        teen = User.objects.create_user(
            username='son_ali', email='ali@example.com', password='DemoPass123!',
            first_name='Ali', last_name='Khan', role=User.Role.MEMBER,
        )
        kid = User.objects.create_user(
            username='daughter_zara', email='zara@example.com', password='DemoPass123!',
            first_name='Zara', last_name='Khan', role=User.Role.MEMBER,
        )

        for u in (dad, mom, teen, kid):
            u.profile.grant_location_consent()

        # --- Family ---------------------------------------------------------
        family = Family.objects.create(name='The Khan Family', description='Demo family for reviewers', created_by=dad)
        FamilyMember.objects.create(family=family, user=dad, role=FamilyMember.FamilyRole.OWNER,
                                     can_manage_geofences=True, can_invite_members=True, can_remove_members=True)
        FamilyMember.objects.create(family=family, user=mom, role=FamilyMember.FamilyRole.PARENT,
                                     can_manage_geofences=True, can_invite_members=True)
        FamilyMember.objects.create(family=family, user=teen, role=FamilyMember.FamilyRole.MEMBER)
        FamilyMember.objects.create(family=family, user=kid, role=FamilyMember.FamilyRole.MEMBER)

        # --- Live locations (Riyadh-area sample coordinates) -----------------
        sample_points = [
            (dad, 24.7136, 46.6753, 'King Fahd Rd, Riyadh', 82),
            (mom, 24.7255, 46.6288, 'Olaya St, Riyadh', 65),
            (teen, 24.6877, 46.7219, 'King Khalid International Airport Rd', 41),
            (kid, 24.7743, 46.7386, 'Al Nakheel District, Riyadh', 90),
        ]
        for user, lat, lng, address, battery in sample_points:
            LiveLocation.objects.create(
                user=user, family=family, latitude=lat, longitude=lng,
                address=address, battery_level=battery, is_sharing=True,
            )
            LocationHistory.objects.create(
                user=user, family=family, latitude=lat, longitude=lng,
                address=address, battery_level=battery, recorded_at=timezone.now(),
            )

        # --- Geofence ---------------------------------------------------------
        Geofence.objects.create(
            family=family, name='Home', zone_type=Geofence.ZoneType.HOME,
            latitude=24.7136, longitude=46.6753, radius_meters=200, created_by=dad,
        )

        # --- Resolved SOS example -------------------------------------------
        alert = SOSAlert.objects.create(
            family=family, triggered_by=teen, latitude=24.6877, longitude=46.7219,
            address='Airport Rd, Riyadh', message='Car broke down, all okay now.',
        )
        alert.resolve(dad, false_alarm=False)

        self.stdout.write(self.style.SUCCESS(
            'Demo data created! Login as dad_ahmed / mom_sara / son_ali / daughter_zara '
            'with password: DemoPass123!'
        ))
