# Inspektor API

Bu hujjat `inspektor` app uchun yozilgan API larni qisqa va amaliy ko'rinishda tushuntiradi.

`inspektor` app yuqori darajali foydalanuvchiga vaqtincha ikki xil scope bilan ishlash imkonini beradi:

- `MANZIL_KOLONIYA`
- `INSPEKTOR`

`INSPEKTOR` tanlanganda foydalanuvchi o'ziga tegishli koloniyadagi bitta obyektni tanlaydi va keyingi API lar aynan shu object scope bo'yicha ishlaydi.

## Base prefix

```text
/api/v1/inspektor/
```

Locale bilan amalda:

```text
/uz/api/v1/inspektor/
```

## Auth

`login/` dan tashqari barcha endpointlar JWT talab qiladi.

Header:

```text
Authorization: Bearer <access_token>
```

## Ishlash oqimi

1. `POST /login/`
2. `POST /select-role/`
3. Agar `INSPEKTOR` tanlansa `POST /select-object/`
4. Keyin kerakli dashboard yoki list endpointlari chaqiriladi

## Kimlar kira oladi

Hozirgi kod bo'yicha quyidagi foydalanuvchilar `inspektor` API dan foydalana oladi:

- `MANZIL_KOLONIYA`
- `KALONIYA_ADMIN`
- `INSPEKTOR`

`MANZIL_KOLONIYA` va `KALONIYA_ADMIN` foydalanuvchiga 2 ta variant chiqadi:

- `MANZIL_KOLONIYA`
- `INSPEKTOR`

`INSPEKTOR` rolidagi foydalanuvchiga esa faqat:

- `INSPEKTOR`

## 1. Login

```text
POST /api/v1/inspektor/login/
```

### Request

```json
{
  "phone": "+998901112233",
  "password": "secret123"
}
```

### Response

```json
{
  "refresh": "jwt_refresh_token",
  "access": "jwt_access_token",
  "session": {
    "user_id": 12,
    "full_name": "Ali Valiyev",
    "phone": "+998901112233",
    "actual_role": {
      "value": "MANZIL_KOLONIYA",
      "label": "Manzil Koloniya"
    },
    "available_roles": [
      {
        "value": "MANZIL_KOLONIYA",
        "label": "Manzil Koloniya"
      },
      {
        "value": "INSPEKTOR",
        "label": "Inspektor"
      }
    ],
    "selected_role": null,
    "colony": {
      "id": 1,
      "name": "Koloniya 1",
      "unique_id": 100,
      "province_id": 10,
      "region_id": 1
    },
    "selected_object": null,
    "available_objects": [
      {
        "id": 3,
        "name": "Obyekt 1",
        "unique_id": 1001,
        "colony_id": 1,
        "province_id": 10,
        "region_id": 1,
        "capacity": 100,
        "object_type": {
          "id": 2,
          "name": "Zavod"
        }
      }
    ],
    "mode_ready": false
  }
}
```

### Ma'nosi

- `available_roles` -> foydalanuvchi tanlay oladigan rollar
- `available_objects` -> foydalanuvchi tanlay oladigan obyektlar
- `mode_ready=false` -> hali role/object tanlash yakunlanmagan

## 2. Role tanlash

```text
POST /api/v1/inspektor/select-role/
```

### Request

```json
{
  "selected_role": "MANZIL_KOLONIYA"
}
```

yoki

```json
{
  "selected_role": "INSPEKTOR"
}
```

### Response

Response `session` holatini qaytaradi.

`MANZIL_KOLONIYA` tanlansa:

- `mode_ready=true`
- colony-level endpointlarni ishlatish mumkin

`INSPEKTOR` tanlansa:

- `mode_ready=false`
- keyin `select-object/` chaqirilishi kerak

## 3. Object tanlash

```text
POST /api/v1/inspektor/select-object/
```

Bu endpoint faqat `INSPEKTOR` roli tanlangandan keyin ishlaydi.

### Request

```json
{
  "selected_object_id": 3
}
```

### Response

```json
{
  "user_id": 12,
  "full_name": "Ali Valiyev",
  "phone": "+998901112233",
  "actual_role": {
    "value": "MANZIL_KOLONIYA",
    "label": "Manzil Koloniya"
  },
  "available_roles": [
    {
      "value": "MANZIL_KOLONIYA",
      "label": "Manzil Koloniya"
    },
    {
      "value": "INSPEKTOR",
      "label": "Inspektor"
    }
  ],
  "selected_role": {
    "value": "INSPEKTOR",
    "label": "Inspektor"
  },
  "colony": {
    "id": 1,
    "name": "Koloniya 1",
    "unique_id": 100,
    "province_id": 10,
    "region_id": 1
  },
  "selected_object": {
    "id": 3,
    "name": "Obyekt 1",
    "unique_id": 1001,
    "colony_id": 1,
    "province_id": 10,
    "region_id": 1,
    "capacity": 100,
    "object_type": {
      "id": 2,
      "name": "Zavod"
    }
  },
  "available_objects": [
    {
      "id": 3,
      "name": "Obyekt 1",
      "unique_id": 1001,
      "colony_id": 1,
      "province_id": 10,
      "region_id": 1,
      "capacity": 100,
      "object_type": {
        "id": 2,
        "name": "Zavod"
      }
    }
  ],
  "mode_ready": true
}
```

