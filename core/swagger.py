from django.urls import re_path
from drf_yasg import openapi
from drf_yasg.generators import OpenAPISchemaGenerator
from drf_yasg.views import get_schema_view
from rest_framework import permissions


class BothHttpAndHttpsSchemaGenerator(OpenAPISchemaGenerator):
    def get_schema(self, request=None, public=False):
        schema = super().get_schema(request, public)
        if request and request.is_secure():
            schema.schemes = ["https", "http"]
        else:
            schema.schemes = ["http", "https"]

        return schema


schema_view = get_schema_view(
    openapi.Info(
        title="Sanoq Mahkum API",
        default_version="v1",
        description=(
            "Ushbu API Sanoq Mahkum loyihasi uchun yaratilgan. "
            "Bu API orqali mahkumlar, kasalliklar, jazo muassasalari va boshqa tegishli "
            "ma'lumotlarni boshqarish mumkin."
        ),
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="jamshidbekshodibekov2004@gmail.com"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    generator_class=BothHttpAndHttpsSchemaGenerator,
    permission_classes=(permissions.AllowAny,),
)
swagger_urlpatterns = [
    re_path(
        r"^swagger(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),
    re_path(
        r"^swagger/$",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    re_path(
        r"^redoc/$",
        schema_view.with_ui("redoc", cache_timeout=0),
        name="schema-redoc",
    ),
]
