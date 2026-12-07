# -*- coding: utf-8 -*-
# match_courts.py — сопоставление справочника судов (дочерний) с классификатором (родительский)
# INNER JOIN: в результат попадают только сопоставленные строки. CSV ";", пачки по 30 строк.
import argparse, os, re, csv, difflib
import pandas as pd

try:
    from rapidfuzz import fuzz
    def ratio(a, b): return fuzz.ratio(a, b) / 100.0
    ENGINE = "rapidfuzz"
except Exception:
    _sm = difflib.SequenceMatcher(autojunk=False)
    def ratio(a, b):
        _sm.set_seq2(b); _sm.set_seq1(a); return _sm.ratio()
    ENGINE = "difflib"

LAT = str.maketrans({"c":"с","a":"а","e":"е","o":"о","p":"р","y":"у","x":"х","k":"к","m":"м","h":"н","t":"т","b":"в",
                     "C":"С","A":"А","E":"Е","O":"О","P":"Р","Y":"У","X":"Х","K":"К","M":"М","H":"Н","T":"Т","B":"В"})
NONLET = re.compile(r"[^0-9a-zа-я]+")
REP = [(" мирового судьи ", " "),
       (" мировой судья судебного участка ", " судебный участок "),
       (" мировой судебный участок ", " судебный участок "),
       (" судебного участка ", " судебный участок "),
       (" судебный участок мирового судьи ", " судебный участок "),
       ("цво", "центрального внутригородского округа"),
       ("зво", "западного внутригородского округа"),
       ("пво", "прикубанского внутригородского округа"),
       ("кво", "карасунского внутригородского округа"),
       ("хмао", "ханты мансийский автономный округ"),
       ("янао", "ямало ненецкий автономный округ"),
       ("кчр", "карачаево черкесская республика"),
       ("кбр", "кабардино балкарская республика"),
       ("рсо алания", "республика северная осетия алания"),
       ("днр", "донецкая народная республика"),
       ("лнр", "луганская народная республика"),
       ("лен обл", "ленинградской области")]
RX = [(re.compile(r"\bг\b"), "города"), (re.compile(r"\bр\b"), "республики"),
      (re.compile(r"\bресп\b"), "республики"), (re.compile(r"\bобл\b"), "области"),
      (re.compile(r"\bс у\b"), "судебный участок"), (re.compile(r"\bр н\b"), "район")]

def norm(s):
    s = str(s).replace("\u00b6", " ").translate(LAT).lower().replace("ё", "е")
    s = s.replace("с/у", " судебный участок ").replace("р/с", " районный суд ")
    s = s.replace("г/с", " городской суд ").replace("горсуд", " городской суд ")
    s = " " + NONLET.sub(" ", s) + " "
    for a, b in REP: s = s.replace(a, b)
    for rx, b in RX: s = rx.sub(b, s)
    return " ".join(s.split())

REG = [("город москва", r"\bмоскв"), ("город санкт петербург", r"санкт петербург"), ("город севастополь", r"севастопол"),
 ("республика крым", r"\bкрым"), ("республика карелия", r"карел"), ("республика коми", r"\bкоми\b"),
 ("республика адыгея", r"адыге"), ("республика алтай", r"республик\w* алтай"), ("республика башкортостан", r"башкортостан"),
 ("республика бурятия", r"бурят"), ("республика дагестан", r"дагестан"), ("республика ингушетия", r"ингушет"),
 ("республика калмыкия", r"калмык"), ("республика марий эл", r"марий эл"), ("республика мордовия", r"мордов"),
 ("республика северная осетия алания", r"осетия|алания"), ("республика татарстан", r"татарстан"),
 ("республика тыва", r"\bтыва|\bтува"), ("республика хакасия", r"хакаси"), ("чувашская республика", r"чуваш"),
 ("удмуртская республика", r"удмурт"), ("чеченская республика", r"чечен|чечн"),
 ("кабардино балкарская республика", r"кабардино балкар"), ("карачаево черкесская республика", r"карачаево черкес"),
 ("якутия", r"якути|саха"), ("донецкая", r"донецк"), ("луганская", r"луганск"),
 ("ханты мансийский автономный округ югра", r"ханты мансийск|югр"), ("ямало ненецкий автономный округ", r"ямало ненецк"),
 ("ненецкий автономный округ", r"ненецк"), ("чукотский автономный округ", r"чукотск"),
 ("еврейская автономная область", r"еврейск"), ("алтайский край", r"алтайск"), ("краснодарский край", r"краснодарск"),
 ("красноярский край", r"красноярск"), ("пермский край", r"пермск"), ("приморский край", r"приморск"),
 ("ставропольский край", r"ставропольск"), ("хабаровский край", r"хабаровск"), ("забайкальский край", r"забайкальск"),
 ("камчатский край", r"камчатск"), ("читинская область", r"читинск")]
