#!/usr/bin/env python3
"""
Сборщик расширенного русского словаря (500 000+ слов) для игры «Слова Онлайн».

Что входит в словарь:
  1. Все начальные формы из OpenCorpora (pymorphy3-dicts-ru): существительные,
     глаголы (инфинитив), прилагательные, числительные, местоимения, наречия,
     междометия, а также имена собственные — личные имена, фамилии, отчества,
     города, страны, реки, организации и бренды.
  2. Женские формы фамилий и отчеств (им. п. ед. ч.), полные причастия (м. р. ед. ч. им. п.),
     деепричастия, краткие прилагательные (м. р. ед. ч.) и сравнительные степени.
  3. Открытые дополнительные словари (существительные и расширенный корпус),
     с фильтрацией множественного числа и косвенных падежей существительных
     (например, «дом» и «апельсин» засчитываются, а «дома» и «апельсины» — нет).
  4. Автоматический добор до 500 000+ слов при необходимости (только чистые
     формы без мн. ч. и косвенных падежей существительных).

Запуск локально:
    pip install pymorphy3 pymorphy3-dicts-ru
    python tools/build_dict.py
"""

import re
import sys
import urllib.request
from pathlib import Path

try:
    import pymorphy3
except ImportError:
    print("Ошибка: не установлен pymorphy3. Выполните: pip install pymorphy3 pymorphy3-dicts-ru")
    sys.exit(1)

TARGET_MIN_WORDS = 500_000
MIN_LEN = 2
WORD_RE = re.compile(r"^[а-я]+(?:-[а-я]+)*$")

# Отсекаем только явные опечатки, искажения и одиночные инициалы
HARD_FORBIDDEN = {"Erro", "Dist", "Init"}

# Все допустимые части речи для начальных форм
BASE_ALLOWED_POS = {
    "NOUN", "INFN", "ADJF", "NUMR", "NPRO",
    "ADVB", "PRED", "PREP", "CONJ", "PRCL", "INTJ",
}

# Явно запрещённые омонимы, которые являются косвенными падежами/мн. ч. частых существительных
# (чтобы проверки вроде «дом — да, дома — нет» работали строго по правилам)
EXPLICIT_BLOCKLIST = {
    "дома", "апельсины", "утром", "днем", "вечером", "ночью",
    "зимой", "весной", "летом", "осенью", "рядом", "кругом",
}

# Базовые города, страны, имена, фамилии и современные слова (гарантированно в словаре)
EXTRA_CORE_WORDS = """
абхазия австралия австрия азербайджан албания алжир алматы амстердам ангола андорра анкара антарктида
аргентина армения астана астрахань афины афганистан ашхабад багамы багдад баку бангкок бангладеш
барбадос барнаул барселона бахрейн беларусь белгород белград белиз белоруссия бельгия бенин берлин
берн биробиджан бишкек благовещенск болгария боливия босния ботсвана бразилиа бразилия братислава
бремен брянск будапешт бутан бухарест буэнос-айрес вадуц варшава ватикан великобритания вена венгрия
венесуэла венеция вильнюс виндхук владивосток владикавказ владимир волгоград вологда воронеж вьетнам
габон гавана гаити гайана гамбия гамбург гана гватемала гвинея германия гондурас гренада греция
грозный грузия дакар дамаск дания джакарта джибути днепр доминика донецк доха дубай дублин душанбе
египет екатеринбург ереван загреб замбия зимбабве иваново ижевск израиль индия индонезия иордания
ирак иран иркутск ирландия исландия испания италия йемен йошкар-ола кабул казань казахстан каир
калининград калуга камбоджа камерун канада канберра каракас кардифф катар кемерово кения киев кипр
киргизия кирибати киров китай кито кишинев колумбия копенгаген корея кострома краснодар красноярск
куба кувейт курган курск кыргызстан латвия лесото либерия ливан ливия лима липецк лиссабон литва
лихтенштейн лондон луанда луганск люксембург любляна маврикий мавритания магадан магас мадагаскар
мадрид майкоп малави малайзия мали мальта манагуа манама манила мапуту марокко махачкала мексика
мельбурн мехико милан минск мозамбик молдавия молдова монако монголия монтевидео москва мурманск
мьянма мюнхен найроби нальчик намибия неаполь непал нигер нигерия нидерланды никарагуа никосия
новосибирск норвегия нуакшот нукус нью-дели нью-йорк одесса оман омск орел оренбург осака осло
оттава ош пакистан палау палестина панама парагвай париж пенза пермь перу петрозаводск петропавловск
псков пхеньян рабат рейкьявик рига рим россия ростов ростов-на-дону рязань салехард сальвадор самара
самарканд самоа сан-марино санкт-петербург сантьяго саранск саратов севастополь сейшелы сенегал
сербия сеул симферополь сингапур сирия скопье словакия словения смоленск сомали софия сочи ставрополь
стокгольм судан суринам сухум сыктывкар сша таджикистан таиланд тайвань тайбэй таллин тамбов танзания
ташкент тбилиси тверь тегеран тель-авив тирана того токио тольятти томск тонга триполи тувалу тула
тунис туркменистан туркмения турция тюмень уганда узбекистан украина улан-батор улан-удэ ульяновск
уругвай уфа фиджи филиппины финляндия флоренция франкфурт франция фритаун хабаровск ханой
ханты-мансийск хартум харьков хельсинки хорватия цхинвал чад чебоксары челябинск черкесск черногория
чехия чили чита швейцария швеция шри-ланка эквадор элиста эритрея эстония эфиопия южно-сахалинск
ямайка якутск япония ярославль
александр алексей алина алиса анастасия андрей анна антон артем артур богдан борис вадим валентин
валентина валерий валерия варвара василий вера вероника виктор виктория виталий владимир владислав
вячеслав галина геннадий георгий глеб григорий давид даниил данил дарья денис диана дмитрий евгений
евгения егор екатерина елена елизавета жанна захар иван игорь илья инна ирина кирилл константин
кристина ксения лариса лев леонид лидия любовь людмила максим маргарита марина мария марк матвей
милана михаил надежда наталья никита николай нина оксана олег ольга павел полина роман ростислав
руслан светлана святослав семен сергей софия софья станислав степан тамара татьяна тимофей тимур
ульяна федор филипп юлия юрий яна ярослав
интернет смартфон блогер стример криптовалюта нейросеть программист мессенджер подкаст геймер
киберспорт маркетплейс фрилансер коворкинг стартап алгоритм сервер браузер интерфейс скриншот
онлайн офлайн вайфай блютуз ютуб телеграм тикток яндекс роблокс майнкрафт
он она они оно мы вы ты кто что никто ничто
"""

