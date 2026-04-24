# Queue va async oqim

## Nega queue kerak
Taxminiy yuklama:
- 200 ta object
- har birida 5 tadan yoki undan ko'p FaceID device
- eventlar parallel keladi

Webhook ichida to'liq processing qilinsa:
- request sekinlashadi
- worker/process RAM ko'proq yeydi
- dashboard refresh sekinlashadi

Shuning uchun oqim quyidagicha:

## Oqim

### 1. Webhook
`FaceIDEventWebhookAPIView`

Bu yerda faqat:
- payload parse
- yengil filter
- celery task enqueue

Bu view:
- `apps/attendance/api/v1/webhook.py` da joylashgan
- dashboard papkalaridan alohida turgan umumiy ingress nuqta

### 2. Queue
`process_faceid_event_task`

Broker orqali payload workerga uzatiladi.

### 3. Worker
`process_faceid_event()`

Bu yerda:
- device resolve
- active session resolve
- prisoner resolve
- attendance record write

### 4. Scheduled maintenance
- `sync_attendance_windows_task`
- `close_finished_attendance_windows_task`

Bu tasklar:
- oynalarni `scheduled -> active -> finished` ga o'tkazadi
- finished session uchun `missed` recordlar yozadi

## Tavsiya etilgan celery beat

- `sync_attendance_windows_task` har 1 daqiqada
- `close_finished_attendance_windows_task` har 1 daqiqada

## Muhim qoida
Server barcha FaceID eventlarni queue'ga tashlamaydi.

Faqat:
- successful face event
- bazada mavjud `faceid_identifier`
- faol device

shartlari bajarilgandagina queue'ga tushadi.

## Nima uchun bu professional yondashuv
- webhook processi yengil
- worker processi stateful business logic bajaradi
- dashboard API faqat aggregation o'qiydi
- `GuinSanoq`, `MintaqaSanoq`, `ManzilKaloniyaSanoq`, `ObjectSanoq` papkalari role-based access qatlamini aniq ajratadi
