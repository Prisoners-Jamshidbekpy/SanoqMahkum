"""
Django admin uchun rollar bo‘yicha queryset va ruxsatlar.
REST/dashboarddagi `apply_role_scope` bilan bir xil g‘oya.
"""

from __future__ import annotations

from django.contrib.auth.models import Group

from apps.employes.choices import Role

FULL_ACCESS_ROLES = frozenset({Role.SUPERADMIN, Role.GUIN})
MINTAQA_ROLES = frozenset({Role.MINTAQA, Role.MINTAQA_ADMIN})
COLONY_ROLES = frozenset({Role.MANZIL_KOLONIYA, Role.KALONIYA_ADMIN})

# Jazzmin / admin indeks: Group permission bo‘lmasa ham kirish (faqat o‘z hududi)
SCOPED_STAFF_ROLES = frozenset(set(MINTAQA_ROLES) | set(COLONY_ROLES) | {Role.INSPEKTOR})

SCOPED_RELATED_MODELS: frozenset = frozenset()


def _role(user):
    return getattr(user, "role", None)


def is_full_admin(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_superuser", False):
        return True
    return getattr(user, "role", None) in FULL_ACCESS_ROLES


def scoped_staff_has_assigned_territory(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    role = _role(user)
    if role in MINTAQA_ROLES:
        return bool(user.region_id)
    if role in COLONY_ROLES:
        return bool(user.colony_id)
    if role == Role.INSPEKTOR:
        return bool(user.object_id)
    return False


def is_scoped_staff_admin(user) -> bool:
    if not user or not user.is_authenticated or not user.is_staff:
        return False
    if is_full_admin(user):
        return False
    if _role(user) not in SCOPED_STAFF_ROLES:
        return False
    return scoped_staff_has_assigned_territory(user)


def implicit_admin_model_access(user) -> bool:
    """
    Django `auth_permission` / guruhlar bermasdan ham admin modellariga kirish.
    - SUPERADMIN, GUIN (to‘liq ma’lumot)
    - Mintaqa / koloniya / inspektor (faqat o‘z hududi)
    """
    if not user or not user.is_authenticated or not user.is_staff:
        return False
    return is_full_admin(user) or is_scoped_staff_admin(user)


def scope_queryset_for_model(qs, user, model):
    """Model va foydalanuvchi roli bo‘yicha querysetni toraytirish."""
    if is_full_admin(user):
        return qs
    role = _role(user)
    if role is None:
        return qs.none()

    from apps.attendance.models import (
        AttendanceObject,
        AttendanceObjectRecord,
        AttendanceObjectTimeSlot,
        AttendancePrisoner,
        AttendanceRecord,
        AttendenceTimeSlot,
        FaceIDDevice,
        FaceIDEvent,
    )
    from apps.cameras.models import CameraDevice, HumanDetectionEvent
    from apps.common.models import Colony, Object, ObjectType, Province, Region
    from apps.employes.models import Employe
    from apps.inspektor.models import InspectorSession
    from apps.prisoners.models import (
        CriminalArticle,
        Disability,
        Disease,
        ObjectTypePrisonerStatus,
        Prisoner,
        PrisonerArticle,
        PrisonerDisease,
        PrisonerPropensity,
        PrisonerStatus,
        Propensity,
        Sentence_Term,
    )

    if model is Region:
        if role in MINTAQA_ROLES:
            if user.region_id:
                return qs.filter(pk=user.region_id)
            return qs.none()
        if role in COLONY_ROLES:
            region_pk = user.region_id
            if not region_pk and user.colony_id:
                region_pk = (
                    Colony.objects.filter(pk=user.colony_id)
                    .values_list("province__region_id", flat=True)
                    .first()
                )
            if region_pk:
                return qs.filter(pk=region_pk)
            return qs.none()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            region_pk = (
                Object.objects.filter(pk=user.object_id)
                .values_list("colony__province__region_id", flat=True)
                .first()
            )
            if region_pk:
                return qs.filter(pk=region_pk)
            return qs.none()
        return qs.none()

    if model is Province:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(region_id=user.region_id)
        if role in COLONY_ROLES:
            if user.province_id:
                return qs.filter(pk=user.province_id)
            if user.colony_id:
                return qs.filter(colonies=user.colony_id)
            return qs.none()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(colonies__objects__id=user.object_id).distinct()
        return qs.none()

    if model is Colony:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(province__region_id=user.region_id)
        if role in COLONY_ROLES:
            if user.colony_id:
                return qs.filter(pk=user.colony_id)
            return qs.none()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(objects__id=user.object_id).distinct()
        return qs.none()

    if model is Object:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(colony__province__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(pk=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(pk=user.object_id)
        return qs.none()

    if model is ObjectType:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(objects__colony__province__region_id=user.region_id).distinct()
        if role in COLONY_ROLES:
            qs = qs.filter(objects__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(objects__id=user.object_id)
            return qs.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(objects__id=user.object_id).distinct()
        return qs.none()

    if model is PrisonerStatus:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoner__region_id=user.region_id).distinct()
        if role in COLONY_ROLES:
            qs = qs.filter(prisoner__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(prisoner__place_object_id=user.object_id)
            return qs.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoner__place_object_id=user.object_id).distinct()
        return qs.none()

    if model is ObjectTypePrisonerStatus:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(
                object_type__objects__colony__province__region_id=user.region_id
            ).distinct()
        if role in COLONY_ROLES:
            qs = qs.filter(object_type__objects__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(object_type__objects__id=user.object_id)
            return qs.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(object_type__objects__id=user.object_id).distinct()
        return qs.none()

    if model is Prisoner:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(place_object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(place_object_id=user.object_id)
        return qs.none()

    if model is Disability:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoner__region_id=user.region_id).distinct()
        if role in COLONY_ROLES:
            qs = qs.filter(prisoner__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(prisoner__place_object_id=user.object_id)
            return qs.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoner__place_object_id=user.object_id).distinct()
        return qs.none()

    if model is Disease:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoners__region_id=user.region_id).distinct()
        if role in COLONY_ROLES:
            qs = qs.filter(prisoners__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(prisoners__place_object_id=user.object_id)
            return qs.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoners__place_object_id=user.object_id).distinct()
        return qs.none()

    if model is Propensity:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoners__region_id=user.region_id).distinct()
        if role in COLONY_ROLES:
            scoped = qs.filter(prisoners__colony_id=user.colony_id)
            if user.object_id:
                scoped = scoped.filter(prisoners__place_object_id=user.object_id)
            return scoped.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoners__place_object_id=user.object_id).distinct()
        return qs.none()

    if model is CriminalArticle:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoner_articles__prisoner__region_id=user.region_id).distinct()
        if role in COLONY_ROLES:
            qs = qs.filter(prisoner_articles__prisoner__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(prisoner_articles__prisoner__place_object_id=user.object_id)
            return qs.distinct()
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoner_articles__prisoner__place_object_id=user.object_id).distinct()
        return qs.none()

    if model in (PrisonerArticle, PrisonerDisease, PrisonerPropensity, Sentence_Term):
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoner__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(prisoner__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(prisoner__place_object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoner__place_object_id=user.object_id)
        return qs.none()

    if model is FaceIDDevice:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(object_id=user.object_id)
        return qs.none()

    if model is AttendanceObjectTimeSlot:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(attendance_object__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(attendance_object__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(attendance_object__object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(attendance_object__object_id=user.object_id)
        return qs.none()

    if model is AttendenceTimeSlot:
        return qs

    if model is AttendanceObject:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(object_id=user.object_id)
        return qs.none()

    if model is AttendanceObjectRecord:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(attendance_object__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(attendance_object__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(attendance_object__object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(attendance_object__object_id=user.object_id)
        return qs.none()

    if model is AttendancePrisoner:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(
                prisoner__region_id=user.region_id,
                attendance_object__region_id=user.region_id,
            )
        if role in COLONY_ROLES:
            qs = qs.filter(
                prisoner__colony_id=user.colony_id,
                attendance_object__colony_id=user.colony_id,
            )
            if user.object_id:
                qs = qs.filter(
                    prisoner__place_object_id=user.object_id,
                    attendance_object__object_id=user.object_id,
                )
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(
                prisoner__place_object_id=user.object_id,
                attendance_object__object_id=user.object_id,
            )
        return qs.none()

    if model is AttendanceRecord:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(prisoner__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(prisoner__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(prisoner__place_object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(prisoner__place_object_id=user.object_id)
        return qs.none()

    if model is FaceIDEvent:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(device__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(device__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(device__object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(device__object_id=user.object_id)
        return qs.none()

    if model is CameraDevice:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(object__colony__province__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(object__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(object_id=user.object_id)
        return qs.none()

    if model is HumanDetectionEvent:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(camera_device__object__colony__province__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(camera_device__object__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(camera_device__object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(camera_device__object_id=user.object_id)
        return qs.none()

    if model is InspectorSession:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(user__region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(user__colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(user__object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(user__object_id=user.object_id)
        return qs.none()

    if model is Employe:
        if role in MINTAQA_ROLES:
            if not user.region_id:
                return qs.none()
            return qs.filter(region_id=user.region_id)
        if role in COLONY_ROLES:
            qs = qs.filter(colony_id=user.colony_id)
            if user.object_id:
                qs = qs.filter(object_id=user.object_id)
            return qs
        if role == Role.INSPEKTOR:
            if not user.object_id:
                return qs.none()
            return qs.filter(object_id=user.object_id)
        return qs.none()

    if model is Group:
        return qs.none()

    return qs.none()


def _register_scoped_models():
    global SCOPED_RELATED_MODELS
    from apps.attendance.models import (
        AttendanceObject,
        AttendanceObjectRecord,
        AttendanceObjectTimeSlot,
        AttendancePrisoner,
        AttendanceRecord,
        AttendenceTimeSlot,
        FaceIDDevice,
        FaceIDEvent,
    )
    from apps.cameras.models import CameraDevice, HumanDetectionEvent
    from apps.common.models import Colony, Object, ObjectType, Province, Region
    from apps.employes.models import Employe
    from apps.inspektor.models import InspectorSession
    from apps.prisoners.models import (
        CriminalArticle,
        Disability,
        Disease,
        ObjectTypePrisonerStatus,
        Prisoner,
        PrisonerArticle,
        PrisonerDisease,
        PrisonerPropensity,
        PrisonerStatus,
        Propensity,
        Sentence_Term,
    )

    SCOPED_RELATED_MODELS = frozenset(
        {
            Region,
            Province,
            Colony,
            Object,
            ObjectType,
            ObjectTypePrisonerStatus,
            PrisonerStatus,
            Disability,
            Disease,
            Propensity,
            CriminalArticle,
            Prisoner,
            PrisonerArticle,
            PrisonerDisease,
            PrisonerPropensity,
            Sentence_Term,
            FaceIDDevice,
            AttendenceTimeSlot,
            AttendanceObjectTimeSlot,
            AttendanceObject,
            AttendanceObjectRecord,
            AttendancePrisoner,
            AttendanceRecord,
            FaceIDEvent,
            CameraDevice,
            HumanDetectionEvent,
            InspectorSession,
            Employe,
        }
    )


_register_scoped_models()


def _object_in_scoped_queryset(admin_instance, request, obj) -> bool:
    if is_full_admin(request.user):
        return True
    qs = admin_instance.get_queryset(request).filter(pk=obj.pk)
    return qs.exists()


class RoleScopedAdminMixin:
    """
    Rol bo‘yicha queryset + ruxsatlar.

    Rollar (`Role`): SUPERADMIN, GUIN — butun tizim; MINTAQA, MINTAQA_ADMIN — mintaqa;
    KALONIYA_ADMIN, MANZIL_KOLONIYA — koloniya (+ ixtiyoriy obyekt); INSPEKTOR — obyekt.
    SUPERADMIN/GUIN ham Django permission siz kirishi uchun
    `implicit_admin_model_access` ishaltiladi.
    Mintaqa jadvali va Group faqat to‘liq admin uchun ochiladi.
    """

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_authenticated:
            return qs.none()
        return scope_queryset_for_model(qs, request.user, self.model)

    def has_module_permission(self, request):
        if not request.user.is_authenticated:
            return False
        from apps.common.models import Region

        if self.model is Region and not is_full_admin(request.user):
            return False
        if self.model is Group and not is_full_admin(request.user):
            return False
        if implicit_admin_model_access(request.user):
            return True
        return super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        if obj is not None and not _object_in_scoped_queryset(self, request, obj):
            return False
        if implicit_admin_model_access(request.user):
            return True
        return super().has_view_permission(request, obj)

    def has_add_permission(self, request, obj=None):
        """Inline admin `obj` (ota yozuv) bilan chaqiradi — imzo `obj=None` bo‘lishi shart."""
        if implicit_admin_model_access(request.user):
            return True
        if obj is not None:
            return super().has_add_permission(request, obj)
        return super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        if obj is not None and not _object_in_scoped_queryset(self, request, obj):
            return False
        if implicit_admin_model_access(request.user):
            return True
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and not _object_in_scoped_queryset(self, request, obj):
            return False
        if implicit_admin_model_access(request.user):
            return True
        return super().has_delete_permission(request, obj)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if (
            request.user.is_authenticated
            and not is_full_admin(request.user)
            and db_field.remote_field.model in SCOPED_RELATED_MODELS
        ):
            db = kwargs.get("using")
            related_model = db_field.remote_field.model
            qs = related_model._default_manager.all()
            if db:
                qs = qs.using(db)
            kwargs["queryset"] = scope_queryset_for_model(qs, request.user, related_model)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if (
            request.user.is_authenticated
            and not is_full_admin(request.user)
            and db_field.remote_field.model is Group
        ):
            kwargs["queryset"] = Group.objects.none()
        return super().formfield_for_manytomany(db_field, request, **kwargs)
