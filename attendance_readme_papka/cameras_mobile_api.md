# Cameras Mobile API

Bu hujjat mobil ilova ulanadigan `cameras` API lar haqida qisqa va aniq ma'lumot beradi.

## Base prefix

```text
/api/v1/cameras/
```

Locale bilan amalda:

```text
/uz/api/v1/cameras/
```

## Auth

Hozirgi kod bo'yicha endpointlar `AllowAny`.

Ya'ni hozircha JWT talab qilinmaydi.

## 1. Kamera ro'yxati

```text
GET /api/v1/cameras/devices/
```

Bu endpoint aktiv kameralar ro'yxatini qaytaradi.

### Response

```json
{
  "count": 8,
  "items": [
    {
      "id": 1,
      "name": "Kamera 1",
      "ipv4_address": "192.168.88.230",
      "port": 80,
      "object_id": null
    }
  ]
}
```

### Fieldlar

- `id` -> kamera ID
- `name` -> kamera nomi
- `ipv4_address` -> kamera IP manzili
- `port` -> kamera porti
- `object_id` -> agar obyektga bog'langan bo'lsa, shu obyekt ID si

## 2. Mobil uchun yangi eventlar

```text
GET /api/v1/cameras/human-detection-events/unread/
```

Bu endpoint mobil hali ko'rmagan `motion` eventlarni qaytaradi.

Default holatda endpoint qaytargan eventlarni o'qilgan deb belgilaydi.

## Query param

### `mark_read`

`mark_read=0` bo'lsa:

- eventlar qaytadi
- lekin o'qilgan deb belgilanmaydi

Misol:

```text
GET /uz/api/v1/cameras/human-detection-events/unread/?mark_read=0
```

`mark_read` berilmasa:

- eventlar qaytadi
- backend ularni `read` deb belgilaydi

## Unread response

```json
{
  "count": 2,
  "items": [
    {
      "id": 15,
      "name": "Odam aniqlandi",
      "description": "Kamera 3 kamerasi motion orqali odam aniqladi.",
      "event_type": "motion",
      "timestamp": "2026-04-27T16:41:12.120000+05:00",
      "camera": {
        "id": 3,
        "name": "Kamera 3",
        "ipv4_address": "192.168.88.232"
      },
      "image_url": null
    }
  ]
}
```

## Response fieldlar

- `count` -> nechta unread event qaytganini bildiradi
- `items` -> eventlar ro'yxati

Har bir event ichida:

- `id` -> event ID
- `name` -> event nomi
- `description` -> qisqa tavsif
- `event_type` -> hozircha `motion`
- `timestamp` -> event vaqti
- `camera.id` -> kamera ID
- `camera.name` -> kamera nomi
- `camera.ipv4_address` -> kamera IP si
- `image_url` -> rasm bo'lsa URL, bo'lmasa `null`

## Hozirgi event turi

Hozirgi vaqtinchalik oqimda mobilga keladigan event turi:

```text
motion
```

UI da buni:

```text
Odam aniqlandi
```

deb ko'rsatish mumkin.

## Mobil uchun tavsiya

Mobil oqimi:

1. app ochilganda `GET /cameras/devices/`
2. keyin har 5-10 sekundda `GET /cameras/human-detection-events/unread/`
3. `count > 0` bo'lsa local notification yoki badge ko'rsatish
4. event detailda kamera nomi, IP, vaqt va tavsifni ko'rsatish

## Qisqa contract

Kamera ro'yxati:

```text
GET /uz/api/v1/cameras/devices/
```

Yangi eventlar:

```text
GET /uz/api/v1/cameras/human-detection-events/unread/
```

Read qilmasdan ko'rish:

```text
GET /uz/api/v1/cameras/human-detection-events/unread/?mark_read=0
```
