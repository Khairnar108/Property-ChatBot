from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from chatbot.models import Property

SAMPLE_DATA = [
    dict(title="Cozy PG near Metro", property_type="PG", purpose="Rent", city="Mumbai",
         area="Andheri", price=8500, bedrooms=1, bathrooms=1, parking=False,
         furnished="Furnished", amenities="metro,wifi,lift", contact_number="9820011223"),
    dict(title="Budget Room for Students", property_type="Room", purpose="Rent", city="Mumbai",
         area="Kurla", price=6000, bedrooms=1, bathrooms=1, parking=False,
         furnished="Semi", amenities="college,wifi", contact_number="9820011224"),
    dict(title="2 BHK Flat Pune", property_type="Flat", purpose="Rent", city="Pune",
         area="Baner", price=18000, bedrooms=2, bathrooms=2, parking=True,
         furnished="Semi", amenities="metro,hospital,college", contact_number="9922033445"),
    dict(title="1 BHK Flat Pune Metro View", property_type="Flat", purpose="Rent", city="Pune",
         area="Shivajinagar", price=14500, bedrooms=1, bathrooms=1, parking=True,
         furnished="Furnished", amenities="metro,gym,lift", contact_number="9922033446"),
    dict(title="2 BHK Flat for Sale Pune", property_type="Flat", purpose="Buy", city="Pune",
         area="Wakad", price=6800000, bedrooms=2, bathrooms=2, parking=True,
         furnished="Unfurnished", amenities="park,school", contact_number="9922033447"),
    dict(title="3 BHK House Pune", property_type="House", purpose="Buy", city="Pune",
         area="Hinjewadi", price=9500000, bedrooms=3, bathrooms=3, parking=True,
         furnished="Semi", amenities="park,gym,mall", contact_number="9922033448"),
    dict(title="Spacious Room Bangalore", property_type="Room", purpose="Rent", city="Bangalore",
         area="Koramangala", price=9000, bedrooms=1, bathrooms=1, parking=False,
         furnished="Furnished", amenities="metro,mall,wifi", contact_number="9845066778"),
    dict(title="1 BHK Flat Bangalore", property_type="Flat", purpose="Rent", city="Bangalore",
         area="Indiranagar", price=21000, bedrooms=1, bathrooms=1, parking=True,
         furnished="Furnished", amenities="metro,gym,hospital", contact_number="9845066779"),
]


class Command(BaseCommand):
    help = "Seeds the database with a sample owner and sample properties for testing"

    def handle(self, *args, **options):
        owner, created = User.objects.get_or_create(username="demo_owner", defaults={"email": "owner@example.com"})
        if created:
            owner.set_password("demopass123")
            owner.save()
            self.stdout.write(self.style.SUCCESS("Created demo_owner / demopass123"))

        created_count = 0
        for entry in SAMPLE_DATA:
            _, was_created = Property.objects.get_or_create(title=entry["title"], defaults={**entry, "owner": owner})
            if was_created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Seeded {created_count} new properties (total: {Property.objects.count()})"))
