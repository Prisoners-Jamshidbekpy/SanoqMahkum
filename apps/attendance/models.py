from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.base.models import BaseModel
from apps.common.models import Colony, Object, Region
from apps.prisoners.models import Prisoner

from .choices import (
    AttendanceAssignmentStatus,
    AttendanceRecordStatus,
    AttendanceSessionStatus,
    AttendanceStatusObject,
    AttendanceTimeType,
    FaceIDEventStatus,
)


def format_local_datetime(value):
    if value is None:
        return ""
    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")


class FaceIDDevice(BaseModel):
    """Hikvision/FaceID qurilmasi konfiguratsiyasi va holati."""

    region = models.ForeignKey(Region, on_delete=models.RESTRICT, verbose_name=_("Mintaqa"))
    colony = models.ForeignKey(Colony, on_delete=models.RESTRICT, verbose_name=_("Koloniya"))
    object = models.ForeignKey(Object, on_delete=models.RESTRICT, verbose_name=_("Ob'ekti"))
    device_name = models.CharField(max_length=255, null=True, blank=True, verbose_name=_("Nomi"))
    ipv4 = models.GenericIPAddressField(protocol="IPv4", verbose_name=_("IPv4 manzili"))
    ipv6 = models.GenericIPAddressField(
        protocol="IPv6",
        null=True,
        blank=True,
        verbose_name=_("IPv6 manzili"),
    )
    port = models.PositiveIntegerField(default=80, verbose_name=_("Port raqami"))
    channel_id = models.PositiveIntegerField(default=1, verbose_name=_("Kanal ID"))
    unique_key = models.CharField(
        max_length=128,
        unique=True,
        editable=False,
        verbose_name=_("Unikal kalit"),
        help_text=_("IP + kanal bo'yicha device ni aniq topish uchun"),
    )
    username = models.CharField(max_length=255, verbose_name=_("Foydalanuvchi nomi"))
    password = models.CharField(max_length=255, verbose_name=_("Parol"))
    device_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        db_index=True,
        verbose_name=_("Qurilma ID"),
    )
    mac_address = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        db_index=True,
        verbose_name=_("MAC adresi"),
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Faolmi?"))
    callback_url = models.URLField(blank=True, null=True, verbose_name=_("Callback URL"))
    serial_number = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_("Seriya raqami"),
    )
    device_type = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Qurilma turi"),
    )
    last_seen = models.DateTimeField(
        blank=True, null=True, verbose_name=_("Oxirgi ko'rilgan vaqti")
    )
    last_event_time = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Oxirgi voqea vaqti"),
    )
    is_online = models.BooleanField(default=True, verbose_name=_("Onlaynmi?"))

    class Meta:
        verbose_name = _("FaceID Qurilmasi")
        verbose_name_plural = _("FaceID Qurilmalari")
        constraints = (
            models.UniqueConstraint(
                fields=["ipv4", "channel_id"],
                name="attendance_unique_device_ipv4_channel",
            ),
        )

    def clean(self):
        if self.object.colony_id != self.colony_id:
            raise ValidationError({"object": _("Obyekt tanlangan koloniyaga mos emas.")})
        if self.colony.province.region_id != self.region_id:
            raise ValidationError({"colony": _("Koloniya tanlangan mintaqaga mos emas.")})

    def save(self, *args, **kwargs):
        self.unique_key = f"{self.ipv4}_{self.channel_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        display_name = self.device_name or self.device_id or self.unique_key
        return f"{display_name} ({self.ipv4}:{self.port} - Kanal {self.channel_id})"


class AttendanceDailySlot(BaseModel):
    """Har kuni takrorlanadigan yo'qlama vaqt sloti."""

    attendance_object = models.ForeignKey(
        "AttendanceObject",
        on_delete=models.CASCADE,
        related_name="daily_slots",
        verbose_name=_("Object yo'qlama"),
    )
    start_time = models.TimeField(
        verbose_name=_("Boshlanish soati"),
        help_text=_("Har kuni yo'qlama shu vaqtda boshlanadi"),
    )
    duration_minutes = models.PositiveSmallIntegerField(
        default=30,
        verbose_name=_("Davomiyligi (daqiqada)"),
    )
    time_type = models.CharField(
        max_length=32,
        choices=AttendanceTimeType.choices,
        verbose_name=_("Yo'qlama turi"),
        editable=False,
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Faolmi?"))

    class Meta:
        verbose_name = _("Yo'qlama sloti")
        verbose_name_plural = _("Yo'qlama slotlari")
        ordering = ("attendance_object", "start_time")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_object", "start_time"],
                name="attendance_unique_daily_slot_per_object",
            ),
        )

    @staticmethod
    def infer_time_type(start_time):
        hour = start_time.hour
        if 6 <= hour < 18:
            return AttendanceTimeType.DAY
        return AttendanceTimeType.NIGHT

    def clean(self):
        if self.duration_minutes <= 0:
            raise ValidationError({"duration_minutes": _("Davomiylik 0 dan katta bo'lishi kerak.")})
        self.time_type = self.infer_time_type(self.start_time)

    def save(self, *args, **kwargs):
        self.time_type = self.infer_time_type(self.start_time)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.attendance_object.object.name} - {self.start_time.strftime('%H:%M')}"


