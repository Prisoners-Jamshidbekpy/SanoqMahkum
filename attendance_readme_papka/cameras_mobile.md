# Cameras Mobile Integration

Bu hujjat `cameras` app ichidagi vaqtinchalik  motion oqimini mobil ilovaga qanday ulash kerakligini tushuntiradi.

Hozirgi holat:

1. haqiqiy kameradan event olinmaydi
2. backend 8 ta kamera uchun `motion` event yaratadi
3. mobil ilova unread eventlarni API orqali olib turadi

## Muhim eslatma

Bu hozircha push-notification emas.

Hozirgi yechim:

- backend `HumanDetectionEvent` yozadi
- mobil ilova unread event endpointni polling qilib turadi

Ya'ni mobil ma'lum intervalda endpointni urib, yangi eventlarni oladi.

## Kamera IP lar

`CameraDevice` ichiga quyidagi 8 ta kamera seed qilinadi:

```text
192.168.88.230
192.168.88.231
192.168.88.232
192.168.88.233
192.168.88.237
192.168.88.2
192.168.88.4
192.168.88.5
```

##  event qanday yaratiladi

Celery beat task:

```text
apps.cameras.tasks.generate__human_detection_event_task
```

Ishlash qoidasi:

1. beat task har 5 sekundda ishlaydi
2. har kamerada `next_simulated_event_at` saqlanadi
3. shu vaqt kelgan kameralar ichidan bittasi random tanlanadi
4. `HumanDetectionEvent(event_type="motion")` yaratiladi
5. keyingi event vaqti 5-15 sekund oralig'ida qayta belgilanadi

Demak real oqimda eventlar har sekund emas, random interval bilan tushadi.

## Base prefix

```text
/api/v1/cameras/
```

Locale bilan amalda:

```text
/uz/api/v1/cameras/
```

## 1. Camera list endpoint

```text
GET /api/v1/cameras/devices/
```

Bu endpoint mobilga hozir aktiv kamera ro'yxatini beradi.

### Response example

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

## 2. Unread human detection endpoint

```text
GET /api/v1/cameras/human-detection-events/unread/
```

Bu mobil uchun asosiy notify feed endpoint.

U:

- hali mobil ko'rmagan eventlarni qaytaradi
- default holatda qaytarilgandan keyin `read` deb belgilaydi

### Query params

`mark_read`

- `1` yoki berilmasa: qaytgan eventlar o'qilgan deb belgilanadi
- `0`: faqat ko'rsatadi, o'qilgan deb belgilamaydi

Misollar:

```text
GET /uz/api/v1/cameras/human-detection-events/unread/
GET /uz/api/v1/cameras/human-detection-events/unread/?mark_read=0
```

## Unread response example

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
    },
    {
      "id": 14,
      "name": "Odam aniqlandi",
      "description": "Kamera 7 kamerasi motion orqali odam aniqladi.",
      "event_type": "motion",
      "timestamp": "2026-04-27T16:41:04.010000+05:00",
      "camera": {
        "id": 7,
        "name": "Kamera 7",
        "ipv4_address": "192.168.88.4"
      },
      "image_url": null
    }
  ]
}
```

## Mobil tomoni uchun tavsiya

Mobil quyidagicha ishlashi mumkin:

1. app ochilganda `GET /cameras/devices/`
2. keyin har 5 sekund yoki 10 sekundda `GET /cameras/human-detection-events/unread/`
3. `count > 0` bo'lsa lokal notification yoki UI badge ko'rsatish
4. event detail ekrani kerak bo'lsa `items` dagi `camera`, `timestamp`, `description` ko'rsatish

## Hozircha event tipi

## Auth

Hozirgi kod bo'yicha endpointlar `AllowAny`.

Demak hozircha JWT talab qilinmaydi.

## Qisqa contract

Mobil oladi:

```text
GET /uz/api/v1/cameras/human-detection-events/unread/
```
