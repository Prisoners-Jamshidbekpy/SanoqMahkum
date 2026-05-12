# Attendance API

Bu hujjat `attendance` app ichidagi API endpointlar hozirgi `AttendanceObjectRecord` arxitekturasi bilan qanday ishlashini tushuntiradi.

Base prefix:

```text
/api/v1/attendance/
```

Amalda loyiha locale prefix bilan ham ishlaydi, masalan:

```text
/uz/api/v1/attendance/
```

Dashboard endpointlari JWT bilan himoyalangan:

```http
Authorization: Bearer <access_token>
```

Webhook esa qurilma yuborishi uchun ochiq:

```text
POST /api/v1/attendance/faceid/events/
```

## 1. FaceID webhook

### Endpoint

```text
POST /api/v1/attendance/faceid/events/
```

### Vazifasi

Webhook eventni qabul qiladi, yengil tekshiruvdan o'tkazadi va mos bo'lsa Celery worker'ga yuboradi.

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

Hozirgi kod bo'yicha quyidagilar tekshiriladi:

1. `employeeNoString` yoki `employeeNo` mavjud bo'lishi kerak
2. bu qiymat bazadagi `Prisoner.face_employee_no` bilan mos bo'lishi kerak
3. `FaceIDDevice` topilishi kerak
4. device `is_active=True` bo'lishi kerak

`is_successful_face_event()` helper mavjud, lekin webhook gate hozir minimal va tez ishlash uchun asosiy identifikatsiya tekshiruvlarini qiladi.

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

Bu response nimani anglatadi:

- `detail`: webhook eventni qabul qilganini bildiradi
- `queued`: `true` bo'lsa payload worker'ga yuborilgan
- `task_id`: Celery task identifikatori
- `employee_no`: event ichidan olingan prisoner identifikatori

### Skip bo'lsa response

```json
{
  "detail": "SKIPPED",
  "queued": false,
  "reason": "Bazadagi mahkumning face_employee_no maydoni bilan mos kelmadi.",
  "employee_no": "UNKNOWN"
}
```

Bu response nimani anglatadi:

- `detail`: event queue'ga yuborilmagan
- `queued`: har doim `false`
- `reason`: nima uchun skip bo'lganining qisqa sababi
- `employee_no`: payload ichidan topilgan employee no, bo'lmasa `null` yoki noma'lum qiymat

### Worker ichida keyin nima bo'ladi

`process_faceid_event()` ichida:

1. `FaceIDEvent` ga raw payload yoziladi
2. device topiladi va health update qilinadi
3. mos `AttendanceObjectRecord` topiladi
4. shu sessiya ichidagi `AttendancePrisoner` topiladi
5. `AttendanceRecord(status="present")` yoziladi yoki `missed -> present` yangilanadi

Muhim:

- `FaceIDEvent` audit log
- attendance natija `AttendanceRecord` da yuradi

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

Muhim istisno:

- prisoner-level data hozir servis darajasida faqat `INSPEKTOR` va `SUPERADMIN` ga qaytariladi

### Query parameterlar

Object-level:

- `lang`
- `attendance_time` - aslida `AttendanceObjectRecord.id`
- `date`
- `region`
- `colony`
- `object`
- `session_status`
- `time_type`

Prisoner-level qo'shimcha:

- `result_status = present | pending | missed`

### Object-level response nimani bildiradi

Har bir row:

- bitta `AttendanceObjectRecord`

degani.

U yerda:

- `date`
- `time_range`
- `display_status`
- `status_label`
- `total_prisoners`
- `present_count`
- `pending_count`
- `missed_count`
- `progress_text`

bor.

### Object-level JSON misol

Quyidagi endpointlarning hammasi bir xil shape qaytaradi:

- `GET /api/v1/attendance/guin/dashboard/object-level/`
- `GET /api/v1/attendance/mintaqa/dashboard/object-level/`
- `GET /api/v1/attendance/manzil-koloniya/dashboard/object-level/`
- `GET /api/v1/attendance/object/dashboard/object-level/`

