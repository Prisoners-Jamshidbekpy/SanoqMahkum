# Joylashuv zanjiri: django-autocomplete-light (DAL)

Bu modul admin panelda **mintaqa → viloyat → koloniya → shartnoma obyekti** (yoki qisqaroq zanjir) tanlashni **Select2 + AJAX** orqali boshqaradi. **Jazzmin** bu funksiyani bermaydi — faqat admin “skin”. Zanjir: **DAL** `ModelSelect2` widgetlari va pastdagi JSON endpointlar.

Paket: `django-autocomplete-light` (`dal`, `dal_select2` — `INSTALLED_APPS`da, `pyproject.toml`da).

---

## Qanday ishlaydi (qisqa)

1. **Formada** maydonlar `dal_select2.widgets.ModelSelect2` bilan render qilinadi.
2. Har bir widgetda:
   - `url` — qaysi endpointdan variantlar kelishini ko‘rsatadi (`reverse_lazy("common_autocomplete:…")`);
   - `forward` — forma boshqa maydonlaridan qaysi qiymatlar yuborilishini (masalan viloyat tanlanganda koloniyalar filtrlansin).
3. Foydalanuvchi yozganda yoki ochganda brauzer **GET** bilan shu URLga so‘rov yuboradi; server **JSON** qaytaradi (Select2 formatida).
4. `views.py` dagi klasslar querysetni:
   - forward bo‘yicha toraytiradi;
   - matn bo‘yicha qidiradi (`get_search_results`);
   - **`scopes.py`** orqali foydalanuvchi roliga mos **admin bilan bir xil** ma’lumot doirasini qo‘llaydi (`scope_queryset_for_model`).

**Session / cookie:** admin foydalanuvchisi tizimga kirgan bo‘lishi kerak (`is_staff`); endpointlar staff bo‘lmaganiga bo‘sh ro‘yxat qaytaradi.

---

## Fayl tuzilishi

| Fayl | Vazifasi |
|------|----------|
| `urls.py` | Barcha autocomplete yo‘llari; `app_name = "common_autocomplete"`. |
| `views.py` | `Select2QuerySetView` — `region`, `province`, `colony`, `contract-object`. |
| `scopes.py` | `autocomplete_scope` — `apps.employes.admin_role_scope.scope_queryset_for_model` chaqiruvi. |
| `forms.py` | Umumiy widget factorylar va **Employe / Prisoner / FaceIDDevice / AttendanceObject** uchun `ModelForm`lar. |

Asosiy URL ulash: `core/urls.py` ichidagi `i18n_patterns` dan keyin:

```python
path("autocomplete/", include("apps.common.autocomplete.urls")),
```

**Haqiqiy yo‘l** til prefiksiga bog‘liq, masalan:
`/uz/autocomplete/region/`, `/uz/autocomplete/province/` va hokazo.

---

## URL nomlari (`reverse`)

| Nom | Path |
|-----|------|
| `common_autocomplete:region` | `…/autocomplete/region/` |
| `common_autocomplete:province` | `…/autocomplete/province/` |
| `common_autocomplete:colony` | `…/autocomplete/colony/` |
| `common_autocomplete:contract-object` | `…/autocomplete/contract-object/` |

Widgetlarda `reverse_lazy("common_autocomplete:region")` kabi ishlatiladi.

---

## Forward zanjirlari

**To‘liq (mintaqa → viloyat → koloniya → obyekt)** — `forms.py` → `widgets_region_province_colony_object()`:

- `province` → `forward=["region"]`
- `colony` → `forward=["region", "province"]`
- `object` (yoki `place_object`) → `forward=["region", "province", "colony"]`

**Qisqa (viloyatsiz)** — `widgets_region_colony_object()`:

- `colony` → `forward=["region"]`
- `object` → `forward=["region", "colony"]`

`views.py` ichidagi `filter_queryset` shu kalitlarga qarab `forwarded` dictdan PK o‘qiydi.

---

## Qayerda ulangan (admin)

| App | ModelAdmin | Form klassi |
|-----|------------|-------------|
| `employes` | `EmployeAdmin` | `EmployeAutocompleteChangeForm` |
| `prisoners` | `PrisonerAdmin` | `PrisonerAutocompleteForm` |
| `attendance` | `FaceIDDeviceAdmin` | `FaceIDDeviceAutocompleteForm` |
| `attendance` | `AttendanceObjectAdmin` | `AttendanceObjectAutocompleteForm` |

**Eslatma:** `Employe` qo‘shish formasi (`EmployeCreationForm`) hali asosan `phone` maydoni; manzil DAL asosan **o‘zgartirish (change)** formasida.

---

## Yangi ModelAdmin ga qo‘shish

1. Agar maydon nomlari **region / province / colony / object** (yoki obyekt `place_object`) bo‘lsa — `forms.py` dagi tayyor factorydan foydalaning yoki yangi `ModelForm` yarating va `Meta.widgets` ga shu dictni qo‘ying.
2. `ModelAdmin.form = SizningForm`.
3. Yangi **endpoint** faqat yangi filtrlash qoidasi kerak bo‘lsa yoziladi; aks holda mavjud `common_autocomplete:*` URL lar qaytadan ishlatiladi.
4. `manage.py check` va brauzerda forma + Network (autocomplete GET) ni tekshiring.

---

## Olib tashlash (to‘liq chiqarish)

Quyidagilarni ketma-ket bajaring; har bir qadamdan keyin loyiha yig‘ilishi va admin ochilishi kerak.

1. **`core/urls.py`** — `path("autocomplete/", include("apps.common.autocomplete.urls")),` qatorini o‘chiring.

2. **Admin integratsiyasi** — quyidagilarni eski holatga qaytaring:
   - `apps/employes/admin.py`: `form = EmployeAutocompleteChangeForm` o‘rniga oddiy `UserChangeForm` asosidagi forma (yoki faqat `form` qatorini olib tashlang, standart forma qaytadi).
   - `apps/prisoners/admin.py`: `PrisonerAdmin` dan `form = PrisonerAutocompleteForm` ni oling.
   - `apps/attendance/admin.py`: `FaceIDDeviceAdmin` / `AttendanceObjectAdmin` dan tegishli `form = ...` ni oling.

3. **(Ixtiyoriy)** `apps/common/autocomplete/` butun papkani o‘chiring.

4. **Sozlamalar va paket:**
   - `core/settings/base.py` dan `'dal'` va `'dal_select2'` ni `INSTALLED_APPS` dan chiqaring.
   - `pyproject.toml` / lock fayldan `django-autocomplete-light` ni olib tashlang va `uv sync` / `pip install`.

5. **Tekshiruv:** `python manage.py check`, admin sahifalarida manzil maydonlari oddiy `<select>` yoki `autocomplete_fields` bo‘yicha Django standart xatti-harakatga qaytadi.

Agar zanjirni boshqa usulda (masalan, qayta `django-smart-selects`) qayta qurmoqchi bo‘lsangiz, alohida migratsiya va maydon turlari rejasi kerak bo‘ladi — bu README faqat **DAL modulini** qamrab oladi.

---

## Foydali havolalar

- [django-autocomplete-light hujjatlari](https://django-autocomplete-light.readthedocs.io/)
- Loyihadagi rol kesimi: `apps/employes/admin_role_scope.py` (`scope_queryset_for_model`)