for _st in ["амурск","архангельск","астраханск","белгородск","брянск","владимирск","волгоградск","вологодск",
 "воронежск","ивановск","иркутск","калининградск","калужск","кемеровск","кировск","костромск","курганск","курск",
 "ленинградск","липецк","магаданск","московск","мурманск","нижегородск","новгородск","новосибирск","омск",
 "оренбургск","орловск","пензенск","псковск","ростовск","рязанск","самарск","саратовск","сахалинск","свердловск",
 "смоленск","тамбовск","тверск","томск","тульск","тюменск","ульяновск","челябинск","ярославск"]:
    REG.append((_st + "ая область", r"\b" + _st))
KEYS = [k for k, _ in REG]
BIG = re.compile("|".join("(?P<g%d>%s)" % (i, p) for i, (_, p) in enumerate(REG)))

def reglast(s):
    last = None
    for m in BIG.finditer(s): last = m
    return (KEYS[int(last.lastgroup[1:])], last.start()) if last else (None, None)

PAREN = re.compile(r"\(([^()]*)\)\s*$")
SUDW  = re.compile(r"\bсуд\w*\b")
NUM1  = re.compile(r"участок\s*(\d+)")
NUM2  = re.compile(r"^(\d+) й судебный участок")
CITYR = re.compile(r"города ([а-я ]+)$")
STOP  = {"республики","республика","области","область","края","край","автономного","ханты","ямало",
         "карачаево","кабардино","северная","рсо"}
DSTOP = {"судебный","участок","участка","й","мировой","судья","в","по","и","границах","мо",
         "муниципальном","образовании"}

def kind_of(n, t):
    if t == "uch": return "участок"
    if t == "arb": return "арбитраж"
    for k, pat in [("апелляцион","апелляцион"), ("кассацион","кассацион"), ("окружной военный","окружной военный"),
                   ("гарнизонный военный","гарнизонн"), ("флотский военный","флотский военный"),
                   ("областной","областной суд"), ("краевой","краевой суд"), ("верховный","верховный суд"),
                   ("районный","районн"), ("городской","городск")]:
        if pat in n: return k
    return "прочее"

def base_court(n):
    ms = list(SUDW.finditer(n))
    if not ms: return n
    e = ms[-1].end(); b = n[:e]; tail = n[e:].strip().split()
    if len(b) < 10: return n
    if tail and tail[0] == "города" and len(tail) > 1:
        add = ["города", tail[1]]
        for w in tail[2:4]:
            if w in STOP or reglast(w)[0]: break
            add.append(w)
        b += " " + " ".join(add)
    return b

def cut_reg(n):
    _, pos = reglast(n)
    return n[:pos].strip() if (pos is not None and pos > 12) else n

def district(s):
    return " ".join(w for w in s.split() if w not in DSTOP and not w.isdigit())

def read_table(path):
    df = pd.read_excel(path, dtype=str).iloc[:, :3]
    df.columns = ["name", "code", "guid"]
    df["code"] = df["code"].astype(str).str.strip()
    df = df[df["code"].str.fullmatch(r"\d{9}", na=False)]      # выкидываем "Запрос2", шапки, пустые
    df["name"] = df["name"].astype(str)
    return df.reset_index(drop=True)

