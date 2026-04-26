# Attendance models

## Umumiy arxitektura

Hozirgi `attendance` moduli 6 qatlamga ajralgan:

1. `FaceIDDevice` - qurilma konfiguratsiyasi
2. `AttendenceTimeSlot` - vaqt template'i
3. `AttendanceObject` - attendance scope
4. `AttendanceObjectTimeSlot` - object va slot ko'prigi
5. `AttendanceObjectRecord` va `AttendancePrisoner` - kunlik session va assignment qatlami
6. `FaceIDEvent` va `AttendanceRecord` - raw audit va yakuniy natija

Bu ajratish sabab:

- recurring vaqt alohida boshqariladi
- kunlik sessiya alohida saqlanadi
- raw event audit business natijadan ajraladi
- dashboard summary `AttendanceObjectRecord` ustida ishlaydi

## Asosiy modellar

### `FaceIDDevice`

Qurilmaning joylashuvi va texnik identifikatorini saqlaydi.

Muhim fieldlar:

- `region`
- `colony`
- `object`
- `ipv4`
- `channel_id`
- `device_id`
- `mac_address`
- `is_active`
- `last_seen`
- `last_event_time`
- `is_online`

Resolve tartibi:

1. `mac_address`
2. `device_id`
3. `ipv4 + channel_id`

`unique_key = ipv4_channel` saqlanadi.

### `AttendenceTimeSlot`

Bu qayta ishlatiladigan vaqt template'i.

Fieldlar:

- `time_type`
- `start_time`
- `during_time`
- `is_active`

Foydasi:

- sana saqlamaydi
- bir nechta objectga biriktirilishi mumkin
- admin orqali markaziy boshqariladi

`finish_time` property orqali tugash vaqti hisoblanadi.

### `AttendanceObject`

Bu attendance scope markazi.

U:

- qaysi `region/colony/object` uchun yo'qlama yurishini belgilaydi
- qaysi slotlar ishlashini belgilaydi
- qaysi prisoner'lar shu object attendance'iga tushishini belgilaydi

Muhim fieldlar:

- `name`
- `region`
- `colony`
- `object`
- `is_active`
- `attendance_times_slots`

Muhim constraint:

```text
Unique(region, colony, object)
```

### `AttendanceObjectTimeSlot`

Bu `AttendanceObject` va `AttendenceTimeSlot` o'rtasidagi ko'prik model.

Constraint:

```text
Unique(attendance_object, time_slot)
```

### `AttendanceObjectRecord`

Bu real kunlik sessiya summary modeli.

Fieldlar:

- `attendance_object`
- `time_slot`
- `date`
- `started_at`
- `finished_at`
- `status`
- `total_prisoners`
- `present_count`
- `missed_count`

Derived property:

- `pending_count`
- `progress_text`

Muhim constraint:

```text
Unique(attendance_object, time_slot, date)
```

Demak bitta object va bitta slot uchun bir kunda faqat bitta session row bo'ladi.

### `AttendancePrisoner`

Bu mahkumning ma'lum object va ma'lum sana attendance'iga tushgan assignment row'i.

Fieldlar:

- `prisoner`
- `attendance_object`
- `date`
- `status`

Status odatda:

- `scheduled`
- `present`
- `missed`

Constraint:

```text
Unique(prisoner, attendance_object, date)
```

Bu yerda assignment kunlik ishlaydi. Shu sabab bir mahkum ertaga yana yangi row bilan tushishi mumkin.

### `AttendanceRecord`

Bu yakuniy yoki live result row'i.

Fieldlar:

- `attendance_object_record`
- `attendance_prisoner`
- `prisoner`
- `timestamp`
- `status`
- `note`

Muhim constraint:

```text
Unique(attendance_object_record, attendance_prisoner)
```

Demak bitta mahkum bitta session ichida bitta final row'ga ega bo'ladi.

`missed` keyinchalik `present` ga aylanishi mumkin.

### `FaceIDEvent`

Bu faqat raw event log.

Muhim jihat:

- attendance business status bu modelda yurmaydi
- `processing_status`, `processing_note`, `attendance_time`, `prisoner` kabi eski bog'lanishlar yo'q
- event faqat audit/history uchun saqlanadi

Fieldlar:

- `device`
- `received_at`
- `event_time`
- `event_type`
- `event_state`
- `major_event_type`
- `sub_event_type`
- `serial_no`
- `verify_no`
- `employee_no`
- `person_name`
- `current_verify_mode`
- `attendance_status`
- `status_value`
- `ip_address`
- `mac_address`
- `channel_id`
- `event_device_id`
- `raw_payload`

## Hozirgi lifecycle

Qisqa oqim:

```text
AttendanceObject + AttendenceTimeSlot
-> AttendanceObjectRecord
-> AttendancePrisoner
-> AttendanceRecord
```

FaceID event oqimi esa alohida:

```text
FaceID payload -> FaceIDEvent(raw log) -> AttendanceRecord(present/missed)
```

## Status va vaqt mantig'i

`AttendanceObjectRecord.status` vaqtga qarab hisoblanadi:

- `now < started_at` -> `scheduled`
- `started_at <= now < finished_at` -> `active`
- `now >= finished_at` -> `finished`

Frontend uchun `Faol/Yakunlangan` ko'rinishi shu statusdan olinadi.

## Ko'p tillilik

`apps/attendance/translation.py` ichida hozir quyidagilar tarjima qilinadi:

- `FaceIDDevice.device_name`
- `FaceIDDevice.device_type`
- `AttendanceObject.name`
- `AttendanceRecord.note`

Qolgan label va admin sarlavhalar `gettext_lazy` orqali ishlaydi.
