from django.urls import path

from . import views

app_name = "members"

urlpatterns = [
    # SERVICE USERS
    # Main list and pagination (HTMX injected)
    path("service-users/", views.serviceuser_list, name="serviceuser-list"),
    # Modal form creation
    path("service-users/add/", views.serviceuser_add, name="serviceuser-add"),
    path(
        "service-users/<int:pk>/edit/",
        views.serviceuser_edit,
        name="serviceuser-edit",
    ),
    # HTMX partials for row states
    path("service-users/<int:pk>/row/", views.serviceuser_row, name="serviceuser-row"),
    path(
        "service-users/<int:pk>/unfold/",
        views.serviceuser_unfold,
        name="serviceuser-unfold",
    ),
    # Deletion endpoint
    path(
        "service-users/<int:pk>/delete/",
        views.serviceuser_delete,
        name="serviceuser-delete",
    ),
    # SPONSORS
    # Main list and pagination (HTMX injected)
    path("sponsor/", views.sponsor_list, name="sponsor-list"),
    # Modal form creation
    path("sponsor/add/", views.sponsor_add, name="sponsor-add"),
    path(
        "sponsor-users/<int:pk>/edit/",
        views.sponsor_edit,
        name="sponsor-edit",
    ),
    # HTMX partials for row states
    path("sponsor/<int:pk>/row/", views.sponsor_row, name="sponsor-row"),
    path(
        "sponsor/<int:pk>/unfold/",
        views.sponsor_unfold,
        name="sponsor-unfold",
    ),
    # Deletion endpoint
    path(
        "sponsor/<int:pk>/delete/",
        views.sponsor_delete,
        name="sponsor-delete",
    ),
]
