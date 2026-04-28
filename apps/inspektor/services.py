from __future__ import annotations

from copy import copy
from dataclasses import dataclass

from django.db.models import QuerySet
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.common.api.v1.GuinDashboard.services import normalize_language_code, serialize_reference
from apps.common.models import Colony, Object
from apps.employes.choices import Role

from .models import InspectorSession, InspectorSessionRole

SUPPORTED_SOURCE_ROLES = {
    Role.MANZIL_KOLONIYA,
    Role.KALONIYA_ADMIN,
    Role.INSPEKTOR,
}


@dataclass(frozen=True)
class InspectorScope:
    session: InspectorSession
    selected_role: str
    colony: Colony | None
    selected_object: Object | None


def is_supported_inspector_user(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and getattr(user, "role", None) in SUPPORTED_SOURCE_ROLES
        and (getattr(user, "colony_id", None) or getattr(user, "object_id", None))
    )


def ensure_supported_inspector_user(user):
    if not is_supported_inspector_user(user):
        raise PermissionDenied("Sizga inspektor app bo'yicha kirish ruxsati berilmagan.")


def get_available_roles(user) -> list[str]:
    ensure_supported_inspector_user(user)
    if user.role in {Role.MANZIL_KOLONIYA, Role.KALONIYA_ADMIN}:
        return [InspectorSessionRole.MANZIL_KOLONIYA, InspectorSessionRole.INSPEKTOR]
    return [InspectorSessionRole.INSPEKTOR]


def get_accessible_objects(user) -> QuerySet[Object]:
    ensure_supported_inspector_user(user)
    queryset = Object._default_manager.select_related(
        "colony",
        "colony__province",
        "colony__province__region",
        "object_type",
    ).order_by("id")
    if getattr(user, "colony_id", None):
        return queryset.filter(colony_id=user.colony_id)
    if getattr(user, "object_id", None):
        return queryset.filter(pk=user.object_id)
    return queryset.none()


def get_or_create_inspector_session(user) -> InspectorSession:
    ensure_supported_inspector_user(user)
    session, _created = InspectorSession.objects.select_related(
        "selected_object",
        "selected_object__colony",
        "selected_object__colony__province",
        "selected_object__colony__province__region",
        "selected_object__object_type",
    ).get_or_create(user=user)
    return session


def set_selected_role(*, session: InspectorSession, selected_role: str) -> InspectorSession:
    available_roles = set(get_available_roles(session.user))
    if selected_role not in available_roles:
        raise ValidationError(
            {"selected_role": "Bu foydalanuvchi uchun tanlangan rolga ruxsat yo'q."}
        )
    session.selected_role = selected_role
    session.selected_object = None
    session.full_clean()
    session.save(update_fields=["selected_role", "selected_object", "updated_at"])
    return get_or_create_inspector_session(session.user)


def set_selected_object(*, session: InspectorSession, selected_object_id: int) -> InspectorSession:
    if session.selected_role != InspectorSessionRole.INSPEKTOR:
        raise ValidationError({"selected_role": "Avval inspektor roli tanlanishi kerak."})
    selected_object = get_accessible_objects(session.user).filter(pk=selected_object_id).first()
    if selected_object is None:
        raise ValidationError({"selected_object_id": "Tanlangan obyekt sizga biriktirilmagan."})
    session.selected_object = selected_object
    session.full_clean()
    session.save(update_fields=["selected_object", "updated_at"])
    return get_or_create_inspector_session(session.user)


def clear_session_scope(session: InspectorSession):
    session.selected_role = None
    session.selected_object = None
    session.save(update_fields=["selected_role", "selected_object", "updated_at"])


def get_active_scope(user) -> InspectorScope:
    session = get_or_create_inspector_session(user)
    if not session.selected_role:
        raise ValidationError({"selected_role": "Avval rol tanlang."})
    if session.selected_role == InspectorSessionRole.INSPEKTOR and not session.selected_object_id:
        raise ValidationError({"selected_object": "Inspektor roli uchun obyekt tanlang."})
    colony = (
        session.selected_object.colony
        if session.selected_object_id
        else getattr(user, "colony", None)
    )
    return InspectorScope(
        session=session,
        selected_role=session.selected_role,
        colony=colony,
        selected_object=session.selected_object,
    )


def build_scoped_user(user, scope: InspectorScope):
    scoped_user = copy(user)
    scoped_user.role = scope.selected_role
    scoped_user.colony = scope.colony
    scoped_user.colony_id = scope.colony.id if scope.colony else None
    scoped_user.province_id = scope.colony.province_id if scope.colony else None
    scoped_user.region_id = scope.colony.province.region_id if scope.colony else None
    scoped_user.object = scope.selected_object
    scoped_user.object_id = scope.selected_object.id if scope.selected_object else None
    return scoped_user


def serialize_role_option(role_value: str) -> dict[str, str]:
    return {"value": role_value, "label": str(Role(role_value).label)}


def build_session_payload(user, *, language_code: str | None = None) -> dict:
    session = get_or_create_inspector_session(user)
    normalized_language = normalize_language_code(language_code)
    available_objects = list(get_accessible_objects(user))
    selected_object = None
    if session.selected_object_id:
        selected_object = serialize_reference(
            session.selected_object,
            language_code=normalized_language,
        )

    colony = None
    if session.selected_object_id:
        colony = serialize_reference(
            session.selected_object.colony, language_code=normalized_language
        )
    elif getattr(user, "colony", None) is not None:
        colony = serialize_reference(user.colony, language_code=normalized_language)

    return {
        "user_id": user.id,
        "full_name": user.full_name,
        "phone": user.phone,
        "actual_role": serialize_role_option(user.role),
        "available_roles": [
            serialize_role_option(role_value) for role_value in get_available_roles(user)
        ],
        "selected_role": serialize_role_option(session.selected_role)
        if session.selected_role
        else None,
        "colony": colony,
        "selected_object": selected_object,
        "available_objects": [
            serialize_reference(obj, language_code=normalized_language) for obj in available_objects
        ],
        "mode_ready": bool(
            session.selected_role
            and (
                session.selected_role == InspectorSessionRole.MANZIL_KOLONIYA
                or session.selected_object_id
            )
        ),
    }
