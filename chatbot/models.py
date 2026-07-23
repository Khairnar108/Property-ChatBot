from django.db import models
from django.contrib.auth.models import User


class Property(models.Model):
    TYPE_CHOICES = [
        ("PG", "PG"),
        ("Room", "Room"),
        ("Flat", "Flat"),
        ("House", "House"),
    ]
    PURPOSE_CHOICES = [
        ("Rent", "Rent"),
        ("Buy", "Buy"),
    ]
    FURNISHED_CHOICES = [
        ("Furnished", "Furnished"),
        ("Semi", "Semi Furnished"),
        ("Unfurnished", "Unfurnished"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="properties")
    title = models.CharField(max_length=150)
    property_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES, default="Rent")
    city = models.CharField(max_length=80)
    area = models.CharField(max_length=120, blank=True)
    price = models.PositiveIntegerField(help_text="Monthly rent or total sale price")
    bedrooms = models.PositiveSmallIntegerField(default=1)
    bathrooms = models.PositiveSmallIntegerField(default=1)
    parking = models.BooleanField(default=False)
    furnished = models.CharField(max_length=15, choices=FURNISHED_CHOICES, default="Unfurnished")
    amenities = models.CharField(
        max_length=250, blank=True,
        help_text="Comma separated, e.g. metro,hospital,college,gym,lift,wifi"
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="property_images/", blank=True, null=True)
    contact_number = models.CharField(max_length=15, blank=True, help_text="Shown to interested users via 'Contact owner'")
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def amenities_list(self):
        return [a.strip().lower() for a in self.amenities.split(",") if a.strip()]

    def __str__(self):
        return f"{self.title} ({self.city})"


class Booking(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Confirmed", "Confirmed"),
        ("Cancelled", "Cancelled"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="bookings")
    visit_date = models.DateField()
    visit_time = models.TimeField()
    phone_number = models.CharField(max_length=15)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Booking #{self.id} - {self.property.title}"


class SavedProperty(models.Model):
    """Lets a user 'favorite' a property to revisit later."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_properties")
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="saved_by")
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "property")

    def __str__(self):
        return f"{self.user.username} saved {self.property.title}"


class ChatMessage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="chat_messages")
    message = models.TextField()
    bot_reply = models.TextField(blank=True)
    extracted_filters = models.JSONField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Chat #{self.id} - {self.user.username}"
