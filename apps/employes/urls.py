from django.urls import path

from .api import PhoneLoginAPIView, ProfileInfoAPIView, RegisterView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", PhoneLoginAPIView.as_view(), name="login"),
    path("profile/", ProfileInfoAPIView.as_view(), name="profile-info"),
]