def prep(df, is_parent):
    rows = []
    for name, code, guid in df.itertuples(index=False, name=None):
        raw = str(name).strip()
        m = PAREN.search(raw)
        core = PAREN.sub("", raw).strip() if m else raw
        n = norm(core if is_parent else raw)
        if not n: continue
        t = "arb" if "арбитраж" in n else ("uch" if ("участок" in n or "миров" in n) else "court")
        num = None
        if t == "uch":
            q = NUM1.search(n) or NUM2.match(n)
            if q: num = int(q.group(1))
        reg = reglast(norm(m.group(1)))[0] if (is_parent and m) else None
        if reg is None: reg = reglast(n)[0]
        rows.append(dict(name=raw, code=code, guid=guid, n=n, type=t, num=num, reg=reg, kind=kind_of(n, t)))
    return rows

def build_city_index(parent):
    city = {}
    for r in parent:
        q = CITYR.search(r["n"])
        if q and r["reg"]: city.setdefault(q.group(1).strip(), set()).add(r["reg"])
    bucket = {}
    for k, v in city.items():
        if len(v) == 1: bucket.setdefault(k[:3], []).append((k, next(iter(v))))
    return city, bucket

def city_region(phrase, city, bucket):
    if not phrase: return None
    if phrase in city and len(city[phrase]) == 1: return next(iter(city[phrase]))
    best = None
    for k, v in bucket.get(phrase[:3], []):
        s = ratio(phrase, k)
        if s >= 0.80 and (best is None or s > best[0]): best = (s, v)
    return best[1] if best else None

def fuzzy_region(tail, regset):
    if not tail or len(tail) < 6: return None
    best = None
    for rg in regset:
        s = ratio(tail, rg)
        if s >= 0.82 and (best is None or s > best[0]): best = (s, rg)
    return best[1] if best else None

def enrich_child(child, parent):
    city, bucket = build_city_index(parent)
    regset = sorted({r["reg"] for r in parent if r["reg"]})
    for c in child:
        n = c["n"]
        c["base"] = base_court(n) if c["type"] == "court" else n
        c["cut"] = cut_reg(n)
        q = CITYR.search(c["base"] if c["type"] == "court" else c["cut"])
        reg = city_region(q.group(1).strip(), city, bucket) if q else None
        if reg is None: reg = c["reg"]
        if reg is None:
            tail = n[len(c["base"]):].strip() if c["type"] == "court" else n[len(c["cut"]):].strip()
            reg = fuzzy_region(tail, regset)
        c["reg2"] = reg
        c["dist"] = district(c["cut"]) if c["type"] == "uch" else ""
    for p in parent:
        p["dist"] = district(cut_reg(p["n"])) if p["type"] == "uch" else ""

def match(child, parent, min_sim=0.60):
    ci, ck, ui, un = {}, {}, {}, {}
    for j, p in enumerate(parent):
        if p["type"] == "court":
            ci.setdefault((p["kind"], p["reg"]), []).append(j)
            ck.setdefault(p["kind"], []).append(j)
        elif p["type"] == "uch":
            ui.setdefault((p["reg"], p["num"]), []).append(j)
            un.setdefault(p["num"], []).append(j)
    result = {}
    for i, c in enumerate(child):
        if c["type"] == "arb":                       # в "Все суды" арбитражных нет -> отсекаются
            result[i] = (0.0, []); continue
        best, bs = [], (0.0, 0.0)
        if c["type"] == "court":
            cand = set(ci.get((c["kind"], c["reg2"]), [])) | set(ci.get((c["kind"], None), []))
            if not c["reg2"]: cand = set(ck.get(c["kind"], []))
            for j in cand:
                p = parent[j]
                if c["reg2"] and p["reg"] and p["reg"] != c["reg2"]: continue
                s = ratio(c["base"], p["n"])
                if s < 1.0: s = max(s, ratio(c["n"], p["n"]))
                if s < min_sim: continue
                cw, pw = c["base"].split(), p["n"].split()
                if not cw or not pw: continue
                fw = ratio(cw[0], pw[0])             # "Иловский" != "Даниловский"
                if fw < 0.60: continue
                sc = (round(s, 6), round(fw, 6))
                if sc > bs: bs, best = sc, [j]
                elif sc == bs: best.append(j)
        else:
            cand = (set(ui.get((c["reg2"], c["num"]), [])) | set(ui.get((c["reg2"], None), [])) |
                    set(ui.get((None, c["num"]), [])) | set(ui.get((None, None), [])))
            if not c["reg2"]: cand |= set(un.get(c["num"], [])) | set(un.get(None, []))
            for j in cand:
                p = parent[j]
                if c["reg2"] and p["reg"] and p["reg"] != c["reg2"]: continue
                if (c["num"] is None) != (p["num"] is None): continue
                if c["num"] is not None and p["num"] is not None and c["num"] != p["num"]: continue
                s = ratio(c["cut"], p["n"])
                if s < 1.0: s = max(s, ratio(c["n"], p["n"]))
                if s < min_sim: continue
                a, b = c["dist"], p["dist"]
                if a and b:
                    ds = ratio(a, b)
                    need = 0.55 if (c["reg2"] and p["reg"]) else 0.75
                    if ds < need: continue           # "г. Буденновск" != "г. Вологды"
                else:
                    ds = 0.0
                    if not (c["reg2"] and p["reg"] and c["reg2"] == p["reg"]): continue
                sc = (round(s, 6), round(ds, 6))
                if sc > bs: bs, best = sc, [j]
                elif sc == bs: best.append(j)
        result[i] = (bs[0], best)
    return result

