from django import forms
from .models import Property


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = [
            "title", "property_type", "purpose", "city", "area", "price",
            "bedrooms", "bathrooms", "parking", "furnished", "amenities",
            "description", "image", "contact_number",
        ]
        widgets = {
            "amenities": forms.TextInput(attrs={
                "placeholder": "metro, hospital, college, gym, wifi, garden"
            }),
            "description": forms.Textarea(attrs={"rows": 4}),
            "title": forms.TextInput(attrs={"placeholder": "e.g. 2 BHK Flat near Metro"}),
            "area": forms.TextInput(attrs={"placeholder": "e.g. Baner"}),
            "contact_number": forms.TextInput(attrs={"placeholder": "e.g. 9876543210"}),
        }
        help_texts = {
            "amenities": "Comma separated - these words are what the chatbot matches against.",
            "price": "Monthly rent if renting, total price if selling.",
        }