class AttendanceTime(BaseModel):
    """Yo'qlama boshlanish va tugash oynasi."""

    slot = models.ForeignKey(
        AttendanceDailySlot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_times",
        verbose_name=_("Yo'qlama sloti"),
    )
    occurrence_date = models.DateField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name=_("Occurrence sanasi"),
    )
    starts_at = models.DateTimeField(
        verbose_name=_("Boshlanish vaqti"),
        help_text=_("Yo'qlama shu vaqtda boshlanadi"),
    )
    ends_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_("Tugash vaqti"),
        help_text=_("Bo'sh bo'lsa boshlanish vaqtidan 1 soat keyin avtomatik qo'yiladi"),
    )
    duration_minutes = models.PositiveSmallIntegerField(
        default=60,
        verbose_name=_("Davomiyligi (daqiqada)"),
    )
    time_type = models.CharField(
        max_length=32,
        choices=AttendanceTimeType.choices,
        verbose_name=_("Yo'qlama turi"),
    )
    status = models.CharField(
        max_length=32,
        choices=AttendanceSessionStatus.choices,
        default=AttendanceSessionStatus.SCHEDULED,
        verbose_name=_("Holati"),
    )
    started_at = models.DateTimeField(
        blank=True, null=True, verbose_name=_("Amalda boshlangan vaqti")
    )
    finished_at = models.DateTimeField(
        blank=True, null=True, verbose_name=_("Amalda tugagan vaqti")
    )

    class Meta:
        verbose_name = _("Yo'qlama vaqti")
        verbose_name_plural = _("Yo'qlama vaqtlari")
        ordering = ("-starts_at",)
        indexes = (
            models.Index(fields=["status", "starts_at", "ends_at"]),
            models.Index(fields=["starts_at", "ends_at"]),
            models.Index(fields=["slot", "occurrence_date"]),
        )
        constraints = (
            models.UniqueConstraint(
                fields=["slot", "occurrence_date"],
                condition=Q(slot__isnull=False, occurrence_date__isnull=False),
                name="attendance_unique_slot_occurrence_date",
            ),
        )

    @property
    def window_end(self):
        return self.ends_at or (self.starts_at + timedelta(minutes=self.duration_minutes))

    def is_open_for(self, when=None):
        when = when or timezone.now()
        return (
            self.status != AttendanceSessionStatus.CANCELED
            and self.starts_at <= when < self.window_end
        )

    def sync_status(self, now=None):
        now = now or timezone.now()
        if self.status == AttendanceSessionStatus.CANCELED:
            return self.status
        if now < self.starts_at:
            self.status = AttendanceSessionStatus.SCHEDULED
        elif self.starts_at <= now < self.window_end:
            self.status = AttendanceSessionStatus.ACTIVE
            self.started_at = self.started_at or self.starts_at
        else:
            self.status = AttendanceSessionStatus.FINISHED
            self.started_at = self.started_at or self.starts_at
            self.finished_at = self.finished_at or self.window_end
        return self.status

    def clean(self):
        if self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError(
                {"ends_at": _("Tugash vaqti boshlanish vaqtidan keyin bo'lishi kerak.")}
            )
        if self.duration_minutes <= 0:
            raise ValidationError({"duration_minutes": _("Davomiylik 0 dan katta bo'lishi kerak.")})

    def save(self, *args, **kwargs):
        if self.slot_id and self.occurrence_date is None:
            self.occurrence_date = timezone.localtime(self.starts_at).date()
        if not self.ends_at:
            self.ends_at = self.starts_at + timedelta(minutes=self.duration_minutes)
        self.sync_status()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{format_local_datetime(self.starts_at)} - {self.get_time_type_display()}"


