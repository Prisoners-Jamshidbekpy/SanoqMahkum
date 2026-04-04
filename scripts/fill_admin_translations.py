#!/usr/bin/env python3
"""Fill empty msgstr entries for Russian and Uzbek Cyrillic locales.

Run this after:
    python manage.py makemessages -l uz -l ru -l uz_CYrl

Important:
- Django runtime language code is ``uz-cyrl``.
- Canonical gettext locale directory is ``locale/uz_Cyrl``.
- If ``makemessages`` creates ``locale/uz_CYrl``, this script renames it automatically.
"""

from __future__ import annotations

import sys
from pathlib import Path

import polib

BASE_DIR = Path(__file__).resolve().parents[1]
LOCALE_DIR = BASE_DIR / "locale"

RU = {
    "O'zbekcha": "Узбекча",
    "Ўзбекча": "Узбекский (кириллица)",
    "Русский": "Русский",
    "GUIN": "ГУИН",
    "Erkak": "Мужчина",
    "Ayol": "Женщина",
    "Joylashuv va obyektlar": "Размещение и объекты",
    "Xodimlar": "Сотрудники",
    "Mahkumlar": "Заключённые",
    "Sanoq Mahkum": "Sanoq Mahkum",
    "Admin panelga xush kelibsiz!": "Добро пожаловать в панель администратора!",
    "Sanoq Mahkum © 2026": "Sanoq Mahkum © 2026",
    "Past": "Низкий",
    "O'rta": "Средний",
    "Yuqori": "Высокий",
    "Yaratilgan vaqti": "Дата создания",
    "Yangilangan vaqti": "Дата обновления",
    "Nomi": "Название",
    "Ism": "Имя",
    "Familiya": "Фамилия",
    "Otasining ismi": "Отчество",
    "To'liq ism": "Полное имя",
    "Jins": "Пол",
    "Tug'ilgan sana": "Дата рождения",
    "Fuqarolik": "Гражданство",
    "PINFL": "ПИНФЛ",
    "Passport seriya va raqami": "Серия и номер паспорта",
    "Tug'ilgan joyi": "Место рождения",
    "Millati": "Национальность",
    "Rasm": "Фото",
    "FaceID": "FaceID",
    "Barmoq izi": "Отпечаток пальца",
    "Doimiy yashash joyi": "Постоянное место жительства",
    "Ro'yxatdan o'tgan manzil": "Адрес регистрации",
    "Oxirgi yashash manzili": "Последний адрес проживания",
    "Telefon raqami": "Номер телефона",
    "Oila a'zolari haqidagi ma'lumotlar": "Сведения о членах семьи",
    "Favqulodda aloqada bo'ladigan shaxs": "Контакт для экстренной связи",
    "Mintaqa nomi": "Название региона",
    "Qo'shimcha ma'lumot": "Дополнительная информация",
    "GUIN turi": "Тип ГУИН",
    "Unikal ID": "Уникальный ID",
    "Mintaqa": "Регион",
    "Mintaqalar": "Регионы",
    "Viloyat nomi": "Название области",
    "Viloyat": "Область",
    "Viloyatlar": "Области",
    "Manzil koloniya nomi": "Название колонии-поселения",
    "Manzil koloniya": "Колония-поселение",
    "Manzil koloniyalar": "Колонии-поселения",
    "Shartnoma obyekti turi nomi": "Название типа объекта по договору",
    "Shartnoma obyekt turi": "Тип объекта по договору",
    "Shartnoma obyekt turlari": "Типы объектов по договору",
    "Obyektlar soni": "Количество объектов",
    "Shartnoma obyekti nomi": "Название объекта по договору",
    "Sig'im": "Вместимость",
    "Obyekt turi": "Тип объекта",
    "Shartnoma obyekt": "Объект по договору",
    "Shartnoma obyektlari": "Объекты по договору",
    "Super Admin": "Суперадминистратор",
    "Guin": "ГУИН",
    "Mintaqa Admin": "Администратор региона",
    "Kaloniya Admin": "Администратор колонии",
    "Inspektor": "Инспектор",
    "Manzil Koloniya": "Колония-поселение",
    "Oddiy Askar": "Рядовой",
    "Kichik Serjant": "Младший сержант",
    "Serjant": "Сержант",
    "Katta Serjant": "Старший сержант",
    "Leytinant": "Лейтенант",
    "Katta Leytinant": "Старший лейтенант",
    "Kapitan": "Капитан",
    "Mayor": "Майор",
    "Podpolkovnik": "Подполковник",
    "Polkovnik": "Полковник",
    "General Mayor": "Генерал-майор",
    "General Leytinant": "Генерал-лейтенант",
    "General Polkovnik": "Генерал-полковник",
    "Status": "Статус",
    "Bo'linma": "Подразделение",
    "Lavozim": "Должность",
    "Unvon": "Звание",
    "OneId ma'lumotlari": "Данные OneID",
    "Hodim": "Сотрудник",
    "Hodimlar": "Сотрудники",
    "Guruh": "Группа",
    "Guruh tarjimasi": "Перевод группы",
    "Guruh tarjimalari": "Переводы групп",
    "Nomi [uz]": "Название [uz]",
    "Nomi [uz-cyrl]": "Название [uz-cyrl]",
    "Nomi [ru]": "Название [ru]",
    "Bu lotin nomli guruh allaqachon mavjud.": (
        "Группа с таким названием на латинице уже существует."
    ),
    "Invalid role selected.": "Выбрана недопустимая роль.",
    "Invalid title selected.": "Выбрано недопустимое звание.",
    "Nogironlik turi": "Тип инвалидности",
    "Qo'shimcha ma'lumotlar": "Дополнительные сведения",
    "Nogironlik": "Инвалидность",
    "Nogironliklar": "Инвалидности",
    "Jazo boshlanish sanasi": "Дата начала наказания",
    "Qochish urinishlari soni": "Количество попыток побега",
    "Xavf darajasi": "Уровень опасности",
    "Psixologik baholash natijalari": "Результаты психологической оценки",
    "Tuman": "Район",
    "Koloniya": "Колония",
    "Obyekt": "Объект",
    "Mahkum statusi": "Статус заключённого",
    "Holati": "Состояние",
    "Mahkum": "Заключённый",
    "Tavsif": "Описание",
    "Jinoyat modda raqami": "Номер статьи преступления",
    "Jinoyat moddasi": "Статья преступления",
    "Jinoyat moddalari": "Статьи преступления",
    "Qaror qabul qilingan sana": "Дата вынесения решения",
    "Mahkum va Jinoyat moddasi": "Заключённый и статья преступления",
    "Mahkumlar va Jinoyat moddalari": "Заключённые и статьи преступления",
    "Jazo muddati (yil)": "Срок наказания (год)",
    "Masalan: 2": "Например: 2",
    "Jazo muddati (oy)": "Срок наказания (месяц)",
    "Masalan: 6": "Например: 6",
    "Jazo muddati (kun)": "Срок наказания (день)",
    "Masalan: 15": "Например: 15",
    "Jazo muddati (matn)": "Срок наказания (текст)",
    "Jazo muddati": "Срок наказания",
    "Jazo muddatlari": "Сроки наказания",
    "Kasallik nomi": "Название болезни",
    "Kasallik": "Болезнь",
    "Kasalliklar": "Болезни",
    "Diagnoz qilingan sana": "Дата постановки диагноза",
    "Mahkum va Kasallik": "Заключённый и болезнь",
    "Mahkumlar va Kasalliklar": "Заключённые и болезни",
    "Status nomi": "Название статуса",
    "Shaxsiy ma'lumotlar": "Личные данные",
    "Jazo / xavflilik": "Наказание / опасность",
    "Biometrik": "Биометрия",
    "Tizim": "Система",
    "Asosiy": "Основное",
    "Obyekt turlari": "Типы объектов",
    "Ruxsatlar": "Разрешения",
    "Muhim sanalar": "Важные даты",
    "Mahkum statuslar": "Статусы заключённых",
    "Mahkum statusi va Shartnoma obyekt turi": "Статус заключённого и тип объекта",
    "Mahkum statuslari va Shartnoma obyekt turlari": ("Статусы заключённых и типы объектов"),
}

