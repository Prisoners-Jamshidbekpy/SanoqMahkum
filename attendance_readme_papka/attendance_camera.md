# Attendance Camera API

Bu hujjat `attendance_camera` app ichidagi mobil compare endpointi hozirgi kod bilan qanday ishlashini tushuntiradi.

## Vazifa (pipe)

1. mobil old tomondan olingan kamida **3 ta** rasmni yuboradi (**HTTPS URL**, **data URL (base64)** yoki **multipart fayl**)
2. backend mahkumning bazadagi `faceid_photo` yoki `photo` manzilini oladi va solishtirish payloadini yig‘adi
3. `compare_engine` (ichki) mobil rasmlar va bazadagi suratdan yuz embeddinglarini solishtiradi
4. agar match bo‘lsa, `mark_prisoner_present_via_mobile()` orqali shu mahkumning joriy faol attendance sessiyasida **present** belgilanadi

## Base URL

Prefix:

```text
/api/v1/attendance-camera/
```

Loyiha `i18n_patterns` ichida bo‘lgani uchun amalda odatda til prefiksi bor:

```text
/uz/api/v1/attendance-camera/
```

## Endpoint

```text
POST /{til}/api/v1/attendance-camera/compare/
```

Misollar:

- `POST /uz/api/v1/attendance-camera/compare/`

## Auth

- `AllowAny` — JWT talab qilinmaydi.

## Swagger

- `GET /swagger/` (locale siz, loyiha `core/urls.py` bo‘yicha)
- Tag: **Attendance Camera** — *Try it out* da **`multipart/form-data`**: maydonlar `prisoner_id` (matn) va `front_image1` … `front_image3` (uchta fayl).
- JSON misol va boshqa variantlar operatsiya tavsifida matn ko‘rinishida; JSON sinovini Postman yoki `curl` bilan qiling.

## Qabul qilinadigan formatlar

Parserlar: `JSONParser`, `MultipartParser`, `FormParser`.

### 1) JSON (asosiy)

**Header:**

```http
Content-Type: application/json
```

**Tana — mobil/client uchun tavsiya etiladi:**

```json
{
  "prisoner_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "images": [
    "https://mobile.example.com/tmp/front_1.jpg",
    "https://mobile.example.com/tmp/front_2.jpg",
    "https://mobile.example.com/tmp/front_3.jpg"
  ]
}
```

`prisoner_id` — `Prisoner.pk` (loyihada odatda UUID string).

`images` — kamida **3** ta qator. Har biri:

- to‘liq **`http://`** yoki **`https://`** manzil (server `requests` orqali yuklab, `cv2` bilan ochadi), **yoki**
- **`data:image/jpeg;base64,<BASE64>`** (yoki `png` / `webp` — `data:` ichidagi media type bo‘yicha)

3 tadan ko‘p yuborilsa, **faqat dastlabki 3 tasi** ishlatiladi. 3 dan kam bo‘lsa — `400`.

### 2) JSON (eski / backward compatibility)

Bitta kalit — `prisoner_id`, qiymati — kamida 3 ta rasm ro‘yxati. Bir nechta kalit bir vaqtning o‘zida bo‘lmasligi kerak.

```json
{
  "3fa85f64-5717-4562-b3fc-2c963f66afa6": [
    "https://mobile.example.com/tmp/front_1.jpg",
    "https://mobile.example.com/tmp/front_2.jpg",
    "https://mobile.example.com/tmp/front_3.jpg"
  ]
}
```

### 3) `multipart/form-data`

So‘rovda **fayl** bo‘lsa (`request.FILES` bo‘sh emas), JSON o‘rniga multipart yo‘li ishlaydi.

**Majburiy matn maydoni:** `prisoner_id`

**Rasmlar (kamida 3)** — quyidagilardan **bittasi:**

- bir xil nom bilan **`images`** maydoni **3 marta** (ko‘p qism `getlist("images")`), **yoki**
- `front_image1`, `front_image2`, `front_image3`, **yoki**
- `image1`, `image2`, `image3`

Server har bir faylni ichkarida `data:...;base64,...` qatoriga aylantirib, xuddi JSON `images` kabi solishtirish oqimiga beradi.

