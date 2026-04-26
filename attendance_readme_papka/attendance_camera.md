# Attendance Camera API

Bu hujjat `attendance_camera` app ichidagi mobile compare API qanday ishlashini tushuntiradi.

Asosiy vazifa:

1. mobile ilova mahkumning old kamera rasmlarini URL ko'rinishida yuboradi
2. backend mahkumning bazadagi `faceid_photo` yoki `photo` rasmini oladi
3. ichki compare engine ikki tomonni solishtiradi
4. agar match bo'lsa, shu mahkumning hozirgi faol attendance sessiyasida `present` belgilanadi

## Base prefix

```text
/api/v1/attendance-camera/
```

Locale bilan amalda ko'rinishi:

```text
/uz/api/v1/attendance-camera/
```

## Endpoint

```text
POST /api/v1/attendance-camera/compare/
```

## Auth

Hozirgi kod bo'yicha endpoint:

- `AllowAny`

ya'ni JWT talab qilmaydi.

## Mobile nima yuboradi

Mobile JSON object yuboradi.

Muhim qoida:

- request ichida faqat bitta `prisoner_id` bo'lishi kerak
- shu prisoner uchun kamida 3 ta front image URL yuborilishi kerak

Format:

- key -> `prisoner_id`
- value -> kamida 3 ta rasm URL dan iborat list

Backend qoidasi:

- 3 tadan kam bo'lsa request rad qilinadi
- 3 tadan ko'p bo'lsa faqat birinchi 3 tasi olinadi

## Single prisoner request

```json
{
  "1001": [
    "https://mobile.example.com/tmp/1001_front_1.jpg",
    "https://mobile.example.com/tmp/1001_front_2.jpg",
    "https://mobile.example.com/tmp/1001_front_3.jpg"
  ]
}
```

Bu yerda:

- `1001` -> `Prisoner.id`
- list ichidagi stringlar -> mobile tomonidan olingan rasm URL manzillari

Bir nechta prisoner bilan bitta request yuborish mumkin emas.

Backend bunday requestni `400 Bad Request` bilan rad qiladi.

## Content-Type

```http
Content-Type: application/json
```

## Backend ichida qanday payload yasaladi

Mobile yuborgan ma'lumot to'g'ridan-to'g'ri compare engine'ga ketmaydi.

Backend ichida quyidagi payload yig'iladi:

```json
{
  "user_id": "1001",
  "front_image1": "https://mobile.example.com/tmp/1001_front_1.jpg",
  "front_image2": "https://mobile.example.com/tmp/1001_front_2.jpg",
  "front_image3": "https://mobile.example.com/tmp/1001_front_3.jpg",
  "back_image": "https://backend.example.com/media/prisoners/faceid/1001.jpg"
}
```

Bu yerda:

- `user_id` -> mahkum ID
- `front_image1..3` -> mobile yuborgan rasmlar
- `back_image` -> bazadagi `faceid_photo`, bo'lmasa `photo`

Muhim:

- agar mahkum topilmasa, compare qilinmaydi
- agar bazada `faceid_photo` ham, `photo` ham bo'lmasa, compare qilinmaydi
- agar compare engine xato bersa, API yiqilmaydi, `matched: false` qaytaradi

## Success response

Single prisoner request uchun:

```json
{
  "user_id": "1001",
  "matched": true
}
```

Bu nimani anglatadi:

- face compare muvaffaqiyatli match bo'ldi
- backend shu prisoner uchun hozirgi faol attendance sessiyasini topdi
- `AttendanceRecord` yozildi yoki oldingi `missed` yozuv `present` ga yangilandi

## Not matched response

```json
{
  "user_id": "1001",
  "matched": false
}
```

`matched: false` quyidagi holatlarning istalganini anglatishi mumkin:

- `prisoner_id` noto'g'ri
- images list bo'sh
- mahkum bazada yo'q
- bazada compare uchun orqa rasm yo'q
- compare engine match topmadi
- compare engine exception qaytardi
- hozirgi vaqt uchun faol attendance sessiyasi topilmadi

## Noto'g'ri payload bo'lsa

Agar body object bo'lmasa yoki bo'sh bo'lsa:

```json
{
  "detail": "Payload prisoner_id -> images list ko'rinishida bo'lishi kerak."
}
```

HTTP status:

```text
400 Bad Request
```

Agar request ichida bir nechta prisoner bo'lsa:

```json
{
  "detail": "Payload ichida faqat bitta prisoner_id bo'lishi kerak."
}
```

Agar rasm soni 3 tadan kam bo'lsa:

```json
{
  "detail": "Siz kamida 3 ta rasm yuboring."
}
```

## Attendance qachon belgilanadi

`matched=true` bo'lishi o'zi yetarli emas. Backend yana quyidagilarni tekshiradi:

1. bugungi sana uchun sessiya mavjud bo'lishi kerak
2. sessiya hozirgi vaqt oralig'ida `started_at <= now <= finished_at` bo'lishi kerak
3. mahkum shu `AttendanceObject` ga bugun biriktirilgan bo'lishi kerak

Shundan keyin:

- yozuv yo'q bo'lsa `AttendanceRecord(status="present")` yaratiladi
- yozuv `missed` bo'lsa `present` ga o'tkaziladi
- yozuv oldindan `present` bo'lsa, duplicate sifatida o'sha record saqlanadi

## Mobile uchun tavsiya

Mobile tomonga tavsiya:

1. `prisoner_id` sifatida aynan backenddagi `Prisoner.id` yuborilsin
2. kamida 3 ta front image yuborilsin
3. URL lar backend o'qiy oladigan to'g'ridan-to'g'ri link bo'lsin
4. response `matched=false` bo'lsa, sababni UI darajasida "solishtirish o'tmadi" deb ko'rsatish mumkin
5. bitta requestda faqat bitta mahkum yuborilsin

## Qisqa contract

Mobile yuboradi:

```json
{
  "<prisoner_id>": [
    "<front_image_url_1>",
    "<front_image_url_2>",
    "<front_image_url_3>",
    "<ixtiyoriy_front_image_url_4>"
  ]
}
```

Backend qaytaradi:

```json
{
  "user_id": "<prisoner_id>",
  "matched": true
}
```
