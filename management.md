# Management Commands

Bu faylda projectdagi `common` va `prisoners` app management commandlarini ishlatish tartibi yozilgan.

## Umumiy tartib

`prisoners` commandlarini ishlatishdan oldin joylashuv va obyekt ma'lumotlari bazada bo'lishi kerak.

Tavsiya etilgan ketma-ketlik:

1. `Region`
2. `Province`
3. `Colony`
4. `ObjectType`
5. `Object`
6. `Disability`
7. `Disease`
8. `PrisonerStatus`
9. `CriminalArticle`
10. `Prisoner`
11. `Sentence_Term`

## Common app commandlari

### 1. Region yaratish

```bash
python manage.py add_fake_region 5
```

Bu command 5 ta fake `Region` yaratadi.

### 2. Province yaratish

Agar bitta region uchun province qo'shmoqchi bo'lsangiz:

```bash
python manage.py add_provinces --region-id 1
```

Yoki region `unique_id` orqali:

```bash
python manage.py add_provinces --region-unique-id 1
```

### 3. Colony yaratish

```bash
python manage.py add_fake_colonies 20
```

Bu command 20 ta fake `Colony` yaratadi.

Faqat bitta province uchun:

```bash
python manage.py add_fake_colonies 20 --province-id 3
```

### 4. Object type yaratish

```bash
python manage.py add_fake_objecttype 5
```

Bu command 5 ta fake `ObjectType` yaratadi.

### 5. Object yaratish

```bash
python manage.py add_fake_objects 30
```

Bu command 30 ta fake `Object` yaratadi.

Faqat bitta colony uchun:

```bash
python manage.py add_fake_objects 30 --colony-id 7
```

### 6. Excel orqali object import qilish

Default fayl:

```bash
python manage.py import_objects --dry-run
python manage.py import_objects
```

Agar boshqa fayl berilsa:

```bash
python manage.py import_objects --file path/to/object_import.xlsx
```

Default object type:

```bash
Shartnoma obyektida
```

Boshqa object type nomi berish mumkin:

```bash
python manage.py import_objects --object-type "Shartnoma obyektida"
```

## Prisoners app commandlari

Bu commandlar `Prisoner` yaratishdan oldin reference ma'lumotlarni tayyorlab beradi.

### 1. Disability yaratish

```bash
python manage.py add_fake_disabilities 10
```

### 2. Disease yaratish

```bash
python manage.py add_fake_diseases 15
```

### 3. PrisonerStatus yaratish

```bash
python manage.py add_fake_prisoner_statuses 8
```

### 4. CriminalArticle yaratish

```bash
python manage.py add_fake_criminal_articles 20
```

Start number bilan:

```bash
python manage.py add_fake_criminal_articles 20 --start-number 201
```

### 5. Prisoner yaratish

```bash
python manage.py add_fake_prisoners 50
```

Bu command:

- 50 ta `Prisoner` yaratadi
- mavjud `Object -> Colony -> Province -> Region` bog'lanishiga ulaydi
- `status`, `disability`, `danger_level` va boshqa maydonlarni to'ldiradi

Faqat bitta object uchun:

```bash
python manage.py add_fake_prisoners 20 --object-id 7
```

Sentence term bilan birga:

```bash
python manage.py add_fake_prisoners 50 --with-sentence-terms
```

### 6. Excel orqali prisoner import qilish

Tayyor excel fayl:

```bash
apps/prisoners/management/prisoners_import_TAYHU.xlsx
```

Default import:

```bash
python manage.py prisoners_import
```

Avval tekshirib ko'rish uchun:

```bash
python manage.py prisoners_import --dry-run
```

Boshqa fayl bilan:

```bash
python manage.py prisoners_import --file path/to/prisoners.xlsx
```

Agar workbook ichida boshqa sheet ishlatilsa:

```bash
python manage.py prisoners_import --sheet Prisoners
```

Bu command:

- `.xlsx` ichidagi `Prisoners` sheet'ni o'qiydi
- ikkinchi qatordagi field nomlari bo'yicha map qiladi
- `Region`, `Province`, `Colony`, `Object` ni nomi bo'yicha topadi
- `Prisoner` ni create yoki update qiladi
- `photo` yo'lini `MEDIA_ROOT` ichidan topib `photo` va `faceid_photo` ga biriktiradi
- mos `AttendanceObject` bo'lsa, avtomatik `AttendancePrisoner` ham yaratadi

Excel ichida ishlatilayotgan asosiy fieldlar:

- `last_name`
- `first_name`
- `father_name`
- `full_name`
- `gender`
- `birth_date`
- `date_of_sentencing`
- `photo`
- `region`
- `province`
- `colony`
- `place_object`
- `status`
- `face_employee_no`

Muhim qoidalar:

- `region`, `province`, `colony`, `place_object` bazada oldindan mavjud bo'lishi kerak
- `status` berilgan bo'lsa, shu nomdagi `PrisonerStatus` bazada oldindan mavjud bo'lishi kerak
- `photo` maydoni `media` ichidagi nisbiy yo'l bo'lishi kerak
- agar `photo` fayl topilmasa, prisoner baribir import qilinadi, lekin rasm bo'sh qoladi
- `AttendanceObject` topilsa attendance assignment avtomatik yaratiladi
- `face_employee_no` bo'lsa, u `Prisoner.face_employee_no` ga yoziladi

Rasm bo'yicha misol:

Excel ichida:

```text
prisoner/1
```

