from __future__ import annotations

from datetime import date, datetime

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from smart_selects.db_fields import ChainedForeignKey

from apps.base.models import BaseModel
from apps.common.models import Colony, Object, Region
from apps.prisoners.models import Prisoner

from .choices import AttendanceRecordStatus, AttendanceSessionStatus, AttendanceTimeType


def format_local_datetime(value):
    if value is None:
        return ""
    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")


class FaceIDDevice(BaseModel):
    """FaceID qurilmasi konfiguratsiyasi va holati."""

    region = models.ForeignKey(
        Region,
        on_delete=models.RESTRICT,
        related_name="faceid_devices",
        verbose_name=_("Mintaqa"),
        null=True,
        blank=True,
    )
    colony = ChainedForeignKey(
        Colony,
        chained_field="region",
        chained_model_field="province__region",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.RESTRICT,
        related_name="faceid_devices",
        verbose_name=_("Koloniya"),
        null=True,
        blank=True,
    )
    object = ChainedForeignKey(
        Object,
        chained_field="colony",
        chained_model_field="colony",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.RESTRICT,
        related_name="faceid_devices",
        verbose_name=_("Obyekt"),
        null=True,
        blank=True,
    )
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
        if not self.object_id:
            return
        if self.colony_id and self.object.colony_id != self.colony_id:
            raise ValidationError({"object": _("Obyekt tanlangan koloniyaga mos emas.")})
        if self.region_id and self.object.colony.province.region_id != self.region_id:
            raise ValidationError({"colony": _("Koloniya tanlangan mintaqaga mos emas.")})

    def save(self, *args, **kwargs):
        if self.object_id:
            self.colony = self.object.colony
            self.region = self.object.colony.province.region
        self.unique_key = f"{self.ipv4}_{self.channel_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        display_name = self.device_name or self.device_id or self.unique_key
        return f"{display_name} ({self.ipv4}:{self.port} - Kanal {self.channel_id})"


class AttendenceTimeSlot(BaseModel):
    """Attendance uchun vaqt sloti."""

    time_type = models.CharField(
        max_length=20,
        choices=AttendanceTimeType.choices,
        verbose_name=_("Vaqt turi"),
    )
    start_time = models.TimeField(verbose_name=_("Boshlanish vaqti"))
    during_time = models.DurationField(verbose_name=_("Davomiylik"))
    is_active = models.BooleanField(default=True, verbose_name=_("Faolmi?"))

    class Meta:
        verbose_name = _("Attendance Vaqt Sloti")
        verbose_name_plural = _("Attendance Vaqt Slotlari")
        ordering = ("time_type", "start_time")

    @property
    def finish_time(self):
        anchor = datetime.combine(date.today(), self.start_time)
        return (anchor + self.during_time).time()

    def __str__(self):
        return (
            f"{self.get_time_type_display()}: "
            f"{self.start_time.strftime('%H:%M')} - "
            f"{self.finish_time.strftime('%H:%M')}"
        )


class AttendanceObject(BaseModel):
    """Yo'qlama o‘tadigan obyekt va uning doimiy scope’i."""

    name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name=_("Yo'qlama nomi"),
    )
    region = models.ForeignKey(
        Region,
        on_delete=models.RESTRICT,
        related_name="attendance_objects",
        verbose_name=_("Mintaqa"),
        null=True,
        blank=True,
    )
    colony = ChainedForeignKey(
        Colony,
        chained_field="region",
        chained_model_field="province__region",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.RESTRICT,
        related_name="attendance_objects",
        verbose_name=_("Koloniya"),
        null=True,
        blank=True,
    )
    object = ChainedForeignKey(
        Object,
        chained_field="colony",
        chained_model_field="colony",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.RESTRICT,
        related_name="attendance_objects",
        verbose_name=_("Obyekt"),
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Faolmi?"))
    attendance_times_slots = models.ManyToManyField(
        AttendenceTimeSlot,
        through="AttendanceObjectTimeSlot",
        related_name="attendance_objects",
        verbose_name=_("Attendance Vaqt Slotlari"),
        blank=True,
    )

    class Meta:
        verbose_name = _("Yo'qlama Obyekti")
        verbose_name_plural = _("Yo'qlama Obyektlari")
        constraints = (
            models.UniqueConstraint(
                fields=["region", "colony", "object"],
                name="attendance_unique_object_scope",
            ),
        )

    def clean(self):
        if not self.object_id:
            return
        if self.colony_id and self.object.colony_id != self.colony_id:
            raise ValidationError({"object": _("Obyekt tanlangan koloniyaga mos emas.")})
        if self.region_id and self.object.colony.province.region_id != self.region_id:
            raise ValidationError({"colony": _("Koloniya tanlangan mintaqaga mos emas.")})

    def save(self, *args, **kwargs):
        if self.object_id:
            self.colony = self.object.colony
            self.region = self.object.colony.province.region
            if not self.name:
                self.name = self.object.name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name or (self.object.name if self.object_id else str(self.pk))


class AttendanceObjectTimeSlot(BaseModel):
    """Obyekt va vaqt slot o‘rtasidagi bog‘lanish."""

    attendance_object = models.ForeignKey(
        AttendanceObject,
        on_delete=models.CASCADE,
        related_name="object_time_slots",
        verbose_name=_("Attendance Obyekti"),
    )
    time_slot = models.ForeignKey(
        AttendenceTimeSlot,
        on_delete=models.CASCADE,
        related_name="time_slot_objects",
        verbose_name=_("Vaqt Sloti"),
    )

    class Meta:
        verbose_name = _("Attendance Obyekt-Vaqt Sloti")
        verbose_name_plural = _("Attendance Obyekt-Vaqt Slotlari")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_object", "time_slot"],
                name="attendance_unique_object_time_slot",
            ),
        )

    def __str__(self):
        return f"{self.attendance_object} - {self.time_slot}"


