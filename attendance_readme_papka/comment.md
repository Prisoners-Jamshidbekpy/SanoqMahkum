# Attendance taktika va ishlash modeli

Bu fayl attendance modulining amaliy ishlash taktikasini tushuntiradi. Maqsad shuki, kodni o'qimasdan ham tizim qachon nima yaratishi, qachon event qabul qilishi va qachon `present/missed` yozishini aniq tushunish mumkin bo'lsin.

## 1. Asosiy g'oya

Attendance endi calendar-based qo'lda ochiladigan session emas.

Tizim 2 qatlamga bo'lingan:

1. `AttendanceDailySlot`
   Bu template. Unda faqat har kuni ishlaydigan vaqt saqlanadi:
   - qaysi `AttendanceObject` uchun
   - qaysi soatda boshlanishi
   - necha daqiqa davom etishi
   - aktiv yoki noaktivligi

2. `AttendanceTime`
   Bu real occurrence. Har bir slot uchun har kuni alohida row yaratiladi.

Masalan objectga quyidagi slotlar biriktirilgan bo'lsa:

- `02:00`
- `06:00`
- `18:00`

unda tizim har kuni shu object uchun 3 ta alohida `AttendanceTime` occurrence yaratadi.

## 2. Ishlash ketma-ketligi

### 2.1. Oldindan sozlanadigan narsalar

Attendance ishlashi uchun bazada quyidagilar bo'lishi kerak:

1. `AttendanceObject`
2. shu objectga tegishli `AttendanceDailySlot`
3. shu objectga biriktirilgan `AttendancePrisoner`
4. shu object hududidagi `FaceIDDevice`

Muhim mapping:

```text
Prisoner.face_employee_no == event.employeeNoString
```

### 2.2. Kunlik occurrence yaratish

Tizim `generate_daily_attendance_occurrences()` orqali bugungi kun uchun slotlardan `AttendanceTime` yaratadi.

Occurrence yaratilganda:

1. `starts_at` = bugungi sana + slot vaqti
2. `ends_at` = `starts_at + duration_minutes`
3. `AttendanceTimeObject` avtomatik yaratiladi
4. shu objectdagi aktiv mahkumlar uchun `AttendanceTimePrisoner` avtomatik yaratiladi

Shuning uchun operator har kuni yangi attendance session qo'lda ochmaydi.

### 2.3. Event kelganda nima bo'ladi

Webhook eventni qabul qiladi va faqat yengil tekshiruv qiladi:

1. bu successful face eventmi
2. `employeeNo` bormi
3. bazada shu `face_employee_no` bormi
4. device topildimi va aktivmi

Mos kelsa event worker'ga yuboriladi.

Worker ichida:

1. event vaqti bo'yicha kerakli kunning occurrence'lari yaratiladi
2. device qaysi objectga tegishli ekaniga qaraladi
3. aynan shu object uchun:
   - `starts_at <= event_time < ends_at`
   - bo'lgan `AttendanceTime` topiladi
4. shu occurrence ichida mos `AttendancePrisoner` topiladi
5. `AttendanceRecord(status="present")` yoziladi

### 2.4. 30 daqiqalik qoida

Hozirgi konfiguratsiyada har bir slot default `30` daqiqa.

Masalan slot `02:00` bo'lsa:

- `02:00:00` dan boshlab ochiladi
- `02:29:59` gacha event qabul qilinadi
- `02:30:00` dan keyin bu slot yopilgan deb hisoblanadi

`02:31` da kelgan event shu slotga tushmaydi.

## 3. Nima uchun ikki qatlam ishlatilgan

### Faqat slot saqlab qo'yilsa nima muammo bo'lardi

Agar faqat bitta recurring row bo'lsa:

- `FaceIDEvent` ni qaysi kun bilan bog'lash qiyin bo'ladi
- `AttendanceRecord` uniqueness chalkashadi
- dashboardda bugungi va kechagi natijani ajratish qiyinlashadi
- audit/history yomonlashadi

### Nega `AttendanceTime` qoldirilgan

`AttendanceTime` hozir occurrence sifatida ishlatiladi va quyidagilarni soddalashtiradi:

- event tarixini saqlash
- dashboard aggregation
- `present/missed` resultlarni alohida kun va alohida slotga bog'lash
- admin'da history ko'rish

## 4. Statuslar qanday ishlaydi

`AttendanceTime.status` hali ham mavjud:

- `scheduled`
- `active`
- `finished`
- `canceled`

Lekin endi bu status recurring template uchun emas, har kunlik occurrence uchun ishlaydi.

