import os

from django.utils.translation import gettext_lazy as _

# Jazzmin docs: https://django-jazzmin.readthedocs.io/

JAZZMIN_SETTINGS = {
    # Core
    "language_chooser": True,
    "show_ui_builder": False,
    "site_title": os.getenv("JAZZMIN_TITLE") or _("Sanoq Mahkum"),
    "site_header": os.getenv("JAZZMIN_HEADER") or _("Sanoq Mahkum"),
    "site_brand": os.getenv("JAZZMIN_BRAND") or _("Sanoq Mahkum"),
    "welcome_sign": _("Admin panelga xush kelibsiz!"),
    "copyright": _("Sanoq Mahkum © 2026"),
    # Logos / favicon (static/*)
    "site_logo": "img/logo.png",
    "login_logo": "img/logo_resized.png",
    "login_logo_dark": "img/logo_resized.png",
    "site_icon": "img/logo_resized.png",
    "user_avatar": "photo",  # Use the Employe model's avatar field for user avatars
    # Custom theme overrides
    "custom_css": "css/admin-theme.css",
    # Navigation
    "show_sidebar": True,
    # False = chapdagi app nomiga bosganda ochiladi/yopiladi (collapse/expand)
    "navigation_expanded": False,
    "hide_apps": [
        "django_celery_beat",
        "token_blacklist",
    ],
    # Icons (FontAwesome)
    "icons": {
        # Apps
        "common": "fas fa-building",
        "prisoners": "fas fa-user-lock",
        "attendance": "fas fa-clipboard-check",
        "employes": "fas fa-user-tie",
        "cameras": "fas fa-video",
        # Models
        # common
        "common.Region": "fas fa-globe",
        "common.Province": "fas fa-map",
        "common.Colony": "fas fa-home",
        "common.Object": "fas fa-cubes",
        "common.ObjectType": "fas fa-cube",
        # prisoners
        "prisoners.Prisoner": "fas fa-user-lock",
        "prisoners.Disability": "fas fa-wheelchair",
        "prisoners.PrisonerStatus": "fas fa-user-tag",
        "prisoners.Sentence_Term": "fas fa-hourglass-half",
        "prisoners.CriminalArticle": "fas fa-gavel",
        "prisoners.PrisonerArticle": "fas fa-link",
        "prisoners.Disease": "fas fa-notes-medical",
        "prisoners.PrisonerDisease": "fas fa-clipboard-list",
        "prisoners.ObjectTypePrisonerStatus": "fas fa-project-diagram",
        "prisoners.Propensity": "fas fa-user-tag",
        "prisoners.PrisonerPropensity": "fas fa-link",
        # attendance
        "attendance.FaceIDDevice": "fas fa-camera",
        "attendance.AttendenceTimeSlot": "fas fa-clock",
        "attendance.AttendanceObject": "fas fa-building",
        "attendance.AttendanceObjectRecord": "fas fa-calendar-check",
        "attendance.AttendancePrisoner": "fas fa-user-check",
        "attendance.FaceIDEvent": "fas fa-bell",
        "attendance.AttendanceRecord": "fas fa-clipboard-list",
        "attendance.AttendanceObjectTimeSlot": "fas fa-link",
        # employes
        "employes.Employe": "fas fa-user",
        # cameras
        "cameras.CameraDevice": "fas fa-video",
        "cameras.CameraEvent": "fas fa-video",
    },
    # Ordering
    "order_with_respect_to": [
        # Apps (sidebar group order)
        "common",
        "prisoners",
        "attendance",
        "employes",
        # employes
        "employes.Employe",
        # common
        "common.Region",
        "common.Province",
        "common.Colony",
        "common.ObjectType",
        "common.Object",
        # prisoners
        "prisoners.PrisonerStatus",
        "prisoners.Prisoner",
        "prisoners.Disability",
        "prisoners.Sentence_Term",
        "prisoners.CriminalArticle",
        "prisoners.PrisonerArticle",
        "prisoners.Disease",
        "prisoners.PrisonerDisease",
        "prisoners.ObjectTypePrisonerStatus",
        "prisoners.Propensity",
        "prisoners.PrisonerPropensity",
        # attendance
        "attendance.FaceIDDevice",
        "attendance.AttendenceTimeSlot",
        "attendance.AttendanceObject",
        "attendance.AttendanceObjectRecord",
        "attendance.AttendancePrisoner",
        "attendance.FaceIDEvent",
        "attendance.AttendanceRecord",
        "attendance.AttendanceObjectTimeSlot",
    ],
}

JAZZMIN_UI_TWEAKS = {
    # Navbar
    "navbar": "navbar-dark",
    "navbar_fixed": True,
    "navbar_small_text": False,
    # Sidebar
    "sidebar": "sidebar-dark-primary",
    "sidebar_fixed": True,
    "sidebar_nav_child_indent": True,
    "sidebar_scrollbar_small": True,
    "sidebar_scrollbar_auto_hide": True,
    # UI tweaks
    "body_small_text": False,
    "brand_small_text": False,
    # Jazzmin expects "accent-*" tokens (e.g. "accent-primary")
    "accent": "accent-primary",
    "button_corner": "rounded",
    "input_border_radius": 0.35,
    "card_border_radius": 0.6,
    # Animations
    "animation": True,
    "dropdown_animation": True,
    "progress_bar_striped": True,
    "progress_bar_animated": True,
    # Theme
    "theme": "default",
}
