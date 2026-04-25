# Attendance services

## Asosiy servis fayllari

### `apps/attendance/services.py`

Bu fayl attendance modulining yuragi hisoblanadi. Daily-slot arxitekturadagi asosiy biznes logika shu yerda.

## Request va event parse qilish funksiyalari

### `normalize_payload()`

String JSON kelsa dict'ga aylantiradi.

### `extract_request_payload()`

Webhook request'dan payloadni quyidagi tartibda oladi:

1. `event_log`
2. `request.data`
3. `request.body`

### `parse_event_time()`

`dateTime` ni timezone-aware `datetime` ga aylantiradi.

### `extract_event_fields()`

Payload ichidan kerakli attendance fieldlarni bitta obyektga yig'adi:

- `event_time`
- `employee_no`
- `serial_no`
- `sub_event_type`
- `current_verify_mode`
- va boshqalar

## Daily-slot va occurrence servislar

### `to_local_date()`

Datetime'dan lokal sana ajratadi.

Bu ayniqsa `event_time` bo'yicha qaysi kun occurrence yaratishni topishda kerak.

### `build_occurrence_start(slot, target_date)`

Slot va sanadan occurrence boshlanish vaqtini yasaydi.

### `generate_attendance_occurrence(slot, target_date)`

Bitta slot uchun bitta kunlik `AttendanceTime` yaratadi yoki yangilaydi.

Nima qiladi:

1. `starts_at = target_date + slot.start_time`
2. `ends_at = starts_at + duration_minutes`
3. `AttendanceTime.get_or_create(slot, occurrence_date)`
4. kerak bo'lsa fieldlarni update qiladi
5. `sync_occurrence_links()` ni chaqiradi

### `generate_daily_attendance_occurrences(target_date=None)`

Aktiv slotlarning hammasi uchun occurrence generatsiya qiladi.

Ishlatiladigan joylar:

- Celery task
- dashboard service
- event processing
- sync service

Bu attendance modulini self-healing qiladi. Ya'ni beat bir marta ishlamay qolsa ham, event kelganda occurrence yaratilib ketadi.

### `sync_occurrence_links(attendance_time)`

Generated occurrence uchun link jadvallarni sync qiladi:

- `AttendanceTimeObject`
- `AttendanceTimePrisoner`

Qoidasi:

- occurrence'ga object linki bo'lishi kerak
- shu objectdagi aktiv prisoner assignment'lar occurrence'ga ulanadi
- ortiqcha eski linklar o'chiriladi

## Eventni saralash va queue gate

### `is_successful_face_event()`

Faqat attendance uchun yaroqli success face eventni aniqlaydi.

Tekshiradi:

- `eventType`
- `eventState`
- `majorEventType`
- `subEventType`
- `currentVerifyMode`
- `statusValue`

### `has_known_face_identifier(employee_no)`

`employee_no` bazada aktiv `AttendancePrisoner.faceid_identifier` bilan mos tushadimi, shuni tekshiradi.

### `resolve_device(payload)`

Device'ni topadi:

1. `macAddress`
2. `deviceID`
3. `ipAddress + channelID`

### `should_enqueue_payload()`

Webhook shu funksiya orqali tezkor qaror qiladi.

Queue'ga yuborishdan oldin tekshiradi:

- event success face eventmi
- `employee_no` bormi
- bazada identifier bormi
- device aktivmi

## Attendance oynasini topish va status boshqarish

### `sync_attendance_windows(now=None)`

Bu funksiya ikki ish qiladi:

1. kerakli sana uchun occurrence yaratadi
2. `AttendanceTime.status` ni yangilaydi

Generated occurrence bo'lsa, ichidagi linklar ham qayta sync qilinadi.

### `find_active_attendance_link(device, event_time)`

Daily-slot modeldagi eng muhim lookup shu.

Jarayon:

1. `event_time` kuni uchun occurrence yaratadi
2. device region/colony/object'iga mos `AttendanceTimeObject` ni qidiradi
3. `starts_at <= event_time < ends_at` bo'lgan occurrence'ni oladi

Muhim nuqta:

- `FINISHED` status ham filter ichida bor
- agar event vaqt oralig'iga tushsa, occurrence topilishi mumkin
- topilgach kerak bo'lsa status `ACTIVE` ga qaytariladi

Bu edge case'larni yopadi, ayniqsa status delay bilan yangilangan holatlarda.

### `find_attendance_prisoner(attendance_link, extracted)`

Occurrence ichidan mos prisoner assignment topadi.

Avval:

- `faceid_identifier`

bo'yicha tekshiradi.

Topilmasa:

- `person_name`

bo'yicha fallback qiladi.

## Result yozish servislar

### `process_faceid_event(payload)`

Worker'dagi asosiy funksiya.

Ketma-ketlik:

1. payloadni normalize qiladi
2. event fieldlarni ajratadi
3. `sync_attendance_windows(now=event_time)` chaqiradi
4. duplicate eventni tekshiradi
5. `FaceIDEvent` row yaratadi
6. device health'ni update qiladi
7. active occurrence topadi
8. prisoner assignment topadi
9. `AttendanceRecord.get_or_create()` bilan `present` yozadi
10. `FaceIDEvent.processing_status` ni yakunlaydi

Natija statuslari:

- `accepted`
- `ignored`
- `duplicate`
- `unmatched`

### `create_missed_records_for_finished_session(attendance_time)`

Tugagan occurrence uchun `present` yozilmagan mahkumlarga `missed` yaratadi.

Note ichida duration ham yoziladi.

### `close_finished_sessions(now=None)`

Tugagan occurrence'larni topib, `missed` recordlarni generatsiya qiladi.

### `finalize_attendance_session(attendance_time, force=False)`

Admin action yoki servis ichidan occurrence'ni majburan yakunlash uchun ishlatiladi.

Yakunlangach `missed` yozish ham shu yerda ishlaydi.

## `apps/attendance/dashboard_services.py`

Bu fayl aggregation va dashboard querylar uchun.

Muhim nuqta:

- dashboard query qilishdan oldin kerakli sana uchun occurrence yaratadi
- shu sabab `date` bo'yicha ochilgan sahifada data bo'sh qolib ketmaydi

Asosiy servislar:

- `get_object_level_dashboard()`
- `get_prisoner_level_dashboard()`

Natija generated `AttendanceTime` occurrence'lar ustida hisoblanadi.

## `apps/attendance/tasks.py`

Celery tasklar:

- `generate_daily_attendance_occurrences_task`
- `sync_attendance_windows_task`
- `close_finished_attendance_windows_task`
- `process_faceid_event_task`

## API qatlamining joylashuvi

Dashboard view'lar role bo'yicha ajratilgan:

- `apps/attendance/api/v1/GuinSanoq/`
- `apps/attendance/api/v1/MintaqaSanoq/`
- `apps/attendance/api/v1/ManzilKaloniyaSanoq/`
- `apps/attendance/api/v1/ObjectSanoq/`

Umumiy view bazalari:

- `apps/attendance/api/v1/dashboard_base.py`
- `apps/attendance/api/v1/webhook.py`

## Muhim prinsip

Webhook engil bo'lishi kerak, business logic esa service va worker'da qolishi kerak.

Shu yondashuv:

- request vaqtini qisqartiradi
- queue orqali scale qilishni osonlashtiradi
- recurring slot logikasini markazlashtiradi
- dashboard va ingestion qatlamlarini ajratadi
