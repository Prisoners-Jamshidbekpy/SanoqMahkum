# Queue va async oqim

## Nega queue kerak

Attendance moduli FaceID eventlarni synchronous request ichida to'liq ishlamaydi.

Sabab:

- ko'p device parallel event yuboradi
- occurrence generate qilish, assignment topish va record yozish og'irroq ish
- webhook tez javob qaytarishi kerak

Shuning uchun attendance oqimi Celery bilan bo'lingan.

## Umumiy oqim

### 1. Webhook

`FaceIDEventWebhookAPIView`

Bu qatlam faqat:

- payloadni parse qiladi
- event attendance uchun mosmi tekshiradi
- `process_faceid_event_task.delay(payload)` chaqiradi

### 2. Broker

Payload queue orqali worker'ga ketadi.

### 3. Worker

`process_faceid_event()`

Bu yerda asosiy business logic bajariladi:

1. event vaqtini parse qiladi
2. shu kun uchun occurrence'larni generatsiya qiladi
3. device topadi
4. device objectiga tegishli active occurrence topadi
5. prisoner assignment topadi
6. `FaceIDEvent` va kerak bo'lsa `AttendanceRecord` yaratadi

### 4. Scheduled tasklar

Attendance modulida 3 ta service-task bor:

- `generate_daily_attendance_occurrences_task`
- `sync_attendance_windows_task`
- `close_finished_attendance_windows_task`

## Har bir task vazifasi

### `generate_daily_attendance_occurrences_task`

`AttendanceDailySlot` lardan `AttendanceTime` occurrence yaratadi.

Natijada:

- bugungi kun uchun session row paydo bo'ladi
- `AttendanceTimeObject` yaratiladi
- `AttendanceTimePrisoner` sync qilinadi

### `sync_attendance_windows_task`

Generated occurrence'larning statusini sinxronlaydi:

- `scheduled`
- `active`
- `finished`

Bu task shu bilan birga bugungi occurrence'lar mavjudligini ham ta'minlaydi.

### `close_finished_attendance_windows_task`

Tugagan occurrence'lar uchun `missed` record yozadi.

Ya'ni:

- kim `present` bo'lib ulgurmadi
- shu prisoner uchun `AttendanceRecord(status="missed")` yaratiladi

## Tavsiya etilgan beat ishlatish

- `generate_daily_attendance_occurrences_task`: har 1 daqiqada yoki kun boshida
- `sync_attendance_windows_task`: har 1 daqiqada
- `close_finished_attendance_windows_task`: har 1 daqiqada

Amalda `sync` va worker ichida occurrence yaratish borligi sabab, tizim task kechiksa ham o'zini tiklay oladi.

## Muhim qoida

Server barcha eventlarni queue'ga tashlamaydi.

Faqat:

- successful face event
- bazada mavjud `faceid_identifier`
- aktiv device

bo'lsa queue'ga tushadi.

Bu broker va worker yukini ancha kamaytiradi.

## Daily-slot model queue'ga qanday ta'sir qildi

Oldin queue active session qidirardi.
Hozir esa:

1. avval kerakli kun occurrence'larini yaratadi
2. keyin o'sha occurrence ichidan match qiladi

Demak queue faqat raw event process qilmaydi, balki recurring slotni real kunlik window'ga aylantirishni ham boshqaradi.

## Nima uchun bu yaxshi yondashuv

- webhook engil qoladi
- queue ichida retry qilish oson
- eventlar yo'qolmaydi
- recurring slot va history bir-biridan ajraladi
- dashboard querylari worker logikasidan mustaqil ishlaydi