HEADER = ["Наименование дочернее", "Код дочерний", "Ссылка дочерняя",
          "Наименование родительское", "Код родительский", "Ссылка родительская"]

def write_csv(path, rows, sep, enc):
    with open(path, "w", newline="", encoding=enc) as f:
        w = csv.writer(f, delimiter=sep, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        w.writerow(HEADER); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser(description="Сопоставление судов: INNER JOIN, только найденные строки")
    ap.add_argument("--child", default="Общий справочник Суды.xlsx")
    ap.add_argument("--parent", default="Все суды.xlsx")
    ap.add_argument("--outdir", default="result")
    ap.add_argument("--batch-size", type=int, default=30)
    ap.add_argument("--min-sim", type=float, default=0.60)
    ap.add_argument("--sep", default=";")
    ap.add_argument("--encoding", default="utf-8-sig")
    a = ap.parse_args()

    child = prep(read_table(a.child), False)
    parent = prep(read_table(a.parent), True)
    enrich_child(child, parent)
    res = match(child, parent, a.min_sim)

    rows, unmatched = [], []
    for i in sorted(res, key=lambda i: child[i]["code"]):
        sim, js = res[i]; c = child[i]
        if not js:
            unmatched.append([c["name"], c["code"], c["guid"], c["type"], c["reg2"] or ""])
            continue
        for j in sorted(js, key=lambda j: parent[j]["code"]):
            p = parent[j]
            rows.append([c["name"], c["code"], c["guid"], p["name"], p["code"], p["guid"]])

    os.makedirs(a.outdir, exist_ok=True)
    write_csv(os.path.join(a.outdir, "result_full.csv"), rows, a.sep, a.encoding)
    bdir = os.path.join(a.outdir, "batches"); os.makedirs(bdir, exist_ok=True)
    nb = (len(rows) + a.batch_size - 1) // a.batch_size
    for b in range(nb):
        write_csv(os.path.join(bdir, "batch_%02d.csv" % (b + 1)),
                  rows[b * a.batch_size:(b + 1) * a.batch_size], a.sep, a.encoding)
    with open(os.path.join(a.outdir, "unmatched_child.csv"), "w", newline="", encoding=a.encoding) as f:
        w = csv.writer(f, delimiter=a.sep, lineterminator="\n")
        w.writerow(["Наименование", "Код", "Ссылка", "Тип", "Регион (распознан)"]); w.writerows(unmatched)

    mc = sum(1 for i in res if child[i]["type"] == "court" and res[i][1])
    mu = sum(1 for i in res if child[i]["type"] == "uch" and res[i][1])
    print("Движок:", ENGINE)
    print("Дочерних: %d | родительских: %d" % (len(child), len(parent)))
    print("Сопоставлено: суды %d, участки %d -> всего %d" % (mc, mu, mc + mu))
    print("Итоговых строк (с дублями родителей): %d | пачек по %d: %d" % (len(rows), a.batch_size, nb))
    print("Исключено: %d (см. unmatched_child.csv)" % len(unmatched))

if __name__ == "__main__":
    main()