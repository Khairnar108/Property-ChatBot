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
    path("add-property/", views.add_property, name="add_property"),
    path("my-properties/", views.my_properties, name="my_properties"),
    path("delete-property/<int:property_id>/", views.delete_property, name="delete_property"),
    path("api/save/<int:property_id>/", views.toggle_save_property, name="toggle_save_property"),
    path("saved/", views.saved_properties_view, name="saved_properties"),
    path("api/property/<int:property_id>/", views.property_detail_api, name="property_detail_api"),
]
