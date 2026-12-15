#!/usr/bin/env python3
"""
Сборщик полного русского словаря начальных форм (лемм) для игры «Слова».
Источник: официальный морфологический словарь OpenCorpora (через pymorphy3-dicts-ru)
+ дополнительный список стран, столиц и городов.

Запуск локально:
    pip install pymorphy3 pymorphy3-dicts-ru
    python tools/build_dict.py

Результат: data/words.txt (~180 000 – 230 000 проверенных русских слов в начальной форме).
"""

import os
import re
import sys
from pathlib import Path

try:
    import pymorphy3
except ImportError:
    print("Ошибка: не установлен pymorphy3. Выполните: pip install pymorphy3 pymorphy3-dicts-ru")
    sys.exit(1)

# Допустимые части речи в начальной форме (как в правилах игры):
# NOUN — существительные (включая города, страны и pluralia tantum вроде «ножницы», «очки»)
# INFN — глаголы в начальной форме (инфинитив: «бегать», «читать»)
# ADJF — полные прилагательные (м.р. ед.ч. им.п.: «большой», «добрый», «первый»)
# NUMR — числительные («два», «десять», «сто»)
# NPRO — местоимения («он», «она», «мы», «кто», «никто»)
ALLOWED_POS = {"NOUN", "INFN", "ADJF", "NUMR", "NPRO"}

# Исключаем личные имена, фамилии, отчества, аббревиатуры и искажённые/ошибочные формы.
# При этом слова, у которых есть географический разбор (Geox, например «Владимир», «Киров»),
# сохраняются, потому что мы проверяем все разборы слова.
FORBIDDEN_GRAMMEMES = {"Name", "Surn", "Patr", "Abbr", "Init", "Erro", "Dist", "Infr", "Slng", "Arch"}

# Разрешаем только русские буквы (и одиночный дефис внутри составных слов/городов)
WORD_RE = re.compile(r"^[а-я]+(?:-[а-я]+)*$")
MIN_LEN = 2

# Базовый список стран, столиц, крупных городов и базовых местоимений,
# которые гарантированно попадут в словарь даже при редких тегах в корпусе
EXTRA_GEO_AND_CORE = """
абхазия австралия австрия азербайджан албания алжир алматы амстердам ангола андорра анкара антарктида
аргентина армения астана астрахань афины афганистан ашхабад
багамы багдад баку бангкок бангладеш барбадос барнаул барселона бахрейн беларусь белгород белград
белиз белоруссия бельгия бенин берлин берн биробиджан бишкек благовещенск болгария боливия босния
ботсвана бразилиа бразилия братислава бремен брянск будапешт бутан бухарест буэнос-айрес
вадуц варшава ватикан великобритания вена венгрия венесуэла венеция вильнюс виндхук владивосток
владикавказ владимир волгоград вологда воронеж вьетнам
габон гавана гаити гайана гамбия гамбург гана гватемала гвинея германия гондурас гренада греция
грозный грузия дакар дамаск дания джакарта джибути днепр доминика донецк доха дубай дублин душанбе
египет екатеринбург ереван загреб замбия зимбабве
иваново ижевск израиль индия индонезия иордания ирак иран иркутск ирландия исландия испания италия
йемен йошкар-ола кабул казань казахстан каир калининград калуга камбоджа камерун канада канберра
каракас кардифф катар кемерово кения киев кипр киргизия кирибати киров китай кито кишинев колумбия
копенгаген корея кострома краснодар красноярск куба кувейт курган курск кыргызстан
латвия лесото либерия ливан ливия лима липецк лиссабон литва лихтенштейн лондон луанда луганск
любляна люксембург маврикий мавритания магадан магас мадагаскар мадрид майкоп малави малайзия мали
мальта манагуа манама манила мапуту марокко махачкала мексика мельбурн мехико милан минск мозамбик
молдавия молдова монако монголия монтевидео москва мурманск мьянма мюнхен
найроби нальчик намибия неаполь непал нигер нигерия нидерланды никарагуа никосия новосибирск
норвегия нуакшот нукус нью-дели нью-йорк
одесса оман омск орел оренбург осака осло оттава ош
пакистан палау палестина панама парагвай париж пенза пермь перу петрозаводск петропавловск псков
пхеньян рабат рейкьявик рига рим россия ростов ростов-на-дону рязань
салехард сальвадор самара самарканд самоа сан-марино санкт-петербург сантьяго саранск саратов
севастополь сейшелы сенегал сербия сеул симферополь сингапур сирия скопье словакия
словения смоленск сомали софия сочи ставрополь стокгольм судан суринам сухум сыктывкар сша
таджикистан таиланд тайвань тайбэй таллин тамбов танзания ташкент тбилиси тверь тегеран тель-авив
тирана того токио тольятти томск тонга триполи тувалу тула тунис туркменистан туркмения турция
тюмень уганда узбекистан украина улан-батор улан-удэ ульяновск уругвай уфа
фиджи филиппины финляндия флоренция франкфурт франция фритаун
хабаровск ханой ханты-мансийск хартум харьков хельсинки хорватия
цхинвал чад чебоксары челябинск черкесск черногория чехия чили чита
швейцария швеция шри-ланка эквадор элиста эритрея эстония эфиопия
южно-сахалинск юпитер ямайка якутск япония ярославль
он она они оно мы вы ты я кто что никто ничто
"""


