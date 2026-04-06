from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "SUPERADMIN"


class IsGuin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "GUIN"


class IsMintaqaAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "MINTAQA_ADMIN"


class IsKaloniyaAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "KALONIYA_ADMIN"


class IsInspektor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "INSPEKTOR"


class IsMintaqa(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "MINTAQA"


class IsManzilKoloniya(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "MANZIL_KOLONIYA"


class IsGuinOrSuperAdmin(BasePermission):
    message = "Sizda bu amal uchun yetarli ruxsat yo'q."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.role in {"GUIN", "SUPERADMIN"}


#     SUPERADMIN = 'SUPERADMIN', 'Super Admin'
#     GUIN = 'GUIN', 'Guin'
#     MINTAQA_ADMIN = 'MINTAQA_ADMIN', 'Mintaqa Admin'
#     KALONIYA_ADMIN = 'KALONIYA_ADMIN', 'Kaloniya Admin'
#     INSPEKTOR = 'INSPEKTOR', 'Inspektor'
#     MINTAQA = 'MINTAQA', 'Mintaqa'
#     MANZIL_KOLONIYA = 'MANZIL_KOLONIYA', 'Manzil Koloniya'
