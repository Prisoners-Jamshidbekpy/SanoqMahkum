from __future__ import annotations

from faker import Faker

from apps.prisoners.choices import DangerLevel

FIRST_NAMES = [
    ("Ali", "Али", "Али"),
    ("Vali", "Вали", "Вали"),
    ("Sardor", "Сардор", "Сардор"),
    ("Jasur", "Жасур", "Жасур"),
    ("Dilshod", "Дилшод", "Дильшод"),
    ("Madina", "Мадина", "Мадина"),
    ("Zilola", "Зилола", "Зилола"),
    ("Nargiza", "Наргиза", "Наргиза"),
]
LAST_NAMES = [
    ("Karimov", "Каримов", "Каримов"),
    ("Saidov", "Саидов", "Саидов"),
    ("Ismoilov", "Исмоилов", "Исмаилов"),
    ("Tursunov", "Турсунов", "Турсунов"),
    ("Rasulov", "Расулов", "Расулов"),
]
FATHER_NAMES = [
    ("Anvarovich", "Анварович", "Анварович"),
    ("Botirovich", "Ботирович", "Батырович"),
    ("Sherzodovich", "Шерзодович", "Шерзодович"),
    ("Akmalovna", "Акмаловна", "Акмаловна"),
]
CITY_NAMES = [
    ("Toshkent", "Тошкент", "Ташкент"),
    ("Samarqand", "Самарқанд", "Самарканд"),
    ("Buxoro", "Бухоро", "Бухара"),
    ("Andijon", "Андижон", "Андижан"),
    ("Namangan", "Наманган", "Наманган"),
]
DISABILITY_TEMPLATES = [
    ("1-guruh nogironligi", "1-гуруҳ ногиронлиги", "Инвалидность 1 группы"),
    ("2-guruh nogironligi", "2-гуруҳ ногиронлиги", "Инвалидность 2 группы"),
    ("Ko'rish bo'yicha nogironlik", "Кўриш бўйича ногиронлик", "Инвалидность по зрению"),
    ("Eshitish bo'yicha nogironlik", "Эшитиш бўйича ногиронлик", "Инвалидность по слуху"),
    ("Harakatlanish cheklovi", "Ҳаракатланиш чеклови", "Ограничение подвижности"),
]
DISEASE_TEMPLATES = [
    ("Sil", "Сил", "Туберкулёз"),
    ("Qandli diabet", "Қандли диабет", "Сахарный диабет"),
    ("Gipertoniya", "Гипертония", "Гипертония"),
    ("Bronxial astma", "Бронхиал астма", "Бронхиальная астма"),
    ("Gepatit", "Гепатит", "Гепатит"),
]
STATUS_TEMPLATES = [
    ("Joyida", "Жойида", "На месте"),
    ("Uzoq muddatli uchrashuvda", "Узоқ муддатли учрашувда", "На длительном свидании"),
    ("Qisqa muddatli uchrashuvda", "Қисқа муддатли учрашувда", "На краткосрочном свидании"),
    ("Tibbiy ko'rikda", "Тиббий кўрикда", "На медицинском осмотре"),
    ("Qidiruvda", "Қидирувда", "В розыске"),
]
ARTICLE_DESCRIPTIONS = [
    (
        "Jamoat tartibini buzish bilan bog'liq holat.",
        "Жамоат тартибини бузиш билан боғлиқ ҳолат.",
        "Ситуация, связанная с нарушением общественного порядка.",
    ),
    (
        "Mulkka zarar yetkazish bilan bog'liq holat.",
        "Мулкка зарар етказиш билан боғлиқ ҳолат.",
        "Ситуация, связанная с причинением имущественного ущерба.",
    ),
    (
        "Firibgarlik alomatlari mavjud holat.",
        "Фирибгарлик аломатлари мавжуд ҳолат.",
        "Ситуация с признаками мошенничества.",
    ),
    (
        "Noqonuniy muomala bilan bog'liq holat.",
        "Ноқонуний муомала билан боғлиқ ҳолат.",
        "Ситуация, связанная с незаконным оборотом.",
    ),
]
PSYCHOLOGICAL_EVALUATIONS = [
    (
        "Ruhiy holati barqaror, ijtimoiy moslashuvi qoniqarli.",
        "Руҳий ҳолати барқарор, ижтимоий мослашуви қониқарли.",
        "Психологическое состояние стабильное, социальная адаптация удовлетворительная.",
    ),
    (
        "Doimiy psixologik kuzatuv tavsiya etiladi.",
        "Доимий психологик кузатув тавсия этилади.",
        "Рекомендуется постоянное психологическое наблюдение.",
    ),
    (
        "Stressga moyilligi kuzatilgan, profilaktik suhbat zarur.",
        "Стрессга мойиллиги кузатилган, профилактик суҳбат зарур.",
        "Наблюдается склонность к стрессу, требуется профилактическая беседа.",
    ),
]