def normalize_word(word: str) -> str:
    return word.strip().lower().replace("ё", "е")


def is_valid_lemma_parse(parse, original_norm: str) -> bool:
    if not parse.is_known:
        return False

    tag = parse.tag
    pos = tag.POS
    if pos not in ALLOWED_POS:
        return False

    # Проверяем, что слово само по себе является начальной формой (леммой)
    if normalize_word(parse.normal_form) != original_norm:
        return False

    # Отсекаем фамилии, имена, отчества, аббревиатуры и сленг/архаизмы
    # Для географических объектов (Geox) делаем приоритетное разрешение
    is_geo = "Geox" in tag
    for bad in FORBIDDEN_GRAMMEMES:
        if bad in tag:
            # Если слово одновременно и город, и имя — пропустим этот разбор,
            # сработает соседний разбор с Geox без Name
            if is_geo and bad in {"Name", "Surn", "Patr"}:
                continue
            return False

    # Для существительных берём только именительный падеж единственного числа
    # или существительные, существующие только во множественном числе (Pltm: очки, ножницы, щи)
    if pos == "NOUN":
        if "nomn" not in tag:
            return False
        if "plur" in tag and "Pltm" not in tag:
            return False

    # Для прилагательных — именительный падеж мужского рода ед. ч.
    if pos == "ADJF":
        if "nomn" not in tag or "sing" not in tag or "masc" not in tag:
            return False

    return True


def collect_pymorphy_lemmas() -> set[str]:
    print("Инициализация pymorphy3 (OpenCorpora)...")
    morph = pymorphy3.MorphAnalyzer()
    words_dawg = morph.dictionary.words

    items_iter = (
        words_dawg.iteritems()
        if hasattr(words_dawg, "iteritems")
        else words_dawg.items()
    )

    candidates = set()
    for raw_word, payload in items_iter:
        # В формате OpenCorpora DAWG индекс 0 в парадигме соответствует начальной форме (лемме)
        is_normal_idx = False
        if isinstance(payload, tuple) and len(payload) >= 2:
            is_normal_idx = payload[1] == 0
        elif isinstance(payload, list):
            is_normal_idx = any(
                isinstance(item, tuple) and len(item) >= 2 and item[1] == 0
                for item in payload
            )

        if not is_normal_idx:
            continue

        norm = normalize_word(raw_word)
        if len(norm) < MIN_LEN or not WORD_RE.match(norm):
            continue
        candidates.add(raw_word)

    print(f"Найдено кандидатов начальных форм: {len(candidates):,}")
    print("Фильтрация по частям речи и грамматике...")

    accepted = set()
    checked = 0
    for raw_word in candidates:
        checked += 1
        if checked % 50000 == 0:
            print(f"  обработано {checked:,}/{len(candidates):,}, отобрано {len(accepted):,}...")

        norm = normalize_word(raw_word)
        if norm in accepted:
            continue

        parses = morph.parse(raw_word)
        if any(is_valid_lemma_parse(p, norm) for p in parses):
            accepted.add(norm)

    return accepted


def load_extra_file(path: Path) -> set[str]:
    extra = set()
    if not path.exists():
        return extra
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        for token in re.split(r"[\s,;]+", line):
            norm = normalize_word(token)
            if len(norm) >= MIN_LEN and WORD_RE.match(norm):
                extra.add(norm)
    return extra


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    data_dir = repo_root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    words = collect_pymorphy_lemmas()

    # Добавляем базовые города, страны и местоимения
    for token in EXTRA_GEO_AND_CORE.split():
        norm = normalize_word(token)
        if len(norm) >= MIN_LEN and WORD_RE.match(norm):
            words.add(norm)

    # Добавляем пользовательский файл data/extra_words.txt (если существует)
    extra_path = data_dir / "extra_words.txt"
    extra_from_file = load_extra_file(extra_path)
    if extra_from_file:
        print(f"Добавлено из {extra_path.name}: {len(extra_from_file):,}")
        words.update(extra_from_file)

    sorted_words = sorted(words)
    out_path = data_dir / "words.txt"
    out_path.write_text("\n".join(sorted_words) + "\n", encoding="utf-8")

    # Статистика по парам >= 200 слов (для режима после 20 слов)
    pair_counts = {}
    for w in sorted_words:
        if len(w) >= 3 and w[1] != "-":
            p = w[:2]
            pair_counts[p] = pair_counts.get(p, 0) + 1
    pairs_200 = sum(1 for c in pair_counts.values() if c >= 200)
    size_mb = out_path.stat().st_size / (1024 * 1024)

    print("=" * 50)
    print(f"ГОТОВО! Файл: {out_path}")
    print(f"Всего слов в словаре: {len(sorted_words):,}")
    print(f"Размер файла: {size_mb:.2f} МБ")
    print(f"Двухбуквенных пар с 200+ словами: {pairs_200}")
    print("=" * 50)


if __name__ == "__main__":
    main()
