# Attendance API

Bu hujjat `attendance` app ichidagi API endpointlar daily-slot arxitekturasi bilan qanday ishlashini tushuntiradi.

Base prefix:

```text
/api/v1/attendance/
```

Dashboard endpointlari JWT bilan himoyalangan:

```http
Authorization: Bearer <access_token>
```

Webhook esa device yuborishi uchun ochiq:

```text
POST /api/v1/attendance/faceid/events/
```

## 1. FaceID webhook

### Endpoint

```text
POST /api/v1/attendance/faceid/events/
```

### Vazifasi

Webhook eventni qabul qiladi, yengil tekshiruvdan o'tkazadi va faqat attendance uchun mos event bo'lsa Celery worker'ga yuboradi.

Webhook o'zi `AttendanceRecord` yozmaydi. U faqat:

1. payloadni parse qiladi
2. eventni saralaydi
3. mos bo'lsa queue'ga yuboradi
4. darhol `200 OK` qaytaradi

### Qabul qilinadigan content-type

- `application/json`
- `multipart/form-data`
- oddiy form body

### Payload qanday o'qiladi

Tartib:

1. `request.data["event_log"]`
2. `request.data`
3. `request.body`

### Queue'ga tushish shartlari

Webhook har bir eventni queue'ga tashlamaydi. Quyidagilar talab qilinadi:

1. `eventType == "AccessControllerEvent"`
2. `eventState == "active"` yoki bo'sh
3. `majorEventType == 5`
4. `subEventType in {75, 76}`
5. verify mode ichida `face` bor yoki `subEventType` face success ekanini bildiradi
6. `statusValue` muvaffaqiyatli (`0` yoki `null`)
7. `employeeNoString` yoki `employeeNo` mavjud
8. shu qiymat bazadagi `Prisoner.face_employee_no` bilan mos
9. device topiladi va `is_active=True`

### Minimal request misol

```json
{
  "ipAddress": "192.168.1.64",
  "channelID": 1,
  "dateTime": "2026-04-25T02:10:00+05:00",
  "eventType": "AccessControllerEvent",
  "eventState": "active",
  "AccessControllerEvent": {
    "majorEventType": 5,
    "subEventType": 76,
    "serialNo": 991122,
    "verifyNo": 1,
    "employeeNoString": "P-100",
    "name": "ALI VALIYEV",
    "currentVerifyMode": "faceOrFpOrCardOrPw",
    "statusValue": 0,
    "attendanceStatus": "normal"
  }
}
```

### Queue bo'lsa response

```json
{
  "detail": "OK",
  "queued": true,
  "task_id": "7d9fc4a0-1f75-4a7e-9b9f-b7d4c302d8ab",
  "employee_no": "P-100"
}
```

### Skip bo'lsa response

```json
{
  "detail": "SKIPPED",
  "queued": false,
  "reason": "Bazadagi mahkumning face_employee_no maydoni bilan mos kelmadi.",
  "employee_no": "UNKNOWN"
}
```

### Worker ichida keyin nima bo'ladi

Worker `process_faceid_event()` ichida:

1. `event_time` bo'yicha kerakli kun occurrence'lari yaratiladi
2. device topiladi
3. shu device objecti uchun mos `AttendanceTime` occurrence topiladi
4. shu occurrence ichidagi prisoner assignment topiladi
5. `FaceIDEvent` saqlanadi
6. kerak bo'lsa `AttendanceRecord(status="present")` yoziladi

Muhim: hozir event window `30 daqiqa`.

Masalan `02:00` slot bo'lsa:

- `02:00 <= event_time < 02:30` bo'lsa qabul qilinadi
- `02:30` dan keyingi event shu occurrence'ga tushmaydi

## 2. Dashboard endpointlari

Hamma dashboard endpointlar `GET` va JWT auth bilan ishlaydi.

Ikki guruh bor:

1. object-level
2. prisoner-level

Role bo'yicha endpointlar:

