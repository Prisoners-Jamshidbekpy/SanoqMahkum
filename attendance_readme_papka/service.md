# Attendance services

## Asosiy servis fayllari

### `apps/attendance/services.py`
Bu fayl event ingestion va worker processing uchun javobgar.

Asosiy funksiyalar:

- `extract_request_payload()`
  Hikvision `multipart/form-data` yoki JSON body dan payloadni ajratadi.

- `is_successful_face_event()`
  Faqat muvaffaqiyatli face eventlarni saralaydi.

- `should_enqueue_payload()`
  Queue'ga tushishdan oldin yengil filter:
  - successful face eventmi
  - `employeeNo` bormi
  - bazada shu `faceid_identifier` bormi
  - device faolmi

- `process_faceid_event()`
  Worker ichida ishlaydi:
  - device resolve qiladi
  - aktiv 1 soatlik attendance oynasini topadi
  - assignment topadi
  - `AttendanceRecord` yaratadi

- `close_finished_sessions()`
  Tugagan sessiyalar uchun o'tmaganlarni `missed` qilib yozadi.

### `apps/attendance/dashboard_services.py`
Bu fayl dashboard statistik querylari uchun yozilgan.

Asosiy funksiyalar:

- `get_object_level_dashboard()`
  Object kesimidagi statistikani qaytaradi:
  - jami biriktirilgan
  - present
  - pending
  - missed
  - progress foizi

- `get_prisoner_level_dashboard()`
  Prisoner kesimidagi natijani qaytaradi:
  - present
  - pending
  - missed

### `apps/attendance/tasks.py`
Celery tasklar shu yerda turadi:

- `process_faceid_event_task`
- `sync_attendance_windows_task`
- `close_finished_attendance_windows_task`

## API qatlamining joylashuvi
Dashboard API rollar kesimida alohida papkalarga ajratilgan:

- `apps/attendance/api/v1/GuinSanoq/`
- `apps/attendance/api/v1/MintaqaSanoq/`
- `apps/attendance/api/v1/ManzilKaloniyaSanoq/`
- `apps/attendance/api/v1/ObjectSanoq/`

Umumiy logika:
- `apps/attendance/api/v1/dashboard_base.py`
- `apps/attendance/api/v1/webhook.py`

## Muhim prinsip
Webhook view og'ir ish qilmaydi.
Og'ir ish workerga tashlanadi.

Bu:
- server RAM yukini kamaytiradi
- request response vaqtini qisqartiradi
- dashboardni tezroq yangilashga yordam beradi