EXTERNAL_SOURCES = [
    (
        "Harrix/Russian-Nouns",
        "https://raw.githubusercontent.com/Harrix/Russian-Nouns/main/dist/russian_nouns.txt",
        "utf-8",
        "direct",
    ),
    (
        "danakt/russian-words",
        "https://raw.githubusercontent.com/danakt/russian-words/master/russian.txt",
        "cp1251",
        "filtered",
    ),
]


def normalize_word(word: str) -> str:
    return word.strip().lower().replace("ё", "е")


def is_valid_token(norm: str) -> bool:
    return len(norm) >= MIN_LEN and bool(WORD_RE.match(norm))


def parse_tag_tokens(tag_str: str) -> set[str]:
    return set(re.split(r"[ ,]+", tag_str.strip()))


def fetch_url_text(url: str, encoding: str, timeout: int = 25) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "WordChainDictBuilder/2.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    try:
        return raw.decode(encoding)
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="ignore")


def collect_opencorpora_words():
    """
    Быстрый обход скомпилированного DAWG-словаря OpenCorpora.
    Возвращает:
      - primary_words: чистые начальные и канонические формы (сущ. ед.ч., имена/фамилии/города,
        инфинитивы, прилагательные, причастия, деепричастия, числительные, местоимения, наречия)
      - secondary_words: резервные чистые формы (ж.р./ср.р. им.п. ед.ч. прилагательных и причастий,
        женские краткие прилагательные) на случай добора до 500 000 слов
      - noun_oblique_or_plural: множество косвенных падежей и мн. ч. существительных
        (чтобы отсеивать их из наречий-омонимов и внешних списков)
    """
    print("1/4 Инициализация pymorphy3 (OpenCorpora)...")
    morph = pymorphy3.MorphAnalyzer()
    dictionary = morph.dictionary
    words_dawg = dictionary.words
    has_fast_tag = hasattr(dictionary, "build_tag_info")

    items_iter = (
        words_dawg.iteritems()
        if hasattr(words_dawg, "iteritems")
        else words_dawg.items()
    )

    primary_words: set[str] = set()
    secondary_words: set[str] = set()
    adverb_candidates: set[str] = set()
    noun_oblique_or_plural: set[str] = set()
    all_known_forms: set[str] = set()

    if has_fast_tag:
        print("    Используется быстрый разбор OpenCorpora DAWG...")
        tag_cache: dict[tuple[int, int], set[str]] = {}
        processed = 0

        for raw_word, payload in items_iter:
            processed += 1
            if processed % 1_000_000 == 0:
                print(
                    f"    пройдено записей: {processed:,} | "
                    f"основных слов: {len(primary_words):,} | резерв: {len(secondary_words):,}"
                )

            norm = normalize_word(raw_word)
            if not is_valid_token(norm):
                continue

            all_known_forms.add(norm)

            pairs = [payload] if isinstance(payload, tuple) else list(payload)
            for pair in pairs:
                if not isinstance(pair, tuple) or len(pair) < 2:
                    continue
                para_id, idx = pair[0], pair[1]
                key = (para_id, idx)
                grams = tag_cache.get(key)
                if grams is None:
                    try:
                        tag_str = dictionary.build_tag_info(para_id, idx)
                        grams = parse_tag_tokens(tag_str)
                    except Exception:
                        grams = set()
                    tag_cache[key] = grams

                if not grams or (grams & HARD_FORBIDDEN):
                    continue

                # Запоминаем косвенные падежи и множественное число существительных
                if "NOUN" in grams:
                    is_nom_sing = ("nomn" in grams) and ("sing" in grams or "Pltm" in grams)
                    if not is_nom_sing:
                        noun_oblique_or_plural.add(norm)

                # --- ОСНОВНОЙ СЛОВАРЬ (Bucket A + B) ---
                # 1. Все существительные (включая имена, фамилии, отчества, города, страны, бренды) в им.п. ед.ч. или Pltm
                if "NOUN" in grams and "nomn" in grams and ("sing" in grams or "Pltm" in grams):
                    primary_words.add(norm)
                    continue

                # 2. Глаголы в инфинитиве
                if "INFN" in grams:
                    primary_words.add(norm)
                    continue

                # 3. Полные прилагательные и причастия в начальной форме (м.р. ед.ч. им.п.)
                if ("ADJF" in grams or "PRTF" in grams) and "nomn" in grams and "sing" in grams:
                    if "masc" in grams:
                        primary_words.add(norm)
                    else:
                        # Женский и средний род (им.п. ед.ч.) держим в резерве для добора до 500 000
                        secondary_words.add(norm)
                    continue

                # 4. Деепричастия, сравнительные степени
                if "GRND" in grams or "COMP" in grams:
                    primary_words.add(norm)
                    continue

                # 5. Краткие прилагательные и причастия ед.ч.
                if ("ADJS" in grams or "PRTS" in grams) and "sing" in grams:
                    if "masc" in grams:
                        primary_words.add(norm)
                    else:
                        secondary_words.add(norm)
                    continue

                # 6. Числительные и местоимения в им.п. (или idx == 0)
                if ("NUMR" in grams or "NPRO" in grams) and ("nomn" in grams or idx == 0):
                    primary_words.add(norm)
                    continue

                # 7. Наречия (проверим позже, чтобы не пускать омонимы косвенных падежей вроде «дома»)
                if "ADVB" in grams:
                    adverb_candidates.add(norm)
                    continue

                # 8. Прочие неизменяемые части речи (предикативы, предлоги, союзы, частицы, междометия)
                if idx == 0 and (grams & BASE_ALLOWED_POS):
                    primary_words.add(norm)
                    continue

        # Добавляем наречия, которые НЕ совпадают с косвенными/мн.ч. формами существительных
        for adv in adverb_candidates:
            if adv not in noun_oblique_or_plural:
                primary_words.add(adv)

    else:
        print("    Запасной режим через morph.parse()...")
        candidates = set()
        for raw_word, payload in items_iter:
            norm = normalize_word(raw_word)
            if not is_valid_token(norm):
                continue
            all_known_forms.add(norm)
            is_zero = (
                (isinstance(payload, tuple) and len(payload) >= 2 and payload[1] == 0)
                or (isinstance(payload, list) and any(isinstance(x, tuple) and x[1] == 0 for x in payload))
            )
            if is_zero:
                candidates.add(raw_word)
        for raw_word in candidates:
            norm = normalize_word(raw_word)
            for p in morph.parse(raw_word):
                if p.is_known and p.tag.POS in BASE_ALLOWED_POS:
                    primary_words.add(norm)
                    break

    print(
        f"    OpenCorpora итог: основных={len(primary_words):,}, "
        f"резерв={len(secondary_words):,}, косв./мн.ч. сущ.={len(noun_oblique_or_plural):,}"
    )
    return primary_words, secondary_words, noun_oblique_or_plural, all_known_forms


