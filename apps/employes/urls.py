from django.urls import path

from .api import PhoneLoginAPIView, RegisterView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", PhoneLoginAPIView.as_view(), name="login"),
]
