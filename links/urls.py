from django.urls import path

from . import views

urlpatterns = [
    path("", views.link_list, name="link-list"),
    path("links/<int:pk>/edit/", views.edit_link, name="link-edit"),
    path("links/<int:pk>/status/", views.update_status, name="link-status"),
    path("links/<int:pk>/delete/", views.delete_link, name="link-delete"),
]
