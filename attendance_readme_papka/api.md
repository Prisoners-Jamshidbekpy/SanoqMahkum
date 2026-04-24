# Attendance API

Bu hujjat `attendance` app ichidan chiqayotgan barcha API endpointlarni tushuntiradi:

- kim kira oladi
- request qanday yuboriladi
- query/body maydonlari nimani anglatadi
- response ichida nimalar keladi
- amalda qanday ishlatiladi
- async ishlash qayerda bor

Base prefix:

```text
/api/v1/attendance/
```

Dashboard endpointlari JWT bilan himoyalangan. Header formati:

```http
Authorization: Bearer <access_token>
```

`faceid/events/` webhook esa qurilma yuborishi uchun `AllowAny` qilingan.

## 1. FaceID Webhook

### Endpoint

```text
POST /api/v1/attendance/faceid/events/
```

### Kim kira oladi

- Hikvision/FaceID qurilma
- tashqi integratsiya serveri
- test paytida Postman yoki backend script

Auth talab qilinmaydi.

### Maqsadi

FaceID qurilmadan kelgan eventni qabul qiladi, payloadni tekshiradi va agar event attendance uchun mos bo'lsa Celery queue'ga yuboradi.

Bu endpoint attendance resultni o'zi to'liq yozib bo'lguncha kutmaydi. U faqat:

1. payloadni parse qiladi
2. kerakli eventmi yoki yo'qmi tekshiradi
3. mos bo'lsa `process_faceid_event_task.delay(payload)` bilan worker'ga tashlaydi
4. darhol `200 OK` qaytaradi

### Qanday content-type yuborilishi mumkin

Kod `MultiPartParser`, `FormParser`, `JSONParser` ishlatadi. Demak amalda 3 xil ko'rinish ishlaydi:

1. `application/json`
2. `multipart/form-data`
3. oddiy form data

### Request body qanday parse qilinadi

Kod birinchi navbatda `request.data["event_log"]` ni qidiradi.

Agar shu maydon bo'lsa:

- u string JSON bo'lishi mumkin
- yoki tayyor obyekt bo'lishi mumkin

Agar `event_log` bo'lmasa, `request.data` to'g'ridan to'g'ri payload deb olinadi.

Agar bu ham bo'lmasa, `request.body` JSON sifatida o'qiladi.

### Attendance uchun event qanday saralanadi

Webhook hamma eventni queue'ga tashlamaydi. Faqat quyidagi shartlar bajarilsa enqueue qiladi:

1. `eventType == "AccessControllerEvent"`
2. `eventState == "active"` yoki bo'sh
3. `majorEventType == 5` bo'lishi kerak
4. `subEventType` success face eventlardan biri bo'lishi kerak: `75` yoki `76`
5. `currentVerifyMode` ichida `face` bo'lishi kerak yoki `subEventType` orqali face success aniqlanishi kerak
6. `statusValue` muvaffaqiyatli bo'lishi kerak (`0` yoki `null`)
7. `employeeNo` yoki `employeeNoString` bo'lishi kerak
8. shu `employee_no` bazadagi `AttendancePrisoner.faceid_identifier` bilan mos tushishi kerak
9. event yuborgan `FaceIDDevice` topilishi va `is_active=True` bo'lishi kerak

### Minimal JSON request misol

```json
{
  "ipAddress": "192.168.1.64",
  "channelID": 1,
  "dateTime": "2026-04-23T22:12:10+05:00",
  "eventType": "AccessControllerEvent",
  "eventState": "active",
  "AccessControllerEvent": {
    "majorEventType": 5,
    "subEventType": 75,
    "serialNo": 991122,
    "verifyNo": 1,
    "employeeNoString": "P-100",
    "name": "ALI VALIYEV",
    "currentVerifyMode": "face",
    "statusValue": 0,
    "attendanceStatus": "normal"
  }
}
```