- `GET /api/v1/attendance/guin/dashboard/object-level/`
- `GET /api/v1/attendance/mintaqa/dashboard/object-level/`
- `GET /api/v1/attendance/manzil-koloniya/dashboard/object-level/`
- `GET /api/v1/attendance/object/dashboard/object-level/`
- `GET /api/v1/attendance/guin/dashboard/prisoner-level/`
- `GET /api/v1/attendance/mintaqa/dashboard/prisoner-level/`
- `GET /api/v1/attendance/manzil-koloniya/dashboard/prisoner-level/`
- `GET /api/v1/attendance/object/dashboard/prisoner-level/`

### Role scope

- `GUIN`, `SUPERADMIN`: hamma data
- `MINTAQA`, `MINTAQA_ADMIN`: faqat o'z regioni
- `MANZIL_KOLONIYA`, `KALONIYA_ADMIN`: faqat o'z colony'si
- `INSPEKTOR`: faqat o'z objecti

### Query parameterlar

Object-level:

- `lang`
- `attendance_time`
- `date`
- `region`
- `colony`
- `object`
- `session_status`
- `time_type`

Prisoner-level qo'shimcha:

- `result_status = present | pending | missed`

### Muhim semantika

Dashboard endi recurring slotning o'zini emas, generated `AttendanceTime` occurrence'larni ko'rsatadi.

Demak:

- `date=2026-04-25` berilsa shu kunga tegishli occurrence'lar olinadi
- `attendance_time=id` berilsa aniq occurrence ochiladi
- response'da `starts_at/ends_at` full datetime qaytadi

### Object-level response nimani bildiradi

Har bir row:

- bitta generated `AttendanceTime`
- bitta `AttendanceObject`

kombinatsiyasidir.

U yerda:

- `total_prisoners`: shu occurrence uchun biriktirilgan mahkumlar
- `present_count`: success event bilan belgilanganlar
- `pending_count`: window hali yopilmagan bo'lsa hali record yo'qlar
- `missed_count`: window yopilib, kelmaganlar

### Prisoner-level response nimani bildiradi

Har bir row:

- bitta generated `AttendanceTime`
- bitta `AttendancePrisoner`

uchun holatni ko'rsatadi.

`result_status`:

- `present` - `AttendanceRecord` yozilgan
- `pending` - occurrence hali tugamagan va record yo'q
- `missed` - occurrence tugagan va record yo'q yoki missed qilib yopilgan

## 3. API’dan to'g'ri foydalanish tartibi

### 1-qadam. Bazaviy konfiguratsiya

Quyidagilar oldindan yaratilgan bo'lishi kerak:

1. `AttendanceObject`
2. shu objectga tegishli `AttendanceDailySlot`
3. shu object uchun `AttendancePrisoner`
4. shu object hududidagi `FaceIDDevice`

### 2-qadam. Device webhook'ga uradi

Device callback URL:

```text
/api/v1/attendance/faceid/events/
```

### 3-qadam. Tizim occurrence yaratadi

Worker yoki sync service shu kun uchun yetishmayotgan `AttendanceTime` row'larni slotlardan avtomatik yaratadi.

### 4-qadam. Event occurrence ichiga tushadi

Tizim:

- device scope
- `event_time`
- generated window

bo'yicha mos occurrence'ni topadi.

### 5-qadam. Dashboard orqali kuzatiladi

- object-level: umumiy progress
- prisoner-level: kim keldi, kim pending, kim missed

## 4. Xatoliklar va real holatlar

### `queued=false` asosiy sabablari

- event face success emas
- `employee_no` yo'q
- bazada `face_employee_no` topilmadi
- device topilmadi
- device nofaol

### Queue'ga tushib ham attendance yozilmasligi mumkin

- event mos occurrence oynasiga tushmadi
- prisoner assignment topilmadi
- shu prisoner shu occurrence ichida oldinroq belgilangan

Bu holatlarda `FaceIDEvent` audit sifatida saqlanadi, lekin `AttendanceRecord` har doim ham yaratilmaydi.

## 5. Papka tuzilmasi

```text
apps/attendance/api/v1/
├── GuinSanoq/
├── MintaqaSanoq/
├── ManzilKaloniyaSanoq/
├── ObjectSanoq/
├── dashboard_base.py
└── webhook.py
```