```json
{
  "count": 1,
  "summary": {
    "active_sessions_count": 1,
    "finished_sessions_count": 0
  },
  "items": [
    {
      "attendance_time_id": 42,
      "attendance_time": {
        "id": 42,
        "starts_at": "2026-04-24T08:00:00+05:00",
        "ends_at": "2026-04-24T20:00:00+05:00",
        "status": "active",
        "time_type": "day"
      },
      "display_status": "active",
      "status_label": "Faol",
      "date": "2026-04-24",
      "time_range": "08:00-20:00",
      "region": {
        "id": 1,
        "name": "Toshkent viloyati",
        "unique_id": 101,
        "guin": "26"
      },
      "colony": {
        "id": 2,
        "name": "Namuna koloniyasi",
        "unique_id": 202,
        "region_id": 1,
        "province_id": 3
      },
      "object": {
        "id": 5,
        "name": "Ishlab chiqarish sexi",
        "unique_id": 305,
        "region_id": 1,
        "province_id": 3,
        "colony_id": 2,
        "capacity": 200,
        "object_type": {
          "id": 9,
          "name": "Ish sexi",
          "unique_id": null
        }
      },
      "region_name": "Toshkent viloyati",
      "colony_name": "Namuna koloniyasi",
      "object_name": "Ishlab chiqarish sexi",
      "attendance_object_id": 17,
      "total_prisoners": 120,
      "present_count": 80,
      "pending_count": 35,
      "missed_count": 5,
      "progress_percentage": 66.67,
      "progress_text": "80/120"
    }
  ]
}
```

Bu JSON nimani anglatadi:

- `count`: filter'dan o'tgan sessionlar soni
- `summary.active_sessions_count`: hozir davom etayotgan sessionlar soni
- `summary.finished_sessions_count`: tugagan sessionlar soni
- `items`: sessionlar ro'yxati

Har bir `items[]` ichidagi fieldlar:

- `attendance_time_id`: session identifikatori, aslida `AttendanceObjectRecord.id`
- `attendance_time.id`: yuqoridagi id bilan bir xil
- `attendance_time.starts_at`: session boshlanish vaqti
- `attendance_time.ends_at`: session tugash vaqti
- `attendance_time.status`: backend session holati (`scheduled|active|finished|canceled`)
- `attendance_time.time_type`: slot turi (`day|night`)
- `display_status`: frontend ko'rsatadigan holat
- `status_label`: foydalanuvchiga chiqariladigan matn (`Faol`, `Yakunlangan`)
- `date`: session sanasi
- `time_range`: qisqa ko'rinishdagi vaqt oralig'i
- `region`, `colony`, `object`: reference obyektlar
- `region_name`, `colony_name`, `object_name`: tez ko'rsatish uchun plain text nomlar
- `attendance_object_id`: attendance scope id
- `total_prisoners`: shu sessionga tushgan jami mahkumlar
- `present_count`: qatnashganlar soni
- `pending_count`: session hali tugamagan va hali belgilanmaganlar
- `missed_count`: session tugagan yoki missed bo'lib qolganlar
- `progress_percentage`: qatnashganlar foizi
- `progress_text`: frontenddagi `80/120` ko'rinish

### Prisoner-level response nimani bildiradi

Har bir row:

- bitta `AttendanceObjectRecord`
- bitta `AttendancePrisoner`

uchun holatni ko'rsatadi.

`result_status`:

- `present` - `AttendanceRecord` yozilgan
- `pending` - session hali tugamagan va row yo'q
- `missed` - session tugagan va row yo'q yoki `missed` qilib yopilgan

### Prisoner-level JSON misol

Quyidagi endpointlarning hammasi bir xil shape qaytaradi:

- `GET /api/v1/attendance/guin/dashboard/prisoner-level/`
- `GET /api/v1/attendance/mintaqa/dashboard/prisoner-level/`
- `GET /api/v1/attendance/manzil-koloniya/dashboard/prisoner-level/`
- `GET /api/v1/attendance/object/dashboard/prisoner-level/`

