# Attendance taktika va ishlash modeli

Bu hujjat hozirgi `attendance` modulining amaliy ishlashini tushuntiradi. Maqsad: kodni o'qimasdan ham qaysi row qachon yaratilishi, FaceID event qayerga tushishi va dashboard nimadan o'qishini aniq ko'rish.

## 1. Asosiy g'oya

Attendance endi eski `AttendanceDailySlot -> AttendanceTime` sxemasida emas.

Hozir modul 4 asosiy qatlam bilan ishlaydi:

1. `AttendenceTimeSlot`
   Bu vaqt template'i. Unda faqat:
   - qaysi tur (`day` yoki `night`)
   - qaysi soatda boshlanishi
   - qancha davom etishi
   - aktivligi
   saqlanadi.

2. `AttendanceObject`
   Bu yo'qlama scope'i:
   - qaysi `region`
   - qaysi `colony`
   - qaysi `object`
   uchun attendance yurishini belgilaydi.

3. `AttendanceObjectRecord`
   Bu real kunlik yo'qlama sessiyasi:
   - qaysi object
   - qaysi slot
   - qaysi sana
   - qachon boshlandi
   - qachon tugaydi
   - nechta mahkum bor
   - nechta `present/missed`

4. `AttendanceRecord`
   Bu mahkumning aniq bir sessiyadagi holati:
   - `present`
   - `missed`
   - vaqt va izoh bilan

Qisqa oqim:

```text
AttendanceObject + AttendenceTimeSlot -> AttendanceObjectRecord -> AttendanceRecord
```

## 2. Oldindan bo'lishi kerak bo'lgan narsalar

Attendance ishlashi uchun bazada quyidagilar bo'lishi kerak:

1. `AttendanceObject`
2. shu objectga biriktirilgan kamida bitta `AttendenceTimeSlot`
3. shu object joylashuviga mos `Prisoner` lar
4. shu object hududidagi `FaceIDDevice`

Muhim mapping:

```text
Prisoner.face_employee_no == event.employeeNoString
```

## 3. Kunlik row'lar qanday yaratiladi

`generate_daily_attendance_occurrences()` har bir aktiv `AttendanceObject` va uning aktiv `AttendenceTimeSlot` lari uchun `AttendanceObjectRecord` yaratadi.

Yaratishda:

1. `started_at = sana + slot.start_time`
2. `finished_at = started_at + slot.during_time`
3. shu sana uchun `AttendancePrisoner` lar sync qilinadi
4. `total_prisoners`, `present_count`, `missed_count` qayta hisoblanadi

Demak operator har kuni qo'lda session ochmaydi.

## 4. Mahkum assignment qanday ishlaydi

`assign_object_prisoners_from_placement()` yoki `sync_attendance_prisoners()` quyidagi prisoner'larni shu objectning bugungi attendance'iga biriktiradi:

- `active_prisoner=True`
- `region == attendance_object.region`
- `colony == attendance_object.colony`
- `place_object == attendance_object.object`

Natija `AttendancePrisoner` jadvaliga yoziladi.

Muhim farq:

- assignment endi kunlik (`date` bilan)
- yani bir mahkum bugun va ertaga alohida row bo'lishi mumkin

## 5. Event kelganda nima bo'ladi

Webhook faqat yengil tekshiruv qiladi:

1. payload parse bo'ladi
2. `employee_no` borligi tekshiriladi
3. bazada shunday `Prisoner.face_employee_no` borligi tekshiriladi
4. device topiladi va aktivligi tekshiriladi

Mos kelsa event Celery task orqali worker'ga yuboriladi.

Worker ichida `process_faceid_event()` quyidagini qiladi:

1. `FaceIDEvent` ga raw payload yozadi
2. device health'ni update qiladi
3. event vaqti uchun mos `AttendanceObjectRecord` ni topadi
4. shu sessiya ichida mos `AttendancePrisoner` ni topadi
5. `AttendanceRecord(status="present")` yozadi yoki mavjud `missed` row'ni `present` ga aylantiradi

## 6. 30 daqiqalik yoki custom duration qoidasi

Har bir slotning o'z `during_time` maydoni bor.

Masalan slot:

- `start_time = 02:00`
- `during_time = 00:30:00`

bo'lsa window:

- `02:00:00` dan ochiladi
- `02:30:00` gacha davom etadi

Event faqat:

```text
started_at <= event_time <= finished_at
```

oralig'ida shu sessiyaga tushadi.

## 7. Statuslar qanday ishlaydi

`AttendanceObjectRecord.status` quyidagi qiymatlardan birini oladi:

- `scheduled`
- `active`
- `finished`
- `canceled`

`sync_status()` qoidasi:

- `now < started_at` bo'lsa `scheduled`
- `started_at <= now < finished_at` bo'lsa `active`
- `now >= finished_at` bo'lsa `finished`

Frontend monitor uchun ham aynan shu statusdan foydalaniladi.

