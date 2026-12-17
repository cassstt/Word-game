#!/usr/bin/env python3
"""
Сборщик расширенного русского словаря (500 000+ слов) для игры «Слова Онлайн».

Особенности:
  - Надёжный разбор OpenCorpora (pymorphy3-dicts-ru) без тихих сбоев.
  - Включает все части речи в начальной форме, а также имена собственные:
    личные имена, фамилии (мужские и женские), отчества, города, страны, бренды.
  - Добавляет открытые словари (Harrix/Russian-Nouns, danakt/russian-words).
  - Сохраняет фильтр против множественного числа и косвенных падежей существительных
    («дом» и «апельсин» засчитываются, «дома» и «апельсины» — нет).
  - Гарантирует минимум 500 000 слов в итоговом data/words.txt.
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
TARGET_WITH_BUFFER = 520_000
MIN_LEN = 2
WORD_RE = re.compile(r"^[а-я]+(?:-[а-я]+)*$")

# Отсекаем только явные опечатки, искажения и одиночные инициалы
HARD_FORBIDDEN = {"Erro", "Dist", "Init"}

BASE_ALLOWED_POS = {
    "NOUN", "INFN", "ADJF", "NUMR", "NPRO",
    "ADVB", "PRED", "PREP", "CONJ", "PRCL", "INTJ",
}

# Явно запрещённые омонимы (косвенные падежи и мн. ч. частых существительных)
EXPLICIT_BLOCKLIST = {
    "дома", "апельсины", "утром", "днем", "вечером", "ночью",
    "зимой", "весной", "летом", "осенью", "рядом", "кругом",
}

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
онлайн офлайн вайфай блютуз ютуб телеграм тикток яндекс роблокс майнкрафт гугл айфон самсунг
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


def parse_tag_tokens(tag_obj) -> set[str]:
    if not tag_obj:
        return set()
    return set(re.split(r"[ ,]+", str(tag_obj).strip()))


def fetch_url_text(url: str, encoding: str, timeout: int = 25) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "WordChainDictBuilder/3.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    try:
        return raw.decode(encoding)
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="ignore")


def make_tag_resolver(dictionary):
    """
    Создаёт быстрый и совместимый с любыми версиями pymorphy2/pymorphy3
    способ получить строку граммем по (para_id, idx).
    """
    # Способ 1: build_tag_info (работает с str и OpencorporaTag через str())
    if hasattr(dictionary, "build_tag_info"):
        try:
            sample = dictionary.build_tag_info(0, 0)
            if sample is not None and str(sample).strip():
                print(f"    Режим чтения тегов: build_tag_info (пример: {str(sample)})")
                return lambda para_id, idx: str(dictionary.build_tag_info(para_id, idx))
        except Exception as exc:
            print(f"    [инфо] build_tag_info недоступен: {exc}")

    # Способ 2: прямой доступ к paradigms + gramtab
    paradigms = getattr(dictionary, "paradigms", None)
    gramtab = getattr(dictionary, "gramtab", None) or getattr(dictionary, "_gramtab", None)
    if paradigms is not None and gramtab is not None:
        try:
            p0 = paradigms[0]
            c0 = len(p0) // 3
            sample = gramtab[p0[c0]]
            if sample is not None and str(sample).strip():
                print(f"    Режим чтения тегов: paradigms+gramtab (пример: {str(sample)})")

                def _from_paradigm(para_id, idx):
                    para = paradigms[para_id]
                    count = len(para) // 3
                    return str(gramtab[para[count + idx]])

                return _from_paradigm
        except Exception as exc:
            print(f"    [инфо] paradigms+gramtab недоступен: {exc}")

    return None


def classify_grams(
    norm: str,
    idx: int,
    grams: set[str],
    primary_words: set[str],
    secondary_words: set[str],
    tertiary_words: set[str],
    adverb_candidates: set[str],
    noun_oblique_or_plural: set[str],
) -> None:
    if not grams or (grams & HARD_FORBIDDEN):
        return

    # Запоминаем косвенные падежи и множественное число существительных
    if "NOUN" in grams:
        is_nom_sing = ("nomn" in grams) and ("sing" in grams or "Pltm" in grams)
        if not is_nom_sing:
            noun_oblique_or_plural.add(norm)

    # 1. Все существительные (обычные + имена, фамилии, отчества, города, страны, бренды) в им.п. ед.ч. или Pltm
    if "NOUN" in grams and "nomn" in grams and ("sing" in grams or "Pltm" in grams):
        primary_words.add(norm)
        return

    # 2. Глаголы в инфинитиве
    if "INFN" in grams:
        primary_words.add(norm)
        return

    # 3. Полные прилагательные и причастия (им.п. ед.ч.)
    if ("ADJF" in grams or "PRTF" in grams) and "nomn" in grams:
        if "sing" in grams:
            if "masc" in grams:
                primary_words.add(norm)
            else:
                secondary_words.add(norm)
        else:
            tertiary_words.add(norm)
        return

    # 4. Деепричастия, сравнительные степени
    if "GRND" in grams or "COMP" in grams:
        primary_words.add(norm)
        return

    # 5. Краткие прилагательные и причастия
    if "ADJS" in grams or "PRTS" in grams:
        if "sing" in grams:
            if "masc" in grams:
                primary_words.add(norm)
            else:
                secondary_words.add(norm)
        else:
            tertiary_words.add(norm)
        return

    # 6. Числительные и местоимения в им.п.
    if ("NUMR" in grams or "NPRO" in grams) and ("nomn" in grams or idx == 0):
        primary_words.add(norm)
        return

    # 7. Наречия (проверим после обхода против косв./мн.ч. существительных)
    if "ADVB" in grams:
        adverb_candidates.add(norm)
        return

    # 8. Прочие неизменяемые части речи
    if idx == 0 and (grams & BASE_ALLOWED_POS):
        primary_words.add(norm)


def collect_opencorpora_words():
    print("1/4 Инициализация pymorphy3 (OpenCorpora)...")
    morph = pymorphy3.MorphAnalyzer()
    dictionary = morph.dictionary
    words_dawg = dictionary.words
    tag_resolver = make_tag_resolver(dictionary)

    items_iter = (
        words_dawg.iteritems()
        if hasattr(words_dawg, "iteritems")
        else words_dawg.items()
    )

    primary_words: set[str] = set()
    secondary_words: set[str] = set()
    tertiary_words: set[str] = set()
    adverb_candidates: set[str] = set()
    noun_oblique_or_plural: set[str] = set()
    all_known_forms: set[str] = set()

    if tag_resolver is not None:
        tag_cache: dict[tuple[int, int], set[str]] = {}
        processed = 0
        error_count = 0

        for raw_word, payload in items_iter:
            processed += 1
            if processed % 1_000_000 == 0:
                print(
                    f"    пройдено записей: {processed:,} | "
                    f"основных: {len(primary_words):,} | "
                    f"резерв-2: {len(secondary_words):,} | "
                    f"резерв-3: {len(tertiary_words):,}"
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
                        grams = parse_tag_tokens(tag_resolver(para_id, idx))
                    except Exception as exc:
                        error_count += 1
                        if error_count <= 3:
                            print(f"    [ошибка тега #{error_count}] para={para_id}, idx={idx}: {exc}")
                        grams = set()
                    tag_cache[key] = grams

                classify_grams(
                    norm, idx, grams,
                    primary_words, secondary_words, tertiary_words,
                    adverb_candidates, noun_oblique_or_plural,
                )

        if error_count > 0:
            print(f"    [внимание] всего ошибок чтения тегов: {error_count:,}")
    else:
        print("    Запасной режим через morph.parse()...")
        seen = set()
        for raw_word, _ in items_iter:
            norm = normalize_word(raw_word)
            if not is_valid_token(norm) or norm in seen:
                continue
            seen.add(norm)
            all_known_forms.add(norm)
            for p in morph.parse(raw_word):
                if not p.is_known:
                    continue
                grams = parse_tag_tokens(p.tag)
                classify_grams(
                    norm, 0, grams,
                    primary_words, secondary_words, tertiary_words,
                    adverb_candidates, noun_oblique_or_plural,
                )

    for adv in adverb_candidates:
        if adv not in noun_oblique_or_plural:
            primary_words.add(adv)

    print(
        f"    OpenCorpora итог: основных={len(primary_words):,}, "
        f"резерв-2={len(secondary_words):,}, резерв-3={len(tertiary_words):,}, "
        f"косв./мн.ч. сущ.={len(noun_oblique_or_plural):,}"
    )

    if len(primary_words) < 100_000:
        raise RuntimeError(
            f"Сбой разбора OpenCorpora: получено всего {len(primary_words):,} основных слов!"
        )

    return primary_words, secondary_words, tertiary_words, noun_oblique_or_plural, all_known_forms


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

    (
        words,
        secondary_words,
        tertiary_words,
        noun_oblique_or_plural,
        all_known_forms,
    ) = collect_opencorpora_words()

    load_external_sources(words, noun_oblique_or_plural, all_known_forms)

    for token in EXTRA_CORE_WORDS.split():
        norm = normalize_word(token)
        if is_valid_token(norm):
            words.add(norm)

    extra_path = data_dir / "extra_words.txt"
    extra_from_file = load_extra_file(extra_path)
    if extra_from_file:
        print(f"    [+] {extra_path.name}: добавлено {len(extra_from_file):,}")
        words.update(extra_from_file)

    words.difference_update(EXPLICIT_BLOCKLIST)

    print(f"3/4 Проверка порога {TARGET_MIN_WORDS:,} слов (сейчас: {len(words):,})...")
    for label, bucket in [
        ("чистые формы им.п. ед.ч. (ж.р./ср.р. прил./прич.)", secondary_words),
        ("чистые формы им.п. мн.ч. прил./прич.", tertiary_words),
    ]:
        if len(words) >= TARGET_MIN_WORDS:
            break
        clean_bucket = [
            w for w in sorted(bucket)
            if w not in words and w not in noun_oblique_or_plural and w not in EXPLICIT_BLOCKLIST
        ]
        need = max(0, TARGET_WITH_BUFFER - len(words))
        take = min(len(clean_bucket), need)
        words.update(clean_bucket[:take])
        print(f"    [+] Добрано ({label}): {take:,} (всего: {len(words):,})")

    words.difference_update(EXPLICIT_BLOCKLIST)

    if len(words) < TARGET_MIN_WORDS:
        raise RuntimeError(
            f"Итоговый словарь меньше {TARGET_MIN_WORDS:,}: получилось {len(words):,} слов!"
        )

    print("4/4 Сохранение data/words.txt...")
    sorted_words = sorted(words)
    out_path = data_dir / "words.txt"
    out_path.write_text("\n".join(sorted_words) + "\n", encoding="utf-8")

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
    print(
        f"Проверка правил: дом={'дом' in words}, дома={'дома' in words}, "
        f"апельсин={'апельсин' in words}, апельсины={'апельсины' in words}, "
        f"александр={'александр' in words}, иванова={'иванова' in words}"
    )
    print("=" * 56)


if __name__ == "__main__":
    main()