UZ_CYRL = {
    "O'zbekcha": "Ўзбекча",
    "Ўзбекча": "Ўзбекча",
    "Русский": "Русча",
    "GUIN": "ГУИН",
    "Erkak": "Эркак",
    "Ayol": "Аёл",
    "Joylashuv va obyektlar": "Жойлашув ва объектлар",
    "Xodimlar": "Ходимлар",
    "Mahkumlar": "Маҳкумлар",
    "Sanoq Mahkum": "Sanoq Mahkum",
    "Admin panelga xush kelibsiz!": "Админ панелга хуш келибсиз!",
    "Sanoq Mahkum © 2026": "Sanoq Mahkum © 2026",
    "Past": "Паст",
    "O'rta": "Ўрта",
    "Yuqori": "Юқори",
    "Yaratilgan vaqti": "Яратилган вақти",
    "Yangilangan vaqti": "Янгиланган вақти",
    "Nomi": "Номи",
    "Ism": "Исм",
    "Familiya": "Фамилия",
    "Otasining ismi": "Отасининг исми",
    "To'liq ism": "Тўлиқ исм",
    "Jins": "Жинс",
    "Tug'ilgan sana": "Туғилган сана",
    "Fuqarolik": "Фуқаролик",
    "PINFL": "ПИНФЛ",
    "Passport seriya va raqami": "Паспорт серияси ва рақами",
    "Tug'ilgan joyi": "Туғилган жойи",
    "Millati": "Миллати",
    "Rasm": "Расм",
    "FaceID": "FaceID",
    "Barmoq izi": "Бармоқ изи",
    "Doimiy yashash joyi": "Доимий яшаш жойи",
    "Ro'yxatdan o'tgan manzil": "Рўйхатдан ўтган манзил",
    "Oxirgi yashash manzili": "Охирги яшаш манзили",
    "Telefon raqami": "Телефон рақами",
    "Oila a'zolari haqidagi ma'lumotlar": "Оила аъзолари ҳақидаги маълумотлар",
    "Favqulodda aloqada bo'ladigan shaxs": "Фавқулодда алоқага чиқиладиган шахс",
    "Mintaqa nomi": "Минтақа номи",
    "Qo'shimcha ma'lumot": "Қўшимча маълумот",
    "GUIN turi": "ГУИН тури",
    "Unikal ID": "Уникал ID",
    "Mintaqa": "Минтақа",
    "Mintaqalar": "Минтақалар",
    "Viloyat nomi": "Вилоят номи",
    "Viloyat": "Вилоят",
    "Viloyatlar": "Вилоятлар",
    "Manzil koloniya nomi": "Манзил колония номи",
    "Manzil koloniya": "Манзил колония",
    "Manzil koloniyalar": "Манзил колониялар",
    "Shartnoma obyekti turi nomi": "Шартнома объекти тури номи",
    "Shartnoma obyekt turi": "Шартнома объекти тури",
    "Shartnoma obyekt turlari": "Шартнома объекти турлари",
    "Obyektlar soni": "Объектлар сони",
    "Shartnoma obyekti nomi": "Шартнома объекти номи",
    "Sig'im": "Сиғим",
    "Obyekt turi": "Объект тури",
    "Shartnoma obyekt": "Шартнома объекти",
    "Shartnoma obyektlari": "Шартнома объектлари",
    "Super Admin": "Супер админ",
    "Guin": "ГУИН",
    "Mintaqa Admin": "Минтақа админи",
    "Kaloniya Admin": "Колония админи",
    "Inspektor": "Инспектор",
    "Manzil Koloniya": "Манзил колония",
    "Oddiy Askar": "Оддий аскар",
    "Kichik Serjant": "Кичик сержант",
    "Serjant": "Сержант",
    "Katta Serjant": "Катта сержант",
    "Leytinant": "Лейтенант",
    "Katta Leytinant": "Катта лейтенант",
    "Kapitan": "Капитан",
    "Mayor": "Майор",
    "Podpolkovnik": "Подполковник",
    "Polkovnik": "Полковник",
    "General Mayor": "Генерал-майор",
    "General Leytinant": "Генерал-лейтенант",
    "General Polkovnik": "Генерал-полковник",
    "Status": "Статус",
    "Bo'linma": "Бўлинма",
    "Lavozim": "Лавозим",
    "Unvon": "Унвон",
    "OneId ma'lumotlari": "OneID маълумотлари",
    "Hodim": "Ходим",
    "Hodimlar": "Ходимлар",
    "Guruh": "Гуруҳ",
    "Guruh tarjimasi": "Гуруҳ таржимаси",
    "Guruh tarjimalari": "Гуруҳ таржималари",
    "Nomi [uz]": "Номи [uz]",
    "Nomi [uz-cyrl]": "Номи [uz-cyrl]",
    "Nomi [ru]": "Номи [ru]",
    "Bu lotin nomli guruh allaqachon mavjud.": ("Бундай лотинча номли гуруҳ аллақачон мавжуд."),
    "Invalid role selected.": "Нотўғри роль танланди.",
    "Invalid title selected.": "Нотўғри унвон танланди.",
    "Nogironlik turi": "Ногиронлик тури",
    "Qo'shimcha ma'lumotlar": "Қўшимча маълумотлар",
    "Nogironlik": "Ногиронлик",
    "Nogironliklar": "Ногиронликлар",
    "Jazo boshlanish sanasi": "Жазо бошланиш санаси",
    "Qochish urinishlari soni": "Қочиш уринишлари сони",
    "Xavf darajasi": "Хавф даражаси",
    "Psixologik baholash natijalari": "Психологик баҳолаш натижалари",
    "Tuman": "Туман",
    "Koloniya": "Колония",
    "Obyekt": "Объект",
    "Mahkum statusi": "Маҳкум статуси",
    "Holati": "Ҳолати",
    "Mahkum": "Маҳкум",
    "Tavsif": "Тавсиф",
    "Jinoyat modda raqami": "Жиноят модда рақами",
    "Jinoyat moddasi": "Жиноят моддаси",
    "Jinoyat moddalari": "Жиноят моддалари",
    "Qaror qabul qilingan sana": "Қарор қабул қилинган сана",
    "Mahkum va Jinoyat moddasi": "Маҳкум ва жиноят моддаси",
    "Mahkumlar va Jinoyat moddalari": "Маҳкумлар ва жиноят моддалари",
    "Jazo muddati (yil)": "Жазо муддати (йил)",
    "Masalan: 2": "Масалан: 2",
    "Jazo muddati (oy)": "Жазо муддати (ой)",
    "Masalan: 6": "Масалан: 6",
    "Jazo muddati (kun)": "Жазо муддати (кун)",
    "Masalan: 15": "Масалан: 15",
    "Jazo muddati (matn)": "Жазо муддати (матн)",
    "Jazo muddati": "Жазо муддати",
    "Jazo muddatlari": "Жазо муддатлари",
    "Kasallik nomi": "Касаллик номи",
    "Kasallik": "Касаллик",
    "Kasalliklar": "Касалликлар",
    "Diagnoz qilingan sana": "Диагноз қилинган сана",
    "Mahkum va Kasallik": "Маҳкум ва касаллик",
    "Mahkumlar va Kasalliklar": "Маҳкумлар ва касалликлар",
    "Status nomi": "Статус номи",
    "Shaxsiy ma'lumotlar": "Шахсий маълумотлар",
    "Jazo / xavflilik": "Жазо / хавфлилик",
    "Biometrik": "Биометрик",
    "Tizim": "Тизим",
    "Asosiy": "Асосий",
    "Obyekt turlari": "Объект турлари",
    "Ruxsatlar": "Рухсатлар",
    "Muhim sanalar": "Муҳим саналар",
    "Mahkum statuslar": "Маҳкум статуслар",
    "Mahkum statusi va Shartnoma obyekt turi": "Маҳкум статуси ва шартнома объекти тури",
    "Mahkum statuslari va Shartnoma obyekt turlari": (
        "Маҳкум статуслари ва шартнома объекти турлари"
    ),
}

