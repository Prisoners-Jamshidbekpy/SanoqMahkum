import os

JAZZMIN_SETTINGS = {
    "site_title": os.getenv("JAZZMIN_TITLE"),
    "site_header": os.getenv("JAZZMIN_HEADER"),
    "site_brand": os.getenv("JAZZMIN_BRAND"),
    "language_chooser": True,
}