class AttendanceObject(BaseModel):
    """Qaysi obyekt uchun yo'qlama o'tishi belgilanishi."""

    attendance_time = models.ManyToManyField(
        AttendanceTime,
        through="AttendanceTimeObject",
        verbose_name=_("Yo'qlama vaqtlari"),
    )
    status = models.CharField(
        max_length=32,
        blank=True,
        null=True,
        choices=AttendanceStatusObject.choices,
        default=AttendanceStatusObject.ACTIVE,
        verbose_name=_("Ob'ekt holati"),
    )
    region = models.ForeignKey(Region, on_delete=models.RESTRICT, verbose_name=_("Mintaqa"))
    colony = models.ForeignKey(Colony, on_delete=models.RESTRICT, verbose_name=_("Koloniya"))
    object = models.ForeignKey(Object, on_delete=models.RESTRICT, verbose_name=_("Ob'ekti"))

    class Meta:
        verbose_name = _("Object yo'qlama")
        verbose_name_plural = _("Object yo'qlamalari")
        constraints = (
            models.UniqueConstraint(
                fields=["region", "colony", "object"],
                name="attendance_unique_object_scope",
            ),
        )

    def clean(self):
        if self.object.colony_id != self.colony_id:
            raise ValidationError({"object": _("Obyekt tanlangan koloniyaga mos emas.")})
        if self.colony.province.region_id != self.region_id:
            raise ValidationError({"colony": _("Koloniya tanlangan mintaqaga mos emas.")})

    def __str__(self):
        return f"{self.object.name} - {self.get_status_display()}"


class AttendanceTimeObject(BaseModel):
    """Qaysi obyektga qaysi yo'qlama oynasi tegishli ekanini bog'laydi."""

    attendance_time = models.ForeignKey(
        AttendanceTime,
        on_delete=models.CASCADE,
        related_name="attendance_objects",
        verbose_name=_("Yo'qlama vaqti"),
    )
    attendance_object = models.ForeignKey(
        AttendanceObject,
        on_delete=models.CASCADE,
        related_name="attendance_times",
        verbose_name=_("Object yo'qlama"),
    )

    class Meta:
        verbose_name = _("Yo'qlama vaqti - Ob'ekt")
        verbose_name_plural = _("Yo'qlama vaqti - Ob'ektlar")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_time", "attendance_object"],
                name="attendance_unique_time_object",
            ),
        )

    def __str__(self):
        return (
            f"{self.attendance_object.object.name} - "
            f"{format_local_datetime(self.attendance_time.starts_at)}"
        )


class AttendancePrisoner(BaseModel):
    """Mahkumning qaysi attendance obyektiga tegishliligini bildiradi."""

    attendance_object = models.ForeignKey(
        AttendanceObject,
        on_delete=models.CASCADE,
        related_name="attendance_prisoners",
        verbose_name=_("Object yo'qlama"),
    )
    prisoner = models.ForeignKey(
        Prisoner,
        on_delete=models.CASCADE,
        related_name="attendance_assignments",
        verbose_name=_("Mahkum"),
    )
    faceid_identifier = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        db_index=True,
        verbose_name=_("FaceID identifikatori"),
        help_text=_("Qurilmadan keladigan employeeNo yoki boshqa identifikator"),
    )
    status = models.CharField(
        max_length=32,
        blank=True,
        null=True,
        choices=AttendanceAssignmentStatus.choices,
        default=AttendanceAssignmentStatus.ACTIVE,
        verbose_name=_("Mahkum holati yo'qlama"),
    )
    attendance_time = models.ManyToManyField(
        AttendanceTime,
        through="AttendanceTimePrisoner",
        verbose_name=_("Yo'qlama vaqtlari"),
    )

    class Meta:
        verbose_name = _("Mahkum yo'qlama")
        verbose_name_plural = _("Mahkum yo'qlamalari")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_object", "prisoner"],
                name="attendance_unique_object_prisoner",
            ),
        )

    def save(self, *args, **kwargs):
        if self.prisoner_id and self.prisoner.face_employee_no:
            self.faceid_identifier = self.prisoner.face_employee_no
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.prisoner.full_name} - {self.get_status_display()}"


class AttendanceTimePrisoner(BaseModel):
    """Mahkum aynan qaysi attendance oynasida tekshirilishini bog'laydi."""

    attendance_time = models.ForeignKey(
        AttendanceTime,
        on_delete=models.CASCADE,
        related_name="attendance_prisoners",
        verbose_name=_("Yo'qlama vaqti"),
    )
    attendance_prisoner = models.ForeignKey(
        AttendancePrisoner,
        on_delete=models.CASCADE,
        related_name="attendance_times",
        verbose_name=_("Mahkum yo'qlama"),
    )

    class Meta:
        verbose_name = _("Yo'qlama vaqti - Mahkum")
        verbose_name_plural = _("Yo'qlama vaqti - Mahkumlar")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_time", "attendance_prisoner"],
                name="attendance_unique_time_prisoner",
            ),
        )

    def __str__(self):
        return f"{self.attendance_prisoner} - {self.attendance_time}"


