# Attendance services

## Asosiy servis fayllari

### `apps/attendance/services.py`

Bu fayl attendance modulining yuragi hisoblanadi. Hozirgi arxitekturadagi barcha asosiy biznes logika shu yerda.

## Request va event parse qilish

### `normalize_payload()`

String JSON kelsa `dict` ga aylantiradi.

### `extract_request_payload()`

Webhook request'dan payloadni quyidagi tartibda oladi:

1. `event_log`
2. `request.data`
3. `request.body`

### `parse_event_time()`

`dateTime` ni timezone-aware `datetime` ga aylantiradi.

### `extract_event_fields()`

Payload ichidan kerakli fieldlarni bitta obyektga yig'adi:

- `event_time`
- `employee_no`
- `serial_no`
- `sub_event_type`
- `current_verify_mode`
- `status_value`
- `ip_address`
- `mac_address`
- `event_device_id`

## Sana va window hisoblash

### `to_local_date()`

Datetime'dan lokal sana ajratadi.

### `build_occurrence_start(slot, target_date)`

Slot va sanadan `started_at` yasaydi.

### `build_occurrence_finish(slot, target_date)`

`started_at + during_time` orqali `finished_at` yasaydi.

### `get_session_display_status(session, now=None)`

`AttendanceObjectRecord` uchun frontendga kerak bo'ladigan holatni beradi:

- `scheduled`
- `active`
- `finished`

## Assignment va session sync

### `sync_attendance_prisoners(attendance_object, target_date=None)`

Object scope'iga mos prisoner'larni shu sana uchun `AttendancePrisoner` jadvaliga sync qiladi.

Qidirish qoidasi:

- `active_prisoner=True`
- `region`, `colony`, `place_object` object scope bilan mos

### `assign_object_prisoners_from_placement()`

Admin action va servislar uchun qulay wrapper. Aslida `sync_attendance_prisoners()` ni ishlatadi.

### `ensure_object_record(attendance_object, time_slot, target_date=None, now=None)`

Bitta object + bitta slot + bitta sana uchun `AttendanceObjectRecord` yaratadi yoki yangilaydi.

Shu yerda:

1. `started_at/finished_at` qayta hisoblanadi
2. status sync qilinadi
3. `total_prisoners` yangilanadi
4. countlar qayta hisoblanadi

### `generate_daily_attendance_occurrences(target_date=None)`

Aktiv object va aktiv slotlarning hammasi uchun `AttendanceObjectRecord` yaratadi.

Ishlatiladigan joylar:

- Celery task
- dashboard service
- event processing
- mobile compare flow

Bu attendance modulini self-healing qiladi. Ya'ni beat bir marta ishlamay qolsa ham, event yoki dashboard kelganda row yaratilib ketadi.

### `sync_attendance_object_occurrences(attendance_object_id, target_date=None)`

Bitta object scope'i uchun session va assignmentlarni sync qiladi.

### `sync_attendance_windows(now=None)`

Kecha, bugun, ertaga uchun kerakli `AttendanceObjectRecord` larni yaratadi va statusini yangilaydi.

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

`employee_no` bazada `Prisoner.face_employee_no` bilan mos tushadimi, shuni tekshiradi.

### `resolve_device(payload)`

Device'ni topadi:

1. `macAddress`
2. `deviceID`
3. `ipAddress + channelID`

### `update_device_health(device, event_time)`

Qurilmaning `last_seen`, `last_event_time`, `is_online` maydonlarini yangilaydi.

### `should_enqueue_payload()`

Webhook shu funksiya orqali tezkor qaror qiladi.

Queue'ga yuborishdan oldin tekshiradi:

- `employee_no` bormi
- bazada mos prisoner bormi
- device aktivmi

## Session va prisoner lookup

### `find_attendance_object_record(device, event_time)`

Device scope va event vaqtiga mos `AttendanceObjectRecord` ni topadi.

Qoidasi:

```text
attendance_object matches device scope
AND date == event day
AND started_at <= event_time <= finished_at
```

