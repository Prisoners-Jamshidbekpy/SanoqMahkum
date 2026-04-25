# Attendance models

## Umumiy arxitektura

Attendance moduli 6 qatlamga ajralgan:

1. `FaceIDDevice` - qurilma konfiguratsiyasi
2. `AttendanceObject` - qaysi object attendance scope ekanini belgilaydi
3. `AttendanceDailySlot` - har kuni takrorlanadigan vaqt template'i
4. `AttendanceTime` - slotdan hosil bo'ladigan real kunlik occurrence
5. `AttendancePrisoner` va link jadvallari - assignment qatlami
6. `FaceIDEvent` va `AttendanceRecord` - event audit va yakuniy natija

Bu ajratish sabab:

- recurring vaqt alohida boshqariladi
- real history alohida saqlanadi
- dashboard occurrence ustida ishlaydi
- event audit va result bir-biriga aralashmaydi

## Asosiy modellar

### `FaceIDDevice`

Qurilmaning joylashuvi va texnik identifikatorini saqlaydi.

Muhim fieldlar:

- `region`
- `colony`
- `object`
- `ipv4`
- `channel_id`
- `device_id`
- `mac_address`
- `is_active`
- `last_seen`
- `last_event_time`

Resolve tartibi:

1. `mac_address`
2. `device_id`
3. `ipv4 + channel_id`

`unique_key = ipv4_channel` saqlanadi.

### `AttendanceObject`

Bu attendance scope markazi.

U:

- qaysi `region/colony/object` uchun yo'qlama yurishini belgilaydi
- prisoner assignment shu objectga bog'lanadi
- daily slotlar ham shu objectga bog'lanadi

Bir object scope bir marta yaratiladi:

```text
Unique(region, colony, object)
```

### `AttendanceDailySlot`

Bu eng muhim yangi model.

Vazifasi:

- sana saqlamaydi
- faqat har kuni takrorlanadigan vaqtni saqlaydi
- bir `AttendanceObject` uchun recurring attendance boshlanish nuqtasi bo'ladi

Muhim fieldlar:

- `attendance_object`
- `start_time`
- `duration_minutes`
- `time_type`
- `is_active`

Qoidalar:

- `time_type` avtomatik infer qilinadi
- `6 <= hour < 18` bo'lsa `day`
- aks holda `night`
- bitta object ichida bir xil `start_time` takrorlanmaydi

### `AttendanceTime`

Oldin session sifatida ishlatilgan bo'lsa, hozir occurrence sifatida ishlaydi.

Bu:

- slotning aniq bir kunga materialized ko'rinishi
- event matching uchun real window
- dashboard va history uchun asosiy jadval

Muhim fieldlar:

- `slot`
- `occurrence_date`
- `starts_at`
- `ends_at`
- `duration_minutes`
- `time_type`
- `status`
- `started_at`
- `finished_at`

Muhim constraint:

```text
Unique(slot, occurrence_date)
```

Demak bitta slot uchun bir kunda faqat bitta occurrence bo'ladi.

### `AttendanceTimeObject`

Generated occurrence qaysi `AttendanceObject` ga tegishli ekanini bog'laydi.

Daily slotdan occurrence yaratilganda shu link ham avtomatik yaratiladi.

### `AttendancePrisoner`

Mahkumning qaysi attendance objectga tegishli ekanini bildiradi.

Muhim fieldlar:

- `attendance_object`
- `prisoner`
- `faceid_identifier`
- `status`

`faceid_identifier` qurilmadan keladigan `employeeNo` bilan bog'lash uchun ishlatiladi.

Muhim constraint:

```text
Unique(attendance_object, prisoner)
```

### `AttendanceTimePrisoner`

Mahkumning aynan qaysi generated occurrence ichida tekshirilishini bog'laydi.

Bu row'lar slotdan occurrence yaratilganda avtomatik sync qilinadi.

### `FaceIDEvent`

Qurilmadan kelgan raw event audit izi.

Har doim ham attendance natijaga aylanmaydi, lekin event shu jadvalda saqlanadi.

Muhim fieldlar:

- `device`
- `attendance_time`
- `prisoner`
- `attendance_prisoner`
- `event_time`
- `employee_no`
- `serial_no`
- `current_verify_mode`
- `processing_status`
- `processing_note`
- `raw_payload`

Processing statuslar:

- `received`
- `accepted`
- `ignored`
- `duplicate`
- `unmatched`

Dedup:

```text
Unique(device, serial_no)
```

### `AttendanceRecord`

Bu yakuniy attendance natijasi.

Fieldlar:

- `attendance_time`
- `attendance_object`
- `attendance_prisoner`
- `prisoner`
- `device`
- `event`
- `status`
- `recorded_at`
- `note`

Status:

- `present`
- `missed`

Muhim constraint:

```text
Unique(attendance_time, prisoner)
```

Demak bitta prisoner bitta occurrence ichida faqat bir marta belgilanadi.

## Daily-slot modelning foydasi

Oldingi fikrda vaqtga sana bevosita bog'langan bo'lsa, hozirgi modelda:

- operator faqat recurring vaqt kiritadi
- tizim har kuni real occurrence yaratadi
- eventlar shu occurrence'ga tushadi
- kechagi va bugungi natijalar aralashmaydi

Qisqa oqim:

```text
AttendanceObject -> AttendanceDailySlot -> AttendanceTime -> AttendanceRecord
```

## Status va lifecycle

`AttendanceTime.status` real vaqtga qarab avtomatik o'zgaradi:

- `scheduled`
- `active`
- `finished`
- `canceled`

Hisoblash:

- `now < starts_at` -> `scheduled`
- `starts_at <= now < ends_at` -> `active`
- `now >= ends_at` -> `finished`

## Index va scalable jihatlar

Kodda performance uchun bir nechta indeks bor:

- `AttendanceTime(status, starts_at, ends_at)`
- `AttendanceTime(slot, occurrence_date)`
- `FaceIDEvent(processing_status, event_time)`
- `FaceIDEvent(employee_no, event_time)`
- `AttendanceRecord(attendance_time, status)`

Bu:

- active occurrence topishni
- dashboard statistik query'larni
- event audit qidiruvini

tezlashtiradi.

## Ko'p tillilik

Attendance uchun `apps/attendance/translation.py` qo'shilgan.

Tarjima qilingan asosiy maydonlar:

- `FaceIDDevice.device_name`
- `FaceIDDevice.device_type`
- `FaceIDEvent.processing_note`
- `AttendanceRecord.note`

Qolgan label va admin sarlavhalar `gettext_lazy` orqali ishlaydi.
