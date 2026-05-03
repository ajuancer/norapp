from django.urls import path

from . import views

app_name = "attendance"

urlpatterns = [
    # ACTIVITIES
    # Main list and pagination (HTMX injected)
    path("activities/", views.activity_list, name="activity-list"),
    # Modal form creation
    path("activities/add/", views.activity_add, name="activity-add"),
    path(
        "activities/<int:pk>/edit/",
        views.activity_edit,
        name="activity-edit",
    ),
    # HTMX partials for row states
    path("activities/<int:pk>/row/", views.activity_row, name="activity-row"),
    path(
        "activities/<int:pk>/unfold/",
        views.activity_unfold,
        name="activity-unfold",
    ),
    # Deletion endpoint
    path(
        "activities/<int:pk>/delete/",
        views.activity_delete,
        name="activity-delete",
    ),
    # Fragment for sessions related to the activity
    path(
        "activities/<int:pk>/sessions-fragment/",
        views.activity_sessions_fragment,
        name="activity-sessions-fragment",
    ),
    # SESSIONS
    # Main list and pagination (HTMX injected)
    path("sessions/", views.session_list, name="session-list"),
    # Modal form creation
    path("sessions/add/", views.session_add, name="session-add"),
    path(
        "sessions/<int:pk>/edit/",
        views.session_edit,
        name="session-edit",
    ),
    # HTMX partials for row states
    path("sessions/<int:pk>/row/", views.session_row, name="session-row"),
    path(
        "sessions/<int:pk>/unfold/",
        views.session_unfold,
        name="session-unfold",
    ),
    # Deletion endpoint
    path(
        "sessions/<int:pk>/delete/",
        views.session_delete,
        name="session-delete",
    ),
]