Status `sync_status()` bilan hisoblanadi:

- hozir `starts_at` dan oldin bo'lsa `scheduled`
- window ichida bo'lsa `active`
- `ends_at` dan o'tib ketgan bo'lsa `finished`

## 5. Missed yozish taktikasi

Occurrence tugagandan keyin `close_finished_sessions()` ishlaydi.

U:

1. shu occurrencega biriktirilgan prisoner'larni oladi
2. qaysilarida `AttendanceRecord` yo'qligini tekshiradi
3. yozilmaganlar uchun `status="missed"` record yaratadi

Shu bilan session yopilgach `pending` lar avtomatik `missed` ga aylanadi.

## 6. Device va object bog'lanishi

Tizim eventni bevosita prisoner orqali emas, avval device orqali toraytiradi.

Tartib:

1. `FaceIDDevice` topiladi
2. device qaysi `region/colony/object` ga tegishli ekani olinadi
3. aynan shu object uchun active occurrence topiladi
4. keyin prisoner assignment topiladi

Demak noto'g'ri objectdagi device event yuborsa, u boshqa object attendance'iga tushmaydi.

## 7. Admin nuqtai nazaridan

Admin'da endi ikki xil narsani alohida ko'rish kerak:

1. `AttendanceDailySlot`
   Bu konfiguratsiya:
   - qaysi object
   - qaysi vaqt
   - duration

2. `AttendanceTime`
   Bu generated history:
   - qaysi slotdan tug'ilgan
   - qaysi sana uchun
   - qachon boshlangan
   - qachon tugagan

Operator odatda slotlarni boshqaradi. `AttendanceTime` esa history va monitoring uchun.

`AttendanceObject` admin sahifasida mahkumlarni 2 xil usulda qo'shish mumkin:

1. inline orqali bittalab tanlab qo'shish
2. "Shu obyektga biriktirilgan barcha mahkumlarni qo'shish" tugmasi orqali shu objectga joylashtirilgan aktiv mahkumlarni birdaniga attendance'ga qo'shish

## 8. Dashboard mantig'i

Dashboard `AttendanceTime` occurrence'lar ustida ishlaydi.

Shuning uchun:

- `date=YYYY-MM-DD` berilsa shu kun occurrence'lari ko'rsatiladi
- `attendance_time=id` berilsa aniq occurrence ochiladi
- object-level statistikani ham
- prisoner-level statuslarni ham

shu generated occurrence'lar beradi.

## 9. Celery taktika

Celery attendance modulida 3 xil ishni bajaradi:

1. `generate_daily_attendance_occurrences_task`
   - slotlardan occurrence yaratish

2. `sync_attendance_windows_task`
   - statuslarni vaqtga qarab yangilash

3. `close_finished_attendance_windows_task`
   - tugagan occurrence'lar uchun `missed` yozish

Webhook esa faqat `process_faceid_event_task` ni queue'ga tashlaydi.

## 10. Muhim amaliy qoidalar

- slot bo'lmasa, occurrence yaratilmaydi
- occurrence bo'lmasa, event attendance'ga tushmaydi
- prisoner objectga biriktirilmagan bo'lsa, `UNMATCHED`
- event window'dan tashqarida bo'lsa, `IGNORED`
- bir prisoner bitta occurrence ichida bir marta `present` bo'ladi
- keyingi duplicate success event `DUPLICATE` sifatida qoladi

## 11. Real misol

Faraz qilamiz:

- `Object A`
- slotlar: `02:00`, `06:00`
- duration: `30`
- prisoner `P-100`
- device shu objectga tegishli

2026-04-25 kuni:

1. tizim `02:00-02:30` va `06:00-06:30` uchun 2 ta `AttendanceTime` yaratadi
2. `02:10` da `P-100` event yuboradi
3. worker `02:00` slot occurrence'ini topadi
4. `AttendanceRecord(present)` yozadi
5. agar `06:00` slotda event kelmasa, `06:30` dan keyin `missed` yoziladi

## 12. Xulosa

Bu attendance moduli quyidagi prinsipda ishlaydi:

- operator vaqt template biriktiradi
- tizim har kuni real occurrence yaratadi
- FaceID eventlar shu occurrence'lar ichida ishlanadi
- natija `present/missed` ko'rinishida saqlanadi
- dashboard va audit esa occurrence/history ustida ishlaydi

Qisqa qilib:

```text
DailySlot -> Daily AttendanceTime occurrence -> FaceID event matching -> AttendanceRecord
```