### Multipart request misol

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/attendance/faceid/events/" \
  -F 'event_log={
    "ipAddress":"192.168.1.64",
    "channelID":1,
    "dateTime":"2026-04-23T22:12:10+05:00",
    "eventType":"AccessControllerEvent",
    "eventState":"active",
    "AccessControllerEvent":{
      "majorEventType":5,
      "subEventType":75,
      "serialNo":991122,
      "verifyNo":1,
      "employeeNoString":"P-100",
      "name":"ALI VALIYEV",
      "currentVerifyMode":"face",
      "statusValue":0
    }
  };type=application/json'
```

### Success response

```json
{
  "detail": "OK",
  "queued": true,
  "task_id": "7d9fc4a0-1f75-4a7e-9b9f-b7d4c302d8ab",
  "employee_no": "P-100"
}
```

### Skip response

```json
{
  "detail": "SKIPPED",
  "queued": false,
  "reason": "Bazadagi faceid_identifier bilan mos kelmadi.",
  "employee_no": "UNKNOWN"
}
```

### Response fieldlar ma'nosi

- `detail`: umumiy natija (`OK` yoki `SKIPPED`)
- `queued`: event Celery queue'ga tushdimi
- `task_id`: faqat enqueue bo'lsa qaytadi
- `employee_no`: event ichidan olingan shaxs identifikatori
- `reason`: nega skip bo'lganini tushuntiradi

### Webhook qabul qilgandan keyin nima bo'ladi

Celery worker ichida `process_faceid_event_task(payload)` ishga tushadi. U:

1. device ni topadi
2. shu device uchun faol 1 soatlik `AttendanceTime` oynasini topadi
3. prisoner assignment ni topadi
4. `FaceIDEvent` yaratadi
5. kerak bo'lsa `AttendanceRecord(status="present")` yozadi

Agar oynadan tashqarida bo'lsa yoki prisoner topilmasa, event audit sifatida saqlanadi, lekin attendance result yozilmaydi.

## 2. Dashboard API'lar

Barcha dashboard endpointlar `GET` va JWT auth bilan ishlaydi.

Ular 2 guruhga bo'linadi:

1. object-level dashboard
2. prisoner-level dashboard

Bir xil data turli rolga mos ko'rinishda alohida endpointlarga bo'lingan.

## 2.1 Object-level Dashboard

### Endpointlar

- `GET /api/v1/attendance/guin/dashboard/object-level/`
- `GET /api/v1/attendance/mintaqa/dashboard/object-level/`
- `GET /api/v1/attendance/manzil-koloniya/dashboard/object-level/`
- `GET /api/v1/attendance/object/dashboard/object-level/`

### Kim kira oladi

- `guin/dashboard/object-level/`:
  `GUIN`, `SUPERADMIN`
- `mintaqa/dashboard/object-level/`:
  `MINTAQA`, `MINTAQA_ADMIN` va `user.region_id` bo'lishi shart
- `manzil-koloniya/dashboard/object-level/`:
  `MANZIL_KOLONIYA`, `KALONIYA_ADMIN` va `user.colony_id` bo'lishi shart
- `object/dashboard/object-level/`:
  faqat `INSPEKTOR` va `user.object_id` bo'lishi shart

### Role scope qanday ishlaydi

Hamma endpointlar bir xil service'ni chaqiradi, farq faqat permission va role scope'da:

- `GUIN`, `SUPERADMIN`: hamma region/colony/objectni ko'radi
- `MINTAQA`, `MINTAQA_ADMIN`: faqat o'z regioni
- `MANZIL_KOLONIYA`, `KALONIYA_ADMIN`: faqat o'z colony'si, agar `object_id` bo'lsa undan ham torayadi
- `INSPEKTOR`: faqat o'z objecti

### Query parameterlar

- `lang`: `uz`, `ru`, `uz-cyrl`
- `attendance_time`: aniq `AttendanceTime.id`
- `date`: `YYYY-MM-DD`
- `region`: region id
- `colony`: colony id
- `object`: object id
- `session_status`: `scheduled | active | finished | canceled`
- `time_type`: `day | night`

### Filtrlash qoidasi

- agar `attendance_time` berilsa, aynan shu sessiya olinadi
- agar `date` berilsa, `starts_at__date` bo'yicha filter bo'ladi
- agar `date` ham, `attendance_time` ham berilmasa, default bugungi sana olinadi

### Request misol

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/attendance/guin/dashboard/object-level/?date=2026-04-23&time_type=day&lang=ru" \
  -H "Authorization: Bearer <access_token>"
```