Fayl hajmi chegarasi: `MAX_IMAGE_BYTES` (muhit o‘zgaruvchisi, default taxminan 10 MB) — juda katta fayl `400` yoki xabar bilan rad etilishi mumkin.

## Backend ichidagi solishtirish payloadi

Mobil to‘g‘ridan-to‘g‘ri `compare_faces_payload` ga yubormaydi. `build_compare_payload()` quyidagilarni yig‘adi:

```json
{
  "user_id": "<prisoner pk>",
  "front_image1": "<url yoki data:...>",
  "front_image2": "<url yoki data:...>",
  "front_image3": "<url yoki data:...>",
  "back_image": "https://backend.example.org/media/…"
}
```

- `back_image` — `faceid_photo` uchun to‘liq URL, bo‘lmasa `photo`
- mobil manzil **ochilmaydigan** tarmoqda bo‘lsa, yoki noto‘g‘ri `data:` bo‘lsa, solishtirish `matched: false` tarafida tugashi mumkin

## Muvaffaqiyatli javob

```json
{
  "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "matched": true
}
```

`matched: true` — yuz mos keldi **va** `mark_prisoner_present_via_mobile` sessiya/assignment shartlarini qondirdi.

## Mos kelmasa

```json
{
  "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "matched": false
}
```

`matched: false` quyidagilar (va boshqa sabablar) uchun bo‘lishi mumkin:

- mahkum topilmadi
- bazada `faceid_photo` va `photo` yo‘q (`back_image` bo‘sh)
- rasm yuklanmadi / noto‘g‘ri format / yuz chiqarilmadi (`compare_engine` ichida xatolik — API 500 bermaydi)
- solishtirish chegarasi bo‘yicha mos emas
- joriy vaqt uchun faol attendance sessiyasi yoki `AttendancePrisoner` mos kelmaydi

## `400 Bad Request` (payload)

Noto‘g‘ri yoki bo‘sh JSON obyekt:

```json
{
  "detail": "Payload `prisoner_id` va `images` ko'rinishida bo'lishi kerak yoki eski `{prisoner_id: [images...]}` formatida yuborilishi kerak."
}
```

Bir nechta `prisoner_id` (eski formatda bir nechta kalit):

```json
{
  "detail": "Payload ichida faqat bitta prisoner_id bo'lishi kerak."
}
```

Kamida 3 ta rasm emas:

```json
{
  "detail": "Siz kamida 3 ta rasm yuboring."
}
```

Multipartda `prisoner_id` yo‘q:

```json
{
  "detail": "Multipart so'rovda `prisoner_id` matn maydoni majburiy."
}
```

Juda katta fayl (cheklovdan oshsa):

```json
{
  "detail": "Rasm hajmi ruxsat etilgan chegaradan oshib ketdi."
}
```

Serializer validatsiyasi (`prisoner_id` + `images`) uchun DRF standart xabarlari ham chiqishi mumkin.

## Attendance qachon `present` bo‘ladi

`matched=true` yetarli emas; servis joriy sana va vaqt bo‘yicha faol `AttendanceObjectRecord` va mos `AttendancePrisoner` topishi kerak (batafsil `comment.md` va `services`).

## Mobil uchun tavsiyalar

1. Ilgari `Prisoner.pk` bilan mos `prisoner_id` yuborish.
2. Kamida 3 ta front surat.
3. URL ishlatilsa — backend serverdan ochiladigan **HTTPS** bo‘lsin.
4. Tarmoqdan tashqariga chiqarish shart bo‘lmasa — **data URL** yoki **multipart** qulay.
5. Katta fayllar: nginx `client_max_body_size` va Django `DATA_UPLOAD_MAX_MEMORY_SIZE` / `FILE_UPLOAD_MAX_MEMORY_SIZE` ni tekshirish.
6. Eski clientlar bitta kalitli JSONni saqlab qolishi mumkin.

## Qisqa contract

**Asosiy JSON:**

```json
{
  "prisoner_id": "<pk>",
  "images": ["<manzil yoki data:...>", "<...>", "<...>"]
}
```

**Javob:**

```json
{
  "user_id": "<pk>",
  "matched": true
}
```
