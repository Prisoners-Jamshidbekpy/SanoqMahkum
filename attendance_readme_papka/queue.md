# Queue va async oqim

## Nega queue kerak

Attendance moduli FaceID eventlarni synchronous request ichida to'liq ishlamaydi.

Sabab:

- ko'p device parallel event yuboradi
- session topish, prisoner sync va result yozish nisbatan og'irroq ish
- webhook tez javob qaytarishi kerak

Shuning uchun attendance oqimi Celery bilan bo'lingan.

## Umumiy oqim

### 1. Webhook

`FaceIDEventWebhookAPIView`

Bu qatlam faqat:

- payloadni parse qiladi
- minimal gate tekshiruvlarini qiladi
- `process_faceid_event_task.delay(payload)` chaqiradi

### 2. Broker

Payload queue orqali worker'ga ketadi.

### 3. Worker

`process_faceid_event()`

Bu yerda asosiy business logic bajariladi:

1. event fieldlari ajratiladi
2. `FaceIDEvent` raw log yoziladi
3. device topiladi
4. device scope'iga mos `AttendanceObjectRecord` topiladi
5. `AttendancePrisoner` topiladi
6. kerak bo'lsa `AttendanceRecord(present)` yoziladi

### 4. Scheduled tasklar

Attendance modulida 3 ta service-task bor:

- `generate_daily_attendance_occurrences_task`
- `sync_attendance_windows_task`
- `close_finished_attendance_windows_task`

## Har bir task vazifasi

### `generate_daily_attendance_occurrences_task`

Aktiv `AttendanceObject` va `AttendenceTimeSlot` lardan `AttendanceObjectRecord` yaratadi.

Natijada:

- bugungi kun uchun session row paydo bo'ladi
- shu sana uchun `AttendancePrisoner` lar sync bo'ladi
- summary countlar yangilanadi

### `sync_attendance_windows_task`

Session statuslarini sinxronlaydi:

- `scheduled`
- `active`
- `finished`

Bu task shu bilan birga kecha, bugun va ertaga uchun kerakli row'lar mavjudligini ham ta'minlaydi.

### `close_finished_attendance_windows_task`

Tugagan session'lar uchun `missed` record yozadi.

Ya'ni:

- kim `present` bo'lib ulgurmadi
- shu prisoner uchun `AttendanceRecord(status="missed")` yaratiladi

## Tavsiya etilgan beat ishlatish

- `generate_daily_attendance_occurrences_task`: kun boshida yoki har 1 daqiqada
- `sync_attendance_windows_task`: har 1 daqiqada
- `close_finished_attendance_windows_task`: har 1 daqiqada

Amalda worker va dashboard ichida ham session yaratish borligi sabab, tizim task kechiksa ham o'zini tiklay oladi.

## Muhim qoida

Server barcha eventlarni queue'ga tashlamaydi.

Hozirgi gate bo'yicha:

- `employee_no` bo'lishi kerak
- bazada mos `Prisoner.face_employee_no` bo'lishi kerak
- aktiv device bo'lishi kerak

Shu yondashuv broker va worker yukini kamaytiradi.

## Hozirgi session modeli queue'ga qanday ta'sir qildi

Oldin queue generated `AttendanceTime` occurrence bilan ishlardi.
Hozir esa:

1. avval kerakli kun uchun `AttendanceObjectRecord` borligini ta'minlaydi
2. keyin shu session ichidan prisoner'ni match qiladi
3. natijani `AttendanceRecord` ga yozadi

Demak queue endi quyidagi uch qatlamni boshqaradi:

```text
raw event -> session lookup -> final result
```

## Nima uchun bu yaxshi yondashuv

- webhook engil qoladi
- queue ichida retry qilish oson
- eventlar yo'qolmaydi
- raw audit (`FaceIDEvent`) va business result (`AttendanceRecord`) ajraladi
- dashboard querylari worker logikasidan mustaqil ishlaydi