## 8. Missed yozish taktikasi

`close_finished_sessions()` yoki `finalize_attendance_session()` tugagan `AttendanceObjectRecord` larni yopadi.

Keyin `create_missed_records_for_finished_session()`:

1. shu sana va object uchun barcha `AttendancePrisoner` larni oladi
2. qaysilarida hali `AttendanceRecord` yo'qligini tekshiradi
3. yo'q bo'lsa `status="missed"` yozadi

Shu bilan:

- active paytda record yo'q bo'lsa `pending`
- session tugagach record yo'q bo'lsa `missed`

bo'ladi.

## 9. Mobile compare qanday ulanadi

`attendance_camera` app ham shu attendance oqimidan foydalanadi.

**So‘rov formatlari** (hozirgi kod): `POST .../attendance-camera/compare/` — asosan JSON
`{ "prisoner_id", "images" }` (har bir element HTTPS URL yoki `data:image/...;base64,...`),
yoki eski `{ "<prisoner_id>": [ ...3+ url... ] }`, yoki `multipart/form-data` (`prisoner_id` + 3 ta fayl).
Batafsil: `attendance_readme_papka/attendance_camera.md`.

`mark_prisoner_present_via_mobile()`:

1. prisoner uchun joriy `AttendanceObjectRecord` ni topadi
2. mos `AttendancePrisoner` ni topadi
3. `upsert_present_attendance_record()` ni chaqiradi

Demak FaceID qurilmasi ham, mobil compare ham bir xil natija jadvaliga yozadi.

## 10. Device va object bog'lanishi

Tizim eventni to'g'ridan-to'g'ri prisoner orqali emas, avval device orqali toraytiradi.

Tartib:

1. `FaceIDDevice` topiladi
2. device'ning `region/colony/object` maydonlari olinadi
3. aynan shu scope uchun mos `AttendanceObjectRecord` topiladi
4. keyin prisoner assignment topiladi

Shu sabab boshqa objectdagi qurilma boshqa object attendance'iga yozib yubormaydi.

## 11. Admin nuqtai nazaridan

Admin'da endi alohida ko'rinadigan asosiy narsalar:

1. `AttendenceTimeSlot`
   Bu vaqt template'i

2. `AttendanceObject`
   Bu attendance scope'i

3. `AttendanceObjectRecord`
   Bu real kunlik sessiya tarixi

4. `AttendanceRecord`
   Bu mahkumning sessiyadagi natijasi

`AttendanceObject` admin sahifasida "shu obyektga biriktirilgan mahkumlarni bugungi sanoqqa sinxronlash" action'i bor.

## 12. Dashboard mantig'i

Dashboard endi `AttendanceObjectRecord` ustida ishlaydi.

Object-level:

- har bir row bitta sessiya
- `Faol/Yakunlangan`
- sana
- vaqt oralig'i
- `present/pending/missed`
- `0/88` kabi progress

Prisoner-level:

- faqat `INSPEKTOR` va `SUPERADMIN` uchun ochiq
- kim `present`
- kim `pending`
- kim `missed`

## 13. Celery taktika

Celery attendance modulida 4 ta asosiy ish bor:

1. `generate_daily_attendance_occurrences_task`
2. `sync_attendance_windows_task`
3. `close_finished_attendance_windows_task`
4. `process_faceid_event_task`

Webhook esa faqat task'ni queue'ga tashlaydi.

## 14. Muhim amaliy qoidalar

- slot bo'lmasa sessiya yaratilmaydi
- sessiya bo'lmasa event attendance'ga tushmaydi
- prisoner object scope'ga tushmasa record yozilmaydi
- bitta prisoner bitta sessiya ichida bitta yakuniy row'ga ega bo'ladi
- `missed` row keyinroq `present` ga aylanishi mumkin
- `FaceIDEvent` faqat raw audit log, attendance business holati unda saqlanmaydi

## 15. Real misol

Faraz qilamiz:

- `Object A`
- slotlar: `02:00`, `06:00`
- duration: `30 daqiqa`
- prisoner `P-100`
- device shu objectga tegishli

2026-04-25 kuni:

1. tizim `02:00-02:30` va `06:00-06:30` uchun 2 ta `AttendanceObjectRecord` yaratadi
2. `02:10` da `P-100` event yuboradi
3. worker `02:00` sessiyasini topadi
4. `AttendanceRecord(present)` yozadi
5. agar `06:00` slotda event kelmasa, session yopilganda `missed` yoziladi

## 16. Xulosa

Hozirgi attendance moduli quyidagi prinsipda ishlaydi:

- operator scope va vaqt template'ni sozlaydi
- tizim kunlik sessiyani o'zi yaratadi
- FaceID va mobil compare bir xil result qatlamiga yozadi
- dashboard sessiya summary ustida ishlaydi
- raw event audit `FaceIDEvent` da alohida saqlanadi
