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


api_info = openapi.Info(
    title="Sanoq Mahkum API",
    default_version="v1",
    description=(
        "Sanoq Mahkum REST API.\n\n"
        "Autentifikatsiya JWT orqali ishlaydi.\n\n"
        "1. `POST /api/v1/employes/login/` orqali `access` token oling.\n"
        "2. Swagger ichidagi `Authorize` tugmasini bosing.\n"
        "3. `Bearer <access_token>` formatida token kiriting.\n\n"
        "Shundan keyin himoyalangan endpointlar 401 bermasdan ishlaydi."
    ),
    contact=openapi.Contact(email="jamshidbekshodibekov2004@gmail.com"),
    license=openapi.License(name="BSD License"),
)

schema_view = get_schema_view(
    api_info,
    public=True,
    generator_class=BothHttpAndHttpsSchemaGenerator,
    authentication_classes=(),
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