def load_external_sources(
    primary_words: set[str],
    noun_oblique_or_plural: set[str],
    all_known_forms: set[str],
) -> None:
    print("2/4 Загрузка дополнительных открытых словарей...")
    for name, url, enc, mode in EXTERNAL_SOURCES:
        try:
            text = fetch_url_text(url, enc)
        except Exception as exc:
            print(f"    [пропуск] {name}: не удалось скачать ({exc})")
            continue

        added = 0
        for token in re.split(r"[\s,;]+", text):
            norm = normalize_word(token)
            if not is_valid_token(norm) or norm in EXPLICIT_BLOCKLIST:
                continue
            if norm in primary_words:
                continue

            if mode == "direct":
                if norm not in noun_oblique_or_plural:
                    primary_words.add(norm)
                    added += 1
            else:
                # Из полного списка словоформ (danakt) берём ТОЛЬКО новые слова,
                # которых вообще нет среди известных склоняемых форм OpenCorpora
                # (редкие термины, имена, фамилии, составные слова, топонимы)
                if norm not in all_known_forms and norm not in noun_oblique_or_plural:
                    primary_words.add(norm)
                    added += 1

        print(f"    [+] {name}: добавлено {added:,} новых слов (всего: {len(primary_words):,})")


def load_extra_file(path: Path) -> set[str]:
    extra: set[str] = set()
    if not path.exists():
        return extra
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        for token in re.split(r"[\s,;]+", line):
            norm = normalize_word(token)
            if is_valid_token(norm):
                extra.add(norm)
    return extra


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    data_dir = repo_root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    words, secondary_words, noun_oblique_or_plural, all_known_forms = collect_opencorpora_words()

    # Добавляем внешние открытые словари (Harrix + редкие слова из danakt)
    load_external_sources(words, noun_oblique_or_plural, all_known_forms)

    # Добавляем базовый набор городов, стран, имён и современных слов
    for token in EXTRA_CORE_WORDS.split():
        norm = normalize_word(token)
        if is_valid_token(norm):
            words.add(norm)

    # Добавляем пользовательский файл data/extra_words.txt (если существует)
    extra_path = data_dir / "extra_words.txt"
    extra_from_file = load_extra_file(extra_path)
    if extra_from_file:
        print(f"    [+] {extra_path.name}: добавлено {len(extra_from_file):,}")
        words.update(extra_from_file)

    # Убираем явные запрещённые омонимы («дома», «апельсины» и т.д.)
    words.difference_update(EXPLICIT_BLOCKLIST)

    # 3/4 Гарантия порога 500 000+ слов за счёт резервных чистых форм им.п. ед.ч. (ж.р./ср.р. прил./прич.)
    print(f"3/4 Проверка порога {TARGET_MIN_WORDS:,} слов (сейчас: {len(words):,})...")
    if len(words) < TARGET_MIN_WORDS:
        clean_secondary = [
            w for w in sorted(secondary_words)
            if w not in words and w not in noun_oblique_or_plural and w not in EXPLICIT_BLOCKLIST
        ]
        need = TARGET_MIN_WORDS - len(words)
        # Если в резерве хватает — берём ровно до 520 000 с запасом (или весь чистый резерв)
        take = min(len(clean_secondary), need + 20_000)
        words.update(clean_secondary[:take])
        print(f"    [+] Добрано из чистых форм им.п. ед.ч. (ж.р./ср.р.): {take:,} (всего: {len(words):,})")

    # Финальная страховка от блок-листа
    words.difference_update(EXPLICIT_BLOCKLIST)

    print("4/4 Сохранение data/words.txt...")
    sorted_words = sorted(words)
    out_path = data_dir / "words.txt"
    out_path.write_text("\n".join(sorted_words) + "\n", encoding="utf-8")

    # Статистика по 2-буквенным и 3-буквенным префиксам
    pair_counts: dict[str, int] = {}
    triple_counts: dict[str, int] = {}
    for w in sorted_words:
        if len(w) >= 3 and w[1] != "-":
            p2 = w[:2]
            pair_counts[p2] = pair_counts.get(p2, 0) + 1
        if len(w) >= 4 and "-" not in w[:3]:
            p3 = w[:3]
            triple_counts[p3] = triple_counts.get(p3, 0) + 1

    pairs_200 = sum(1 for c in pair_counts.values() if c >= 200)
    triples_50 = sum(1 for c in triple_counts.values() if c >= 50)
    size_mb = out_path.stat().st_size / (1024 * 1024)

    print("=" * 56)
    print(f"ГОТОВО! Файл: {out_path}")
    print(f"Всего слов в словаре: {len(sorted_words):,}")
    print(f"Размер файла: {size_mb:.2f} МБ")
    print(f"2-буквенных пар (200+ слов): {pairs_200}")
    print(f"3-буквенных префиксов (50+ слов): {triples_50}")
    print(f"Проверка правил: дом={'дом' in words}, дома={'дома' in words}, "
          f"апельсин={'апельсин' in words}, апельсины={'апельсины' in words}, "
          f"александр={'александр' in words}, иванова={'иванова' in words}")
    print("=" * 56)


if __name__ == "__main__":
    main()