### `find_attendance_prisoner(object_record, extracted)`

Session ichidan mos `AttendancePrisoner` ni topadi.

Avval:

- `prisoner__face_employee_no`

bo'yicha qidiradi.

Topilmasa:

- `prisoner__full_name`

bo'yicha fallback qiladi.

## Result yozish servislar

### `sync_object_record_counts(object_record)`

`total_prisoners`, `present_count`, `missed_count` ni qayta hisoblaydi.

### `_set_assignment_status()`

`AttendancePrisoner.status` ni yangilaydi.

### `upsert_present_attendance_record()`

Markaziy helper. FaceID event ham, mobile compare ham shu servis orqali `present` yozadi.

Agar row bo'lmasa:

- yangi `AttendanceRecord(present)` yaratiladi

Agar row allaqachon `missed` bo'lsa:

- `present` ga o'tkaziladi

### `create_missed_records_for_finished_session(object_record)`

Tugagan session uchun `AttendanceRecord` yozilmagan mahkumlarga `missed` yaratadi.

### `close_finished_sessions(now=None)`

Tugagan `AttendanceObjectRecord` larni topib `missed` row'larni generatsiya qiladi.

### `finalize_attendance_session(object_record, force=False)`

Admin action yoki servis ichidan session'ni majburan yakunlash uchun ishlatiladi.

## FaceID event processing

### `process_faceid_event(payload)`

Worker'dagi asosiy funksiya.

Ketma-ketlik:

1. payload normalize qilinadi
2. event fieldlar ajratiladi
3. `FaceIDEvent` raw log yoziladi
4. device health update qilinadi
5. mos `AttendanceObjectRecord` topiladi
6. mos `AttendancePrisoner` topiladi
7. `upsert_present_attendance_record()` orqali `present` yoziladi

Muhim jihat:

- `FaceIDEvent` attendance business statusini saqlamaydi
- business natija `AttendanceRecord` da yuradi

## `apps/attendance/dashboard_services.py`

Bu fayl aggregation va dashboard querylar uchun.

Asosiy servislar:

- `get_object_level_dashboard()`
- `get_prisoner_level_dashboard()`

Object-level natija `AttendanceObjectRecord` ustida hisoblanadi.
Prisoner-level natija `AttendancePrisoner + AttendanceRecord` ustida hisoblanadi.

`get_prisoner_level_dashboard()` hozir faqat:

- `INSPEKTOR`
- `SUPERADMIN`

uchun data qaytaradi.

## `apps/attendance/tasks.py`

Celery tasklar:

- `generate_daily_attendance_occurrences_task`
- `sync_attendance_windows_task`
- `close_finished_attendance_windows_task`
- `process_faceid_event_task`

## `apps/attendance_camera/services.py`

Mobile compare oqimi ham attendance result qatlamiga shu yer orqali ulanadi.

Muhim servislar:

- `build_compare_payload()` — mobil `images` + bazadagi `faceid_photo`/`photo` URL ini bitta solishtirish payloadiga aylantiradi
- `send_compare_request()` — aslida `compare_engine.compare_faces_payload()` ni chaqiradi (ichki yuz solishtirish, tashqi HTTP API emas)
- `find_prisoner_attendance_target()`
- `mark_prisoner_present_via_mobile()`

Frontend rasmlar `https://` / `data:...;base64` (yoki multipart orqali server ichida shu ko‘rinishga o‘giriladi) qabul qilinadi; `compare_engine` har bir manba uchun rasmni yuklab yoki dekodlab oladi.

Bu flow ham yakunda `upsert_present_attendance_record()` ni chaqiradi.

## Muhim prinsip

Webhook engil bo'lishi kerak, business logic esa service va worker'da qolishi kerak.

Shu yondashuv:

- request vaqtini qisqartiradi
- queue orqali scale qilishni osonlashtiradi
- object/session/result qatlamlarini ajratadi
- FaceID va mobile compare oqimini yagona result servisiga birlashtiradi