MULTI_RU = (
    (
        "Agar mahkum faol bo'lsa, bu maydon belgilangan bo'lishi kerak. Agar mahkum "
        "ozod qilingan yoki vafot etgan bo'lsa, bu maydon belgilanmagan bo'lishi kerak.",
        "Если заключённый активен, это поле должно быть отмечено. Если заключённый "
        "освобождён или умер, это поле не должно быть отмечено.",
    ),
    (
        "Masalan: Uzoq muddatli uchrashuvda, qidiruvda...",
        "Например: на длительном свидании, в розыске...",
    ),
)

MULTI_UZ_CYRL = (
    (
        "Agar mahkum faol bo'lsa, bu maydon belgilangan bo'lishi kerak. Agar mahkum "
        "ozod qilingan yoki vafot etgan bo'lsa, bu maydon belgilanmagan bo'lishi kerak.",
        "Агар маҳкум фаол бўлса, бу майдон белгиланган бўлиши керак. Агар маҳкум озод "
        "қилинган ёки вафот этган бўлса, бу майдон белгиланмаган бўлиши керак.",
    ),
    (
        "Masalan: Uzoq muddatli uchrashuvda, qidiruvda...",
        "Масалан: узоқ муддатли учрашувда, қидирувда...",
    ),
)

FORCE_SYNC_MSGIDS = {
    "Sanoq Mahkum",
    "Admin panelga xush kelibsiz!",
    "Sanoq Mahkum © 2026",
    "Guruh",
    "Guruh tarjimasi",
    "Guruh tarjimalari",
    "Nomi [uz]",
    "Nomi [uz-cyrl]",
    "Nomi [ru]",
    "Bu lotin nomli guruh allaqachon mavjud.",
    "Shaxsiy ma'lumotlar",
    "Jazo / xavflilik",
    "Biometrik",
    "Tizim",
    "Asosiy",
    "Obyekt turlari",
    "Lavozim",
    "Ruxsatlar",
    "Muhim sanalar",
}