### Response misol

```json
{
  "count": 2,
  "items": [
    {
      "attendance_time_id": 14,
      "attendance_time": {
        "id": 14,
        "starts_at": "2026-04-23T20:00:00+05:00",
        "ends_at": "2026-04-23T21:00:00+05:00",
        "status": "active",
        "time_type": "night"
      },
      "region": {
        "id": 1,
        "name": "Toshkent"
      },
      "colony": {
        "id": 4,
        "name": "Koloniya 4"
      },
      "object": {
        "id": 12,
        "name": "1-korpus"
      },
      "attendance_object_id": 9,
      "total_prisoners": 120,
      "present_count": 92,
      "pending_count": 28,
      "missed_count": 0,
      "progress_percentage": 76.67
    }
  ]
}
```

### Response fieldlar ma'nosi

- `count`: nechta object-session kombinatsiya qaytdi
- `attendance_time_id`: session id
- `attendance_time`: session haqida qisqa info
  - `starts_at`, `ends_at`: oyna vaqti
  - `status`: session holati
  - `time_type`: kunduzgi yoki tungi attendance
- `region`, `colony`, `object`: scope obyektlari
- `attendance_object_id`: internal attendance object bog'lanish id
- `total_prisoners`: shu object va shu session uchun biriktirilgan mahkumlar soni
- `present_count`: allaqachon face event bilan kirganlar
- `pending_count`: session hali ochiq bo'lsa, hali kelmaganlar
- `missed_count`: session tugab bo'lgach kelmaganlar
- `progress_percentage`: `present_count / total_prisoners * 100`

## 2.2 Prisoner-level Dashboard

### Endpointlar

- `GET /api/v1/attendance/guin/dashboard/prisoner-level/`
- `GET /api/v1/attendance/mintaqa/dashboard/prisoner-level/`
- `GET /api/v1/attendance/manzil-koloniya/dashboard/prisoner-level/`
- `GET /api/v1/attendance/object/dashboard/prisoner-level/`

### Kim kira oladi

Role qoidalari object-level bilan bir xil.

### Query parameterlar

Object-level'dagi barcha parametrlarga qo'shimcha:

- `result_status`: `present | pending | missed`

### Request misol

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/attendance/object/dashboard/prisoner-level/?attendance_time=14&result_status=pending&lang=uz" \
  -H "Authorization: Bearer <access_token>"