Tizim `MEDIA_ROOT` ichida quyidagilarni qidiradi:

- `prisoner/1`
- `prisoner/1.jpg`
- `prisoner/1.jpeg`
- `prisoner/1.png`
- `prisoner/1.webp`

Import tugagach command quyidagilarni chiqaradi:

- nechta prisoner yaratildi
- nechta prisoner update bo'ldi
- nechta attendance assignment yaratildi
- nechta row'da photo topilmadi

### 7. Excel orqali FaceID terminalga yuborish

Current prisoner excel'dagi ma'lumotlarni Hikvision FaceID terminalga yuborish uchun:

```bash
python manage.py prisoners_faceid_import --host 192.168.88.234 --password YOUR_PASSWORD
```

Default holatda command har bir prisoner'dan keyin `1` soniya kutadi.

Kerak bo'lsa o'zgartirish mumkin:

```bash
python manage.py prisoners_faceid_import \
  --host 192.168.88.234 \
  --password YOUR_PASSWORD \
  --sleep-seconds 2
```

`face_employee_no` oralig'i bo'yicha bo'lib yuborish ham mumkin.

Masalan `10` dan `20` gacha:

```bash
python manage.py prisoners_faceid_import \
  --host 192.168.88.234 \
  --password YOUR_PASSWORD \
  --image-root /code/media/photos/2026/03/14 \
  --face-employee-no-from 10 \
  --face-employee-no-to 20
```

Keyingi bo'lak:

```bash
python manage.py prisoners_faceid_import \
  --host 192.168.88.234 \
  --password YOUR_PASSWORD \
  --image-root /code/media/photos/2026/03/14 \
  --face-employee-no-from 21 \
  --face-employee-no-to 30
```

Agar rasmlar boshqa joyda bo'lsa:

```bash
python manage.py prisoners_faceid_import \
  --host 192.168.88.234 \
  --password YOUR_PASSWORD \
  --image-root /code/apps/prisoners/management
```

`.env` orqali ham berish mumkin:

```bash
HIK_HOST=192.168.88.234
HIK_USERNAME=admin
HIK_PASSWORD=YOUR_PASSWORD
HIK_HTTPS=0
HIK_FDID=1
HIK_BEGIN_TIME=2026-04-25T00:00:00
HIK_END_TIME=2036-04-24T23:59:59
```

Shunda command oddiy ko'rinishda ishlaydi:

```bash
python manage.py prisoners_faceid_import
```

Dry-run:

```bash
python manage.py prisoners_faceid_import --dry-run
```

Bu command `tests/HicvisionFaceID/faceidaddInfo.py` dagi qoidalar asosida ishlaydi va excel'dan quyidagi fieldlarni oladi:

- `full_name`
- `gender`
- `photo`
- `face_employee_no`

Qo'shimcha fieldlar (`status`, joylashuv va boshqalar) FaceID request uchun ishlatilmaydi.

Command oqimi:

1. excel'dagi row'larni o'qiydi
2. `face_employee_no` ni `employeeNo` sifatida yuboradi
3. `full_name` ni `name` sifatida yuboradi
4. `gender` ni `male/female/unknown` ga aylantiradi
5. `photo` yo'lidan rasmni `MEDIA_ROOT` ichidan topadi
6. avval `UserInfo` yaratadi
7. keyin `FaceDataRecord` orqali rasmni yuklaydi
8. keyingi prisoner'ga o'tishdan oldin default `1` soniya kutadi

Muhim qoidalar:

- `face_employee_no` bo'sh bo'lmasligi kerak
- `--face-employee-no-from` / `--face-employee-no-to` berilsa, faqat shu range ichidagi row'lar yuboriladi
- `photo` bo'lmasa yoki topilmasa, user info yuboriladi, lekin face upload skip qilinadi
- `photo` `media` ichidagi nisbiy yo'l bo'lishi kerak
- command rasmni bir nechta joydan qidiradi:
  - `MEDIA_ROOT`
  - excel fayl turgan papka
  - loyiha rooti
- agar kerak bo'lsa `--image-root` bilan aniq papkani berish mumkin
- terminalga ketma-ket katta yuk tushmasligi uchun default `--sleep-seconds 1.0`
- default excel fayl:

```bash
apps/prisoners/management/prisoners_import_TAYHU.xlsx
```

### 8. Sentence_Term yaratish

Agar alohida yaratmoqchi bo'lsangiz:

```bash
python manage.py add_fake_sentence_terms 50
```

Faqat bitta prisoner uchun:

```bash
python manage.py add_fake_sentence_terms 1 --prisoner-id 12
```

## Tavsiya etilgan to'liq oqim

Quyidagi ketma-ketlik odatda yetarli bo'ladi:

```bash
python manage.py add_fake_region 5
python manage.py add_provinces --region-id 1
python manage.py add_fake_colonies 20
python manage.py add_fake_objecttype 5
python manage.py add_fake_objects 30

python manage.py add_fake_disabilities 10
python manage.py add_fake_diseases 15
python manage.py add_fake_prisoner_statuses 8
python manage.py add_fake_criminal_articles 20

python manage.py add_fake_prisoners 50 --with-sentence-terms
```

## Muhim eslatma

Hozircha alohida command yozilmagan modellar:

- `PrisonerDisease`
- `PrisonerArticle`

Shuning uchun `Disease` va `CriminalArticle` reference sifatida yaratiladi, lekin ular avtomatik ravishda `Prisoner`larga bog'lanmaydi.