class AttendanceObjectRecord(BaseModel):
    """Har bir sana va slot bo‘yicha obyekt yo‘qlama sessiyasi."""

    attendance_object = models.ForeignKey(
        AttendanceObject,
        on_delete=models.CASCADE,
        related_name="records",
        verbose_name=_("Attendance Obyekti"),
    )
    time_slot = models.ForeignKey(
        AttendenceTimeSlot,
        on_delete=models.CASCADE,
        related_name="object_records",
        verbose_name=_("Vaqt Sloti"),
    )
    date = models.DateField(default=timezone.localdate, verbose_name=_("Sana"))
    started_at = models.DateTimeField(verbose_name=_("Boshlangan vaqt"))
    finished_at = models.DateTimeField(verbose_name=_("Tugash vaqti"))
    status = models.CharField(
        max_length=25,
        choices=AttendanceSessionStatus.choices,
        default=AttendanceSessionStatus.SCHEDULED,
        verbose_name=_("Yo'qlama holati"),
    )
    total_prisoners = models.PositiveIntegerField(default=0, verbose_name=_("Jami mahkumlar"))
    present_count = models.PositiveIntegerField(default=0, verbose_name=_("Qatnashganlar"))
    missed_count = models.PositiveIntegerField(default=0, verbose_name=_("Qatnashmaganlar"))

    class Meta:
        verbose_name = _("Attendance Obyekt Yozuvi")
        verbose_name_plural = _("Attendance Obyekt Yozuvlari")
        ordering = ("-date", "-started_at")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_object", "time_slot", "date"],
                name="attendance_unique_object_record",
            ),
        )

    @property
    def pending_count(self):
        return max(self.total_prisoners - self.present_count - self.missed_count, 0)

    @property
    def progress_text(self):
        return f"{self.present_count}/{self.total_prisoners}"

    def sync_status(self, *, now=None):
        now = now or timezone.now()
        if now < self.started_at:
            self.status = AttendanceSessionStatus.SCHEDULED
        elif now < self.finished_at:
            self.status = AttendanceSessionStatus.ACTIVE
        else:
            self.status = AttendanceSessionStatus.FINISHED
        return self.status

    def __str__(self):
        return (
            f"{self.attendance_object} - "
            f"{self.date} - "
            f"{self.time_slot.start_time.strftime('%H:%M')}"
        )


class AttendancePrisoner(BaseModel):
    """Obyekt bo‘yicha kundalik yo‘qlamaga tushgan mahkum."""

    prisoner = models.ForeignKey(
        Prisoner,
        on_delete=models.CASCADE,
        related_name="attendance_assignments",
        verbose_name=_("Mahkum"),
    )
    attendance_object = models.ForeignKey(
        AttendanceObject,
        on_delete=models.CASCADE,
        related_name="attendance_prisoners",
        verbose_name=_("Attendance Obyekti"),
    )
    date = models.DateField(default=timezone.localdate, verbose_name=_("Sana"))
    status = models.CharField(
        max_length=25,
        choices=AttendanceRecordStatus.choices,
        default=AttendanceRecordStatus.SCHEDULED,
        verbose_name=_("Yo'qlama holati"),
    )

    class Meta:
        verbose_name = _("Attendance Mahkum")
        verbose_name_plural = _("Attendance Mahkumlar")
        ordering = ("-date", "prisoner__full_name")
        constraints = (
            models.UniqueConstraint(
                fields=["prisoner", "attendance_object", "date"],
                name="attendance_unique_prisoner_assignment",
            ),
        )

    def __str__(self):
        return f"{self.prisoner.full_name} - {self.attendance_object} - {self.date}"


