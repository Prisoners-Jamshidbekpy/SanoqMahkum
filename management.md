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

### 6. Sentence_Term yaratish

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