def fill_po(path: Path, table: dict[str, str], multi: tuple[tuple[str, str], ...]) -> int:
    po = polib.pofile(path)
    filled = 0
    for entry in po:
        if not entry.msgid:
            continue

        if entry.msgid in table and (not entry.msgstr or entry.msgid in FORCE_SYNC_MSGIDS):
            entry.msgstr = table[entry.msgid]
            if "fuzzy" in entry.flags:
                entry.flags.remove("fuzzy")
            filled += 1
            continue

        for src, dst in multi:
            if entry.msgid == src and (not entry.msgstr or entry.msgid in FORCE_SYNC_MSGIDS):
                entry.msgstr = dst
                if "fuzzy" in entry.flags:
                    entry.flags.remove("fuzzy")
                filled += 1
                break

    po.save()
    return filled


def normalize_uz_cyrl_locale_dir() -> Path:
    canonical = LOCALE_DIR / "uz_Cyrl"
    legacy = LOCALE_DIR / "uz_CYrl"
    dir_names = {path.name for path in LOCALE_DIR.iterdir() if path.is_dir()}
    if "uz_CYrl" in dir_names and "uz_Cyrl" not in dir_names:
        temp = LOCALE_DIR / "__uz_cyrl_tmp__"
        legacy.rename(temp)
        temp.rename(canonical)
    return canonical


def main() -> None:
    ru_po = LOCALE_DIR / "ru" / "LC_MESSAGES" / "django.po"
    uz_cyrl_po = normalize_uz_cyrl_locale_dir() / "LC_MESSAGES" / "django.po"

    if not ru_po.is_file() or not uz_cyrl_po.is_file():
        print(
            "Run: python manage.py makemessages -l uz -l ru -l uz_CYrl",
            file=sys.stderr,
        )
        raise SystemExit(1)

    ru_count = fill_po(ru_po, RU, MULTI_RU)
    uz_cyrl_count = fill_po(uz_cyrl_po, UZ_CYRL, MULTI_UZ_CYRL)
    print(f"Filled {ru_count} Russian and {uz_cyrl_count} Uzbek Cyrillic entries.")


if __name__ == "__main__":
    main()