## 4. Profile

```text
GET /api/v1/inspektor/profile/
```

Bu endpoint hozir tanlangan scope ni qaytaradi.

Mobil yoki frontend app ochilganda session holatini tekshirish uchun qulay.

## 5. Logout

```text
POST /api/v1/inspektor/logout/
```

### Request

```json
{
  "refresh": "jwt_refresh_token"
}
```

`refresh` yuborilsa blacklist qilinadi.

Har holda `selected_role` va `selected_object` sessiyadan tozalanadi.

### Response

```json
{
  "detail": "Sessiya yopildi."
}
```

## 6. Mavjud objectlar ro'yxati

```text
GET /api/v1/inspektor/available-objects/
```

Bu endpoint foydalanuvchi tanlay oladigan objectlar ro'yxatini qaytaradi.

## 7. Common API lar

Bu endpointlar tanlangan scope asosida ishlaydi.

### Colony

```text
GET /api/v1/inspektor/common/colony/
```

Tanlangan koloniyaning detail ma'lumotini qaytaradi.

### Object type list

```text
GET /api/v1/inspektor/common/object-types/
```

### Object type detail

```text
GET /api/v1/inspektor/common/object-types/<id>/
```

### Object list

```text
GET /api/v1/inspektor/common/objects/
```

### Object detail

```text
GET /api/v1/inspektor/common/objects/<id>/
```

## 8. Prisoner list

```text
GET /api/v1/inspektor/prisoners/
```

Bu endpoint tanlangan scope bo'yicha mahkumlar ro'yxatini qaytaradi.

### Query paramlar

- `lang`
- `search`
- `place_object`
- `object_type`
- `status`
- `gender`
- `danger_level`
- `limit`
- `offset`

### Response

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "prisoners_count": 1,
  "men_count": 1,
  "women_count": 0,
  "results": [
    {
      "id": 24,
      "full_name": "Mahkum 1",
      "gender": "MALE",
      "gender_label": "Erkak",
      "danger_level": "LOW",
      "danger_level_label": "Past",
      "place_object": {
        "id": 3,
        "unique_id": 1001,
        "name": "Obyekt 1",
        "object_type": {
          "id": 2,
          "name": "Zavod"
        }
      },
      "status": {
        "id": 1,
        "name": "Faol"
      }
    }
  ]
}
```

## 9. Mahkum dashboard API lari

Bu endpointlar tanlangan scope bo'yicha statistikalarni qaytaradi.

### Gender statistikasi

```text
GET /api/v1/inspektor/dashboard/gender/
```

### Status statistikasi

```text
GET /api/v1/inspektor/dashboard/status/
```

### Object type statistikasi

```text
GET /api/v1/inspektor/dashboard/object-types/
```

### Disease statistikasi

```text
GET /api/v1/inspektor/dashboard/diseases/
```

### Disability statistikasi

```text
GET /api/v1/inspektor/dashboard/disabilities/
```

### Odatdagi filterlar

- `lang`
- `search`
- `place_object`
- `object_type`
- `status`
- `gender`
- `danger_level`
- `active_prisoner`

## 10. Attendance dashboard API lari

Bu endpointlar tanlangan role/object scope ni attendance hisobotlariga qo'llaydi.

### Object-level attendance

```text
GET /api/v1/inspektor/attendance/object-level/
```

Har bir yo'qlama vaqti + obyekt kesimida statistikani qaytaradi.

### Prisoner-level attendance

```text
GET /api/v1/inspektor/attendance/prisoner-level/
```

Har bir mahkum bo'yicha `present`, `missed`, `pending` natijalarni qaytaradi.

### Attendance query paramlar

- `lang`
- `attendance_time`
- `date`
- `region`
- `colony`
- `object`
- `session_status`
- `time_type`
- `result_status` (`prisoner-level` uchun)

## `lang` parametri

Deyarli barcha `GET` endpointlarda `lang` ishlatish mumkin:

```text
?lang=uz
?lang=uz-cyrl
?lang=ru
```

## Asosiy qoidalar

- `login/` faqat token beradi, scope ni to'liq tayyorlab bermaydi
- `select-role/` chaqirilmasdan data endpointlar ishlamaydi
- `INSPEKTOR` roli tanlansa `select-object/` majburiy
- faqat foydalanuvchiga tegishli objectlar tanlanadi
- begona colony/object tanlansa `400` qaytadi

## Qisqa contract

Login:

```text
POST /uz/api/v1/inspektor/login/
```

Role tanlash:

```text
POST /uz/api/v1/inspektor/select-role/
```

Object tanlash:

```text
POST /uz/api/v1/inspektor/select-object/
```

Profile:

```text
GET /uz/api/v1/inspektor/profile/
```

Mahkum list:

```text
GET /uz/api/v1/inspektor/prisoners/
```

Attendance object-level:

```text
GET /uz/api/v1/inspektor/attendance/object-level/
```

Attendance prisoner-level:

```text
GET /uz/api/v1/inspektor/attendance/prisoner-level/
```