class FaceIDEvent(BaseModel):
    """Qurilmadan kelgan xom event va uni qayta ishlash natijasi."""

    device = models.ForeignKey(
        FaceIDDevice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
        verbose_name=_("Qurilma"),
    )
    attendance_time = models.ForeignKey(
        AttendanceTime,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
        verbose_name=_("Yo'qlama vaqti"),
    )
    prisoner = models.ForeignKey(
        Prisoner,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="faceid_events",
        verbose_name=_("Mahkum"),
    )
    attendance_prisoner = models.ForeignKey(
        AttendancePrisoner,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="faceid_events",
        verbose_name=_("Mahkum yo'qlama"),
    )
    event_time = models.DateTimeField(verbose_name=_("Event vaqti"))
    event_type = models.CharField(
        max_length=100, blank=True, null=True, verbose_name=_("Event turi")
    )
    event_state = models.CharField(
        max_length=64, blank=True, null=True, verbose_name=_("Event holati")
    )
    major_event_type = models.IntegerField(
        blank=True, null=True, verbose_name=_("Major event turi")
    )
    sub_event_type = models.IntegerField(blank=True, null=True, verbose_name=_("Sub event turi"))
    serial_no = models.BigIntegerField(blank=True, null=True, verbose_name=_("Serial raqami"))
    verify_no = models.BigIntegerField(blank=True, null=True, verbose_name=_("Verify raqami"))
    employee_no = models.CharField(
        max_length=255, blank=True, null=True, verbose_name=_("Employee No")
    )
    person_name = models.CharField(max_length=255, blank=True, null=True, verbose_name=_("Ism"))
    current_verify_mode = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_("Joriy verifikatsiya rejimi"),
    )
    attendance_status = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_("Attendance status"),
    )
    is_face_event = models.BooleanField(default=False, verbose_name=_("Face eventmi?"))
    is_successful = models.BooleanField(default=False, verbose_name=_("Muvaffaqiyatlimi?"))
    processing_status = models.CharField(
        max_length=32,
        choices=FaceIDEventStatus.choices,
        default=FaceIDEventStatus.RECEIVED,
        verbose_name=_("Qayta ishlash holati"),
    )
    processing_note = models.TextField(blank=True, null=True, verbose_name=_("Izoh"))
    raw_payload = models.JSONField(verbose_name=_("Xom payload"))

    class Meta:
        verbose_name = _("FaceID event")
        verbose_name_plural = _("FaceID eventlar")
        ordering = ("-event_time", "-created_at")
        indexes = (
            models.Index(fields=["processing_status", "event_time"]),
            models.Index(fields=["employee_no", "event_time"]),
            models.Index(fields=["attendance_time", "processing_status"]),
        )
        constraints = (
            models.UniqueConstraint(
                fields=["device", "serial_no"],
                condition=Q(device__isnull=False, serial_no__isnull=False),
                name="attendance_unique_event_device_serial",
            ),
        )

    def __str__(self):
        return f"{self.event_type} / {format_local_datetime(self.event_time)}"


class AttendanceRecord(BaseModel):
    """Qabul qilingan event asosida yozilgan yakuniy attendance natija."""

    attendance_time = models.ForeignKey(
        AttendanceTime,
        on_delete=models.CASCADE,
        related_name="records",
        verbose_name=_("Yo'qlama vaqti"),
    )
    attendance_object = models.ForeignKey(
        AttendanceObject,
        on_delete=models.CASCADE,
        related_name="records",
        verbose_name=_("Object yo'qlama"),
    )
    attendance_prisoner = models.ForeignKey(
        AttendancePrisoner,
        on_delete=models.CASCADE,
        related_name="records",
        verbose_name=_("Mahkum yo'qlama"),
    )
    prisoner = models.ForeignKey(
        Prisoner,
        on_delete=models.CASCADE,
        related_name="attendance_records",
        verbose_name=_("Mahkum"),
    )
    device = models.ForeignKey(
        FaceIDDevice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_records",
        verbose_name=_("Qurilma"),
    )
    event = models.OneToOneField(
        FaceIDEvent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_record",
        verbose_name=_("FaceID event"),
    )
    status = models.CharField(
        max_length=32,
        choices=AttendanceRecordStatus.choices,
        default=AttendanceRecordStatus.PRESENT,
        verbose_name=_("Natija"),
    )
    recorded_at = models.DateTimeField(verbose_name=_("Belgilangan vaqt"))
    note = models.TextField(blank=True, null=True, verbose_name=_("Izoh"))

    class Meta:
        verbose_name = _("Attendance natijasi")
        verbose_name_plural = _("Attendance natijalari")
        ordering = ("-recorded_at", "-created_at")
        indexes = (
            models.Index(fields=["attendance_time", "status"]),
            models.Index(fields=["attendance_object", "status"]),
            models.Index(fields=["recorded_at", "status"]),
        )
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_time", "prisoner"],
                name="attendance_unique_record_time_prisoner",
            ),
        )

    def __str__(self):
        return (
            f"{self.prisoner.full_name} - {format_local_datetime(self.attendance_time.starts_at)}"
        )
