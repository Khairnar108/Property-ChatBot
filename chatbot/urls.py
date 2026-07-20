from django.urls import path
from . import views

urlpatterns = [
    path("", views.chat_view, name="chat"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("api/chat/", views.chat_api, name="chat_api"),
    path("api/book/<int:property_id>/", views.book_property, name="book_property"),
    path("bookings/", views.my_bookings, name="my_bookings"),
]