CYRILLIC_DIGRAPHS = {
    "sh": "ш",
    "ch": "ч",
    "yo": "ё",
    "yu": "ю",
    "ya": "я",
    "o'": "ў",
    "g'": "ғ",
}
CYRILLIC_CHARS = {
    "a": "а",
    "b": "б",
    "d": "д",
    "e": "е",
    "f": "ф",
    "g": "г",
    "h": "ҳ",
    "i": "и",
    "j": "ж",
    "k": "к",
    "l": "л",
    "m": "м",
    "n": "н",
    "o": "о",
    "p": "п",
    "q": "қ",
    "r": "р",
    "s": "с",
    "t": "т",
    "u": "у",
    "v": "в",
    "x": "х",
    "y": "й",
    "z": "з",
    "'": "ъ",
}


def create_fake(seed: int) -> Faker:
    fake = Faker()
    fake.seed_instance(seed)
    return fake


def create_localized_fakes(seed: int) -> tuple[Faker, Faker]:
    fake = Faker()
    fake.seed_instance(seed)
    fake_ru = Faker("ru_RU")
    fake_ru.seed_instance(seed)
    return fake, fake_ru


def get_indexed_triplet(values: list[tuple[str, str, str]], index: int) -> tuple[str, str, str]:
    return values[index % len(values)]


def translated_fields(field_name: str, uz: str, uz_cyrl: str, ru: str) -> dict[str, str]:
    return {
        field_name: uz,
        f"{field_name}_uz": uz,
        f"{field_name}_uz_cyrl": uz_cyrl,
        f"{field_name}_ru": ru,
    }


def build_unique_phone(index: int) -> str:
    return f"+99890{1000000 + index:07d}"


def build_unique_pinfl(index: int) -> str:
    return f"{40000000000000 + index:014d}"


def build_identity(index: int) -> dict[str, str]:
    first_name, _first_name_cyrl, _first_name_ru = get_indexed_triplet(FIRST_NAMES, index)
    last_name, _last_name_cyrl, _last_name_ru = get_indexed_triplet(LAST_NAMES, index)
    father_name, _father_name_cyrl, _father_name_ru = get_indexed_triplet(FATHER_NAMES, index)
    full_name = f"{last_name} {first_name} {father_name}"
    return {
        "first_name": first_name,
        "last_name": last_name,
        "father_name": father_name,
        "full_name": full_name,
    }


def build_birthplace(index: int) -> str:
    uz, _uz_cyrl, _ru = get_indexed_triplet(CITY_NAMES, index)
    return uz


def build_term_text(index: int, years: int, months: int, days: int) -> tuple[str, str, str]:
    uz = f"{years} yil {months} oy {days} kun"
    uz_cyrl = f"{years} йил {months} ой {days} кун"
    ru = f"{years} лет {months} месяцев {days} дней"
    return uz, uz_cyrl, ru


def pick_danger_level(index: int) -> str:
    danger_levels = [DangerLevel.LOW, DangerLevel.MEDIUM, DangerLevel.HIGH]
    return danger_levels[index % len(danger_levels)]


def latin_to_uz_cyrillic(text: str) -> str:
    result: list[str] = []
    index = 0
    while index < len(text):
        two_chars = text[index : index + 2]
        lowered = two_chars.lower()
        if lowered in CYRILLIC_DIGRAPHS:
            converted = CYRILLIC_DIGRAPHS[lowered]
            if two_chars[:1].isupper():
                converted = converted.capitalize()
            result.append(converted)
            index += 2
            continue

        char = text[index]
        lowered_char = char.lower()
        converted_char = CYRILLIC_CHARS.get(lowered_char, char)
        if char.isupper() and converted_char.isalpha():
            converted_char = converted_char.upper()
        result.append(converted_char)
        index += 1

    return "".join(result)


def build_three_language_label(
    prefix_uz: str,
    prefix_ru: str,
    core_uz: str,
    core_ru: str,
    index: int,
) -> tuple[str, str, str]:
    uz = f"{prefix_uz} {core_uz} {index}"
    uz_cyrl = latin_to_uz_cyrillic(uz)
    ru = f"{prefix_ru} {core_ru} {index}"
    return uz, uz_cyrl, ru
