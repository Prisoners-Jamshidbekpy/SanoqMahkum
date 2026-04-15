from django.urls import path

from .api import (
    LogoutAPIView,
    PhoneLoginAPIView,
    ProfileInfoAPIView,
    RefreshTokenAPIView,
    RegisterView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", PhoneLoginAPIView.as_view(), name="login"),
    path("token/refresh/", RefreshTokenAPIView.as_view(), name="token-refresh"),
    path("logout/", LogoutAPIView.as_view(), name="logout"),
    path("profile/", ProfileInfoAPIView.as_view(), name="profile-info"),
]