```json
{
  "count": 1,
  "items": [
    {
      "attendance_time_id": 42,
      "attendance_time": {
        "id": 42,
        "starts_at": "2026-04-24T08:00:00+05:00",
        "ends_at": "2026-04-24T20:00:00+05:00",
        "status": "active",
        "time_type": "day"
      },
      "display_status": "active",
      "status_label": "Faol",
      "date": "2026-04-24",
      "time_range": "08:00-20:00",
      "attendance_object_id": 17,
      "attendance_prisoner_id": 211,
      "region": {
        "id": 1,
        "name": "Toshkent viloyati",
        "unique_id": 101,
        "guin": "26"
      },
      "colony": {
        "id": 2,
        "name": "Namuna koloniyasi",
        "unique_id": 202,
        "region_id": 1,
        "province_id": 3
      },
      "object": {
        "id": 5,
        "name": "Ishlab chiqarish sexi",
        "unique_id": 305,
        "region_id": 1,
        "province_id": 3,
        "colony_id": 2,
        "capacity": 200,
        "object_type": {
          "id": 9,
          "name": "Ish sexi"
        }
      },
      "region_name": "Toshkent viloyati",
      "colony_name": "Namuna koloniyasi",
      "object_name": "Ishlab chiqarish sexi",
      "prisoner": {
        "id": 1001,
        "full_name": "Karimov Sardor Akmalovich",
        "face_employee_no": "FACE-9f3c2a"
      },
      "result_status": "present",
      "recorded_at": "2026-04-24T09:15:22+05:00"
    }
  ]
}
```

Bu JSON nimani anglatadi:

- `count`: filter'dan o'tgan prisoner rowlar soni
- `items`: mahkumlar kesimidagi natijalar

Har bir `items[]` ichidagi fieldlar:

- `attendance_time_id`: session id
- `attendance_time`: session haqida qisqa ma'lumot
- `display_status`: sessionning frontenddagi holati
- `status_label`: `Faol` yoki `Yakunlangan`
- `date`: session sanasi
- `time_range`: session vaqt oralig'i
- `attendance_object_id`: attendance scope id
- `attendance_prisoner_id`: shu sana uchun prisoner assignment id
- `region`, `colony`, `object`: reference obyektlar
- `region_name`, `colony_name`, `object_name`: plain text nomlar
- `prisoner.id`: prisoner id
- `prisoner.full_name`: mahkum F.I.O.
- `prisoner.face_employee_no`: qurilmadagi face identifikator
- `result_status`: yakuniy holat (`present|pending|missed`)
- `recorded_at`: agar `present` yoki `missed` row yozilgan bo'lsa, qachon yozilgani

`result_status` bo'yicha talqin:

- `present`: prisoner attendance'dan o'tgan
- `pending`: session hali tugamagan, hali belgilanishi mumkin
- `missed`: session tugagan va prisoner attendance'dan o'tmagan

## 3. API'dan to'g'ri foydalanish tartibi

### 1-qadam. Bazaviy konfiguratsiya

Quyidagilar oldindan yaratilgan bo'lishi kerak:

1. `AttendanceObject`
2. shu objectga tegishli `AttendenceTimeSlot`
3. shu object hududidagi `FaceIDDevice`

`AttendancePrisoner` va `AttendanceObjectRecord` lar keyin servislar orqali avtomatik paydo bo'ladi.

### 2-qadam. Device webhook'ga uradi

Device callback URL:

```text
/api/v1/attendance/faceid/events/
```

### 3-qadam. Tizim session yaratadi

Worker yoki sync servis kerakli kun uchun `AttendanceObjectRecord` row'larni avtomatik yaratadi.

### 4-qadam. Event session ichiga tushadi

Tizim:

- device scope
- `event_time`
- `AttendanceObjectRecord.started_at/finished_at`

bo'yicha mos session'ni topadi.

### 5-qadam. Dashboard orqali kuzatiladi

- object-level: umumiy progress
- prisoner-level: kim keldi, kim pending, kim missed

## 4. Xatoliklar va real holatlar

### `queued=false` asosiy sabablari

- `employee_no` yo'q
- bazada `face_employee_no` topilmadi
- device topilmadi
- device nofaol

### Queue'ga tushib ham attendance yozilmasligi mumkin

- event mos `AttendanceObjectRecord` window'iga tushmadi
- prisoner assignment topilmadi

Bu holatlarda `FaceIDEvent` audit sifatida saqlanadi, lekin `AttendanceRecord` yaratilmaydi.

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

## 6. Mobil compare (attendance camera)

`attendance` app ichida emas, alohida prefix:

```text
POST /{til}/api/v1/attendance-camera/compare/
```

Mobil yuz solishtirish va `present` belgilash — batafsil shartlar, JSON/multipart va xatolik matnlari:
`attendance_readme_papka/attendance_camera.md`.
