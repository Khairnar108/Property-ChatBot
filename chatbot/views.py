import json

from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Property, Booking, ChatMessage, SavedProperty
from .forms import PropertyForm
from .nlp_utils import extract_filters, rank_properties


def register_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("chat")
    else:
        form = UserCreationForm()
    return render(request, "chatbot/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("chat")
        return render(request, "chatbot/login.html", {"error": "Invalid credentials"})
    return render(request, "chatbot/login.html")


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def chat_view(request):
    history = ChatMessage.objects.filter(user=request.user).order_by("timestamp")[:50]
    return render(request, "chatbot/chat.html", {"history": history})


@login_required
@require_POST
def chat_api(request):
    """
    Main chatbot endpoint. Receives one free-text message, extracts
    filters, scores every available property against those filters,
    and returns ranked results with a match_score per property plus
    a plain-text bot reply summarising the top results.
    """
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid request body"}, status=400)

    message = (data.get("message") or "").strip()
    if not message:
        return JsonResponse({"error": "Empty message"}, status=400)

    known_cities = list(Property.objects.values_list("city", flat=True).distinct())
    filters = extract_filters(message, known_cities)

    queryset = Property.objects.filter(is_available=True)
    if "purpose" in filters:
        queryset = queryset.filter(purpose=filters["purpose"])

    ranked = rank_properties(queryset, filters)

    saved_ids = set(SavedProperty.objects.filter(user=request.user).values_list("property_id", flat=True))

    properties_json = []
    for r in ranked:
        p = r["property"]
        properties_json.append({
            "id": p.id,
            "title": p.title,
            "type": p.property_type,
            "purpose": p.purpose,
            "city": p.city,
            "area": p.area,
            "price": p.price,
            "bedrooms": p.bedrooms,
            "bathrooms": p.bathrooms,
            "furnished": p.furnished,
            "parking": p.parking,
            "amenities": p.amenities_list(),
            "image": p.image.url if p.image else None,
            "contact_number": p.contact_number,
            "description": p.description,
            "match_score": r["score"],
            "matched": r["matched"],
            "missed": r["missed"],
            "is_suggestion": r["is_suggestion"],
            "is_saved": p.id in saved_ids,
        })

    if not filters:
        bot_reply = "Tell me what you're looking for - city, budget, property type, bedrooms, or amenities."
    elif not properties_json:
        bot_reply = "I couldn't find anything close to that. Try widening your budget or city."
    else:
        best = properties_json[0]
        if best["is_suggestion"]:
            bot_reply = (f"No exact matches, but here are close options - "
                         f"top pick '{best['title']}' is a {best['match_score']}% match.")
        else:
            bot_reply = (f"Found {len(properties_json)} matching properties. "
                         f"Top pick: '{best['title']}' - {best['match_score']}% match to your requirements.")

    ChatMessage.objects.create(
        user=request.user,
        message=message,
        bot_reply=bot_reply,
        extracted_filters=filters,
    )

    return JsonResponse({
        "reply": bot_reply,
        "filters": filters,
        "properties": properties_json,
    })


@login_required
@require_POST
def book_property(request, property_id):
    prop = get_object_or_404(Property, id=property_id)
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid request body"}, status=400)

    required = ["visit_date", "visit_time", "phone_number"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return JsonResponse({"error": f"Missing fields: {', '.join(missing)}"}, status=400)

    booking = Booking.objects.create(
        user=request.user,
        property=prop,
        visit_date=data["visit_date"],
        visit_time=data["visit_time"],
        phone_number=data["phone_number"],
    )
    return JsonResponse({"success": True, "booking_id": booking.id})


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).select_related("property").order_by("-created_at")
    return render(request, "chatbot/bookings.html", {"bookings": bookings})


@login_required
def add_property(request):
    """Lets any logged-in user list a property they own (rent or sale)."""
    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES)
        if form.is_valid():
            prop = form.save(commit=False)
            prop.owner = request.user
            prop.save()
            return redirect("my_properties")
    else:
        form = PropertyForm()
    return render(request, "chatbot/add_property.html", {"form": form})


@login_required
def my_properties(request):
    properties = Property.objects.filter(owner=request.user).order_by("-created_at")
    return render(request, "chatbot/my_properties.html", {"properties": properties})


@login_required
@require_POST
def delete_property(request, property_id):
    prop = get_object_or_404(Property, id=property_id, owner=request.user)
    prop.delete()
    return redirect("my_properties")


@login_required
@require_POST
def toggle_save_property(request, property_id):
    """Favorite/unfavorite a property. Returns the new saved state."""
    prop = get_object_or_404(Property, id=property_id)
    saved, created = SavedProperty.objects.get_or_create(user=request.user, property=prop)
    if not created:
        saved.delete()
        return JsonResponse({"saved": False})
    return JsonResponse({"saved": True})


@login_required
def saved_properties_view(request):
    saved = SavedProperty.objects.filter(user=request.user).select_related("property").order_by("-saved_at")
    return render(request, "chatbot/saved_properties.html", {"saved": saved})


@login_required
def property_detail_api(request, property_id):
    """Full property details for the booking modal / detail popup, including image URL."""
    p = get_object_or_404(Property, id=property_id, is_available=True)
    return JsonResponse({
        "id": p.id,
        "title": p.title,
        "type": p.property_type,
        "purpose": p.purpose,
        "city": p.city,
        "area": p.area,
        "price": p.price,
        "bedrooms": p.bedrooms,
        "bathrooms": p.bathrooms,
        "parking": p.parking,
        "furnished": p.furnished,
        "amenities": p.amenities_list(),
        "image": p.image.url if p.image else None,
        "contact_number": p.contact_number,
        "description": p.description,
    })
