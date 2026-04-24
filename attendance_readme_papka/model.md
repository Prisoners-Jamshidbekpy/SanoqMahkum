# Attendance models

## Maqsad
Attendance moduli projectdagi boshqa dashboard modullari bilan bir xil uslubda qurilgan va 4 qatlamga bo'lingan:

1. `FaceIDDevice` - qurilma konfiguratsiyasi va health holati
2. `FaceIDEvent` - qurilmadan kelgan raw event
3. `AttendanceTime / AttendanceObject / AttendancePrisoner` - schedule va assignment qatlami
4. `AttendanceRecord` - yakuniy yo'qlama natijasi

Shu ajratish sabab:
- webhook payload yo'qolmaydi
- dedup va audit trail saqlanadi
- queue worker va dashboard querylari bir-birini sekinlashtirmaydi
- business logic event va natijani aralashtirmaydi

## Asosiy modellar

### `FaceIDDevice`
- qaysi region/colony/object ga tegishli device ekanini saqlaydi
- `unique_key = ipv4_channel`
- `last_seen`, `last_event_time`, `is_online` health monitoring uchun
- `device_id`, `mac_address`, `ipv4 + channel` orqali resolve qilinadi

### `AttendanceTime`
- yo'qlama oynasi
- `starts_at`
- `ends_at`
- `duration_minutes`
- `status`

Default oqim:
- `starts_at` da boshlanadi
- default 60 daqiqa ochiq turadi
- keyin `finished` bo'ladi

### `AttendanceObject`
- qaysi object uchun yo'qlama yurishini belgilaydi
- region/colony/object scope ni bir joyga jamlaydi

### `AttendancePrisoner`
- qaysi mahkum qaysi object yo'qlamasiga tegishli ekanini bildiradi
- `faceid_identifier` webhookdan keladigan `employeeNo` bilan map qilish uchun ishlatiladi
- server faqat shu identifier bazada bo'lsa eventni queue'ga yuboradi

### `FaceIDEvent`
- raw Hikvision event
- `serial_no` bo'yicha dedup qilinadi
- `processing_status` event qaysi bosqichda ekanini bildiradi:
  - `received`
  - `accepted`
  - `ignored`
  - `duplicate`
  - `unmatched`

### `AttendanceRecord`
- haqiqiy attendance natijasi
- `present` yoki `missed`
- har bir `attendance_time + prisoner` uchun bitta natija

## Kop tillilik
Attendance uchun `apps/attendance/translation.py` qo'shilgan.

Tarjima qilingan fieldlar:
- `FaceIDDevice.device_name`
- `FaceIDDevice.device_type`
- `FaceIDEvent.processing_note`
- `AttendanceRecord.note`

Statik label va admin title'lar `gettext_lazy` orqali project standardida ishlaydi.

## Nega bu scalable
- ingestion va dashboard bir xil jadvaldan emas, maqsadga ko'ra ajralgan
- status/time va statistik querylar uchun indekslar qo'shilgan
- raw payload saqlangani uchun debugging oson
- 200+ object va ko'p device senariysi uchun queue asosidagi processingga tayyor