```

### Response misol

```json
{
  "count": 2,
  "items": [
    {
      "attendance_time_id": 14,
      "attendance_time": {
        "id": 14,
        "starts_at": "2026-04-23T20:00:00+05:00",
        "ends_at": "2026-04-23T21:00:00+05:00",
        "status": "active",
        "time_type": "night"
      },
      "region": {
        "id": 1,
        "name": "Toshkent"
      },
      "colony": {
        "id": 4,
        "name": "Koloniya 4"
      },
      "object": {
        "id": 12,
        "name": "1-korpus"
      },
      "prisoner": {
        "id": 133,
        "full_name": "ALI VALIYEV",
        "faceid_identifier": "P-100"
      },
      "result_status": "pending",
      "recorded_at": null
    }
  ]
}
```

### Response fieldlar ma'nosi

- `prisoner.id`: prisoner id
- `prisoner.full_name`: prisoner F.I.Sh.
- `prisoner.faceid_identifier`: qurilmadan keladigan `employeeNo` bilan bog'lovchi qiymat
- `result_status`:
  - `present`: successful face event bo'yicha attendance yozilgan
  - `pending`: session hali tugamagan, hali record yo'q
  - `missed`: session tugagan, record yo'q yoki missed qilib yopilgan
- `recorded_at`: attendance real yozilgan vaqt; `pending` bo'lsa `null`

## 3. Qanday foydalaniladi

### 1-qadam. Device sozlanadi

Device callback URL:

```text
POST /api/v1/attendance/faceid/events/
```

Muhim: agar device hali eski `/hickvision/events/` yo'lga urayotgan bo'lsa, attendance tizimiga tushmaydi.

### 2-qadam. Bazada mapping tayyor bo'ladi

Quyidagilar oldindan yaratilgan bo'lishi kerak:

1. `FaceIDDevice`
2. `AttendanceTime`
3. `AttendanceObject`
4. `AttendancePrisoner`
5. `AttendanceTimeObject`
6. `AttendanceTimePrisoner`

Eng muhim mapping:

```text
AttendancePrisoner.faceid_identifier == event.AccessControllerEvent.employeeNoString
```

### 3-qadam. Session ochiladi

`AttendanceTime.starts_at` dan boshlab 1 soat davomida event qabul qilinadi. Oyna yopilgandan keyin yangi face eventlar attendance resultga kiritilmaydi.

### 4-qadam. Dashboard orqali monitoring qilinadi

- object-level: umumiy statistika
- prisoner-level: har bir mahkum statusi

## 4. Async ishlash qayerda bor

Bu kodda `async def` yo'q. Lekin tizim baribir async ishlaydi, chunki asynchronous execution `Celery task queue` orqali qilingan.

### Sync va async farqi

- `async def`: Python coroutine usuli
- `Celery task`: alohida process/worker orqali background execution

Bu loyihada ikkinchi usul ishlatilgan.

### Qayerda async bor

`apps/attendance/api/v1/webhook.py`:

```python
task = process_faceid_event_task.delay(payload)
```

Mana shu `.delay(...)` eventni Celery broker'ga yuboradi.

`apps/attendance/tasks.py` ichida worker bajaradigan tasklar bor:

- `process_faceid_event_task(payload)`
- `sync_attendance_windows_task()`
- `close_finished_attendance_windows_task()`

### Nima uchun `async def` yozilmagan

Bu yerda I/O await qilishdan ko'ra background worker arxitekturasi to'g'riroq:

1. webhook javobni tez qaytaradi
2. og'ir logic web processni band qilmaydi
3. ko'p device eventi kelganda queue orqali scale qilish oson
4. retry, monitoring, separate worker ishlatish mumkin

Shuning uchun bu loyihada `async/await` emas, `Celery-based asynchronous processing` ishlatilgan.

## 5. Xatolik va real holatlar

### `queued=false` bo'ladigan asosiy sabablar

- event face success emas
- `employee_no` yo'q
- bazada `faceid_identifier` topilmadi
- `FaceIDDevice` topilmadi
- device nofaol

### Event queue'ga tushib ham attendance yozilmasligi mumkin

Bu holatlarda:

- event faol 1 soatlik oynaga tushmadi
- prisoner assignment topilmadi
- shu prisoner shu oynada oldinroq allaqachon belgilangan

Bu vaziyatlarda `FaceIDEvent` audit izi saqlanadi, lekin `AttendanceRecord` har doim ham yaratilmaydi.

## 6. Papka tuzilmasi

```text
apps/attendance/api/v1/
├── GuinSanoq/
├── MintaqaSanoq/
├── ManzilKaloniyaSanoq/
├── ObjectSanoq/
├── dashboard_base.py
└── webhook.py
```