class AttendanceRecord(BaseModel):
    """Mahkumning ma’lum yo‘qlama sessiyasi bo‘yicha yakuniy/live holati."""

    attendance_object_record = models.ForeignKey(
        AttendanceObjectRecord,
        on_delete=models.CASCADE,
        related_name="prisoner_records",
        verbose_name=_("Attendance Obyekt Yozuvi"),
        null=True,
        blank=True,
    )
    attendance_prisoner = models.ForeignKey(
        AttendancePrisoner,
        on_delete=models.CASCADE,
        related_name="records",
        verbose_name=_("Attendance Mahkum"),
    )
    prisoner = models.ForeignKey(
        Prisoner,
        on_delete=models.CASCADE,
        related_name="attendance_records",
        verbose_name=_("Mahkum"),
    )
    timestamp = models.DateTimeField(default=timezone.now, verbose_name=_("Vaqt"))
    status = models.CharField(
        max_length=25,
        choices=AttendanceRecordStatus.choices,
        default=AttendanceRecordStatus.SCHEDULED,
        verbose_name=_("Yo'qlama holati"),
    )
    note = models.TextField(blank=True, null=True, verbose_name=_("Izoh"))

    class Meta:
        verbose_name = _("Attendance Mahkum Yozuvi")
        verbose_name_plural = _("Attendance Mahkum Yozuvlari")
        ordering = ("-timestamp", "-created_at")
        constraints = (
            models.UniqueConstraint(
                fields=["attendance_object_record", "attendance_prisoner"],
                name="attendance_unique_prisoner_record",
            ),
        )

    @property
    def attendance_object(self):
        if not self.attendance_object_record_id:
            return None
        return self.attendance_object_record.attendance_object

    def __str__(self):
        attendance_object = self.attendance_object or _("Obyekt yo'q")
        return (
            f"{self.prisoner.full_name} - "
            f"{attendance_object} - "
            f"{format_local_datetime(self.timestamp)} - "
            f"{self.get_status_display()}"
        )


AttendencePrisonerRecord = AttendanceRecord


class FaceIDEvent(BaseModel):
    """Qurilmadan kelgan JSON event logi."""

    device = models.ForeignKey(
        FaceIDDevice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
        verbose_name=_("Qurilma"),
    )
    received_at = models.DateTimeField(default=timezone.now, verbose_name=_("Qabul qilingan vaqt"))
    event_time = models.DateTimeField(default=timezone.now, verbose_name=_("Event vaqti"))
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
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_("Employee No"),
    )
    person_name = models.CharField(max_length=255, blank=True, null=True, verbose_name=_("Ism"))
    current_verify_mode = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_("Verify rejimi"),
    )
    attendance_status = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_("Attendance status"),
    )
    status_value = models.IntegerField(blank=True, null=True, verbose_name=_("Status value"))
    ip_address = models.GenericIPAddressField(
        protocol="both",
        unpack_ipv4=True,
        blank=True,
        null=True,
        verbose_name=_("IP manzil"),
    )
    mac_address = models.CharField(
        max_length=100, blank=True, null=True, verbose_name=_("MAC adresi")
    )
    channel_id = models.PositiveIntegerField(blank=True, null=True, verbose_name=_("Kanal ID"))
    event_device_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Event qurilma ID"),
    )
    raw_payload = models.JSONField(verbose_name=_("Xom JSON payload"))

    class Meta:
        verbose_name = _("FaceID event log")
        verbose_name_plural = _("FaceID event loglari")
        ordering = ("-event_time", "-created_at")
        indexes = (
            models.Index(fields=["event_time"]),
            models.Index(fields=["employee_no", "event_time"]),
            models.Index(fields=["device", "event_time"]),
        )

    def __str__(self):
        source = self.employee_no or self.person_name or self.event_type or "event"
        return f"{source} - {format_local_datetime(self.event_time)}"
