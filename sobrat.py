# -*- coding: utf-8 -*-
"""
Сборка сайта NFS Own Music — общий сайт серии (своя музыка во всех Need for Speed).

  shablon.html  — разметка и стиль (одна на все языки)
  teksty/*.txt  — тексты, по файлу на язык (ключ = текст)
  sajt.txt      — общее: адрес, программы (версия, ссылки), языки
  igry.txt      — все NFS: год | название | статус | программа
  static/       — иконка (копируется как есть)
  -> gotovo/    — готовый сайт: /index.html (главный язык), /en/, /de/, ... + sitemap.xml  (= ветка gh-pages)

  py sobrat.py               собрать
  py sobrat.py --prosmotr    собрать и открыть в браузере (http://localhost:8766/)
  py sobrat.py --opublikovat собрать и отправить на GitHub: исходник -> main, gotovo/ -> gh-pages
"""
import datetime
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "podval"))
from podval import podval   # noqa: E402 — общий подвал (его же берут сайты программ)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "gotovo"
PORT = 8766
SITE_NAME = "NFS Own Music"
LABEL = {"uk": "UA"}                      # подпись кнопки языка (остальные — код большими буквами)
HTML_LANG = {"zh": "zh-Hans"}             # lang="" в html; в адресе и hreflang — код как есть
CJK = {"zh", "ja", "ko"}                  # без курсива
STATUS = ("ready", "soon", "wait")
# Постер программы: cls — класс стиля в a.css, w/h — размер static/art/<ключ>.jpg, big — крупное слово фоном,
# logo — лого («@» = путь к корню сайта), before / after — украшения постера. Программа без записи — простой постер без арта.
# Кадрирование полосы первого экрана — a.css (.s-<cls>{--op:…}).
ART = {
    # 03.12 car — рамка машины в кадре (доли x1, y1, x2, y2): по ней CSS ставит машины одного размера на одну линию (Ваня: «как в фш»)
    "unbound": {"cls": "ub", "w": 1920, "h": 1161, "big": "Unbound", "car": (0.128, 0.300, 0.846, 0.718),
                "before": '<div class="ubline" aria-hidden="true"><i></i><b></b></div>\n',   # 03.12 Ваня: анимации «в айдентике каждой игры»
                "logo": '<span class="lg-ub"><img class="lg-ub-u" src="@art/logo-unbound-u.webp" alt="Unbound Soundtrack" width="1581" height="323"><img class="lg-ub-s" src="@art/logo-unbound-s.webp" alt="" width="1344" height="362"></span>'},   # 04.12 Ваня: лого двумя слоями, Soundtrack наезжает на UNBOUND (исходник istochniki/logo-unbound-sloi.html)
    "hp": {"cls": "hp", "w": 2560, "h": 822, "big": "Hot Pursuit", "car": (0.1767, 0.150, 0.5653, 0.886),   # 04.12: kop-hab-v4-svet (платный Codex: гараж дорисован вправо, свет мигалок по комнате, задник темнее) — фон всего блока HP и полоса первого экрана
          
           "before": '<div class="lightbar" aria-hidden="true"><i></i><b></b><i></i></div>\n',
           "logo": '<span class="lg-hp" translate="no"><img src="@art/logo-hp.svg" alt="Hot Pursuit" width="1173" height="114"><span class="plate">Soundtrack</span></span>'},
    "heat": {"cls": "ht", "w": 1920, "h": 1080, "big": "Heat", "car": (0.165, 0.350, 0.803, 0.815),   # 03.12: плашки .slabs справа убраны (Ваня зачеркнул)
             "before": '<div class="htline" aria-hidden="true"><i></i><i></i></div>\n',
             "logo": '<span class="lg-ht" translate="no"><b>Heat</b><i>Soundtrack</i></span>'},
}

warnings = []


def fail(msg):
    print("ОШИБКА: " + msg)
    sys.exit(1)


def read_kv(path):
    data = {}
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if " = " in s:
            k, v = s.split(" = ", 1)
        elif s.endswith(" ="):
            k, v = s[:-2], ""
        else:
            fail(f"{path.name}, строка {n}: нет « = » — {s[:70]}")
        k = k.strip()
        if k in data:
            warnings.append(f"{path.name}: ключ «{k}» записан дважды — беру последний")
        data[k] = v.strip()
    return data


def read_games(path, cfg):
    games = []
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        p = [x.strip() for x in s.split("|")]
        if len(p) < 3 or not p[0].isdigit():
            fail(f"igry.txt, строка {n}: нужно «год | название | статус» — {s[:70]}")
        year, name, st = p[0], p[1], p[2]
        prog = p[3] if len(p) > 3 else ""
        if st not in STATUS:
            fail(f"igry.txt, строка {n}: статус «{st}» — бывает только ready / soon / wait")
        if st == "ready" and not prog:   # 03.12: soon без программы можно — плашка «Скоро» без ссылки (Payback, Carbon, MW 2005)
            fail(f"igry.txt, строка {n}: для {st} нужен 4-й столбец — ключ программы (unbound, heat…)")
        if prog and f"{prog}_name" not in cfg:
            fail(f"igry.txt, строка {n}: программы «{prog}» нет в sajt.txt (нужен {prog}_name)")
        games.append({"year": year, "name": name, "st": st, "prog": prog})
    return games


def split_name(name):
    """«Need for Speed: Carbon» -> («Need for Speed», «Carbon»); «Shift 2: Unleashed» -> («», «Shift 2: Unleashed»)."""
    for pre in ("Need for Speed: ", "Need for Speed "):
        if name.startswith(pre):
            rest = name[len(pre):]
            m = re.match(r"(II|III)(?::\s*(.*))?$", rest)   # 15.11: «II» и «III: Hot Pursuit» отдельно не читаются
            if m:
                return ("Need for Speed " + m.group(1), m.group(2)) if m.group(2) else ("", name)
            return "Need for Speed", rest
    return "", name


def esc(s):
    return html.escape(s, quote=True)


def main():
    if not (ROOT / "sajt.txt").exists():
        fail("нет sajt.txt рядом со скриптом")
    cfg = read_kv(ROOT / "sajt.txt")
    games = read_games(ROOT / "igry.txt", cfg)
    langs = [x.strip() for x in cfg["languages"].split(";") if x.strip()]
    main_lang = langs[0]
    base = cfg["base_url"].rstrip("/") + "/"

    texts = {}
    for L in langs:
        p = ROOT / "teksty" / f"{L}.txt"
        if not p.exists():
            fail(f"нет файла teksty/{L}.txt")
        texts[L] = read_kv(p)

    template = (ROOT / "shablon.html").read_text(encoding="utf-8")
    need = sorted(set(re.findall(r"\{\{([\w .-]+?)(?:\|attr)?\}\}", template)) |
                  {"seo_title", "seo_desc", "og_locale", "lang_name", "suggest", "foot", "ai_note", "series_h",
                   "st_ready", "st_soon", "st_wait", "b_site", "b_download", "b_code"})

    def path_of(L):
        return "" if L == main_lang else f"{L}/"

    def url_of(L):
        return base + path_of(L)

    def md(text, L, key):
        t = html.escape(text, quote=False)
        t = t.replace("\\n", "<br>")
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)

        def link(m):
            label, target = m.group(1), m.group(2)
            u = cfg.get(target, target)
            if not u.startswith(("http://", "https://")):
                fail(f"{L}.txt, «{key}»: ссылка [{label}]({target}) — нет такого ключа в sajt.txt и это не адрес")
            return f'<a href="{esc(u)}" target="_blank" rel="noopener">{label}</a>'
        return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)

    def plain(h):
        return html.unescape(re.sub(r"<[^>]+>", "", h))

    def get_text(L, key):
        for src in (L, "en", main_lang):
            if src in texts and texts[src].get(key):
                if src != L:
                    warnings.append(f"{L}.txt: нет «{key}» — взял из {src}.txt")
                return md(texts[src][key], L, key)
        fail(f"текста «{key}» нет ни в {L}.txt, ни в en.txt, ни в {main_lang}.txt")

    # чистим gotovo/, но не трогаем .git (это ветка gh-pages для публикации)
    OUT.mkdir(exist_ok=True)
    for p in OUT.iterdir():
        if p.name == ".git":
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(ROOT / "static", OUT, dirs_exist_ok=True)
    shutil.copy(ROOT / "podval" / "podval.css", OUT / "podval.css")
    podval_ver = hashlib.md5((ROOT / "podval" / "podval.css").read_bytes()).hexdigest()[:8]
    today = datetime.date.today().isoformat()
    css_ver = hashlib.md5((ROOT / "static" / "a.css").read_bytes()).hexdigest()[:8]   # новый стиль не застрянет в кеше

    for L in langs:
        T = {k: get_text(L, k) for k in need if not k.startswith(("!", "@"))}
        rel = "" if L == main_lang else "../"
        me = url_of(L)
        title, desc = plain(T["seo_title"]), plain(T["seo_desc"])

        def href_to(X):
            return (rel + path_of(X)) or "./"

        # --- 02.12 дизайн «Гоночный постер» (вариант A): первый экран — косые полосы с машинами, дальше каждая программа
        #     (ready/soon) — постер на всю ширину в стиле своей игры (ART), вся серия — табло. Арт: static/art/<ключ>.jpg + <ключ>-960.jpg.
        strips, nav, posters, rows = [], [], [], []
        # 21.11: одна программа на несколько игр (hp = Hot Pursuit 2010 + Remastered) — один постер, в нем все игры;
        #        постеры — в порядке igry.txt (по годам: Unbound, Hot Pursuit, Heat — Ваня 21.11), сначала вышедшие
        progs = []
        for g in games:
            if g["prog"] and g["prog"] not in [x["prog"] for x in progs]:
                progs.append(g)
        progs.sort(key=lambda x: x["st"] != "ready")

        for n, g in enumerate(progs):
            k, st = g["prog"], g["st"]
            a = ART.get(k, {})
            cls = a.get("cls", k)
            mine = sorted((x for x in games if x["prog"] == k), key=lambda x: x["year"])
            ver = cfg.get(f"{k}_version", "")
            pname = cfg[k + "_name"]
            word, _, sig = pname.rpartition(" ")
            word, sig = (word, sig) if word else (sig, "")
            num = f"{n + 1:02d}"
            art = a and (ROOT / "static" / "art" / f"{k}.jpg").exists()
            sub = " · ".join(x for x in (sig, f"v{ver}" if ver else "", " / ".join(x["year"] for x in reversed(mine))) if x)
            simg = ""
            if art:
                sk, sw_, sh_ = (a["strip"] if a.get("strip") else (k, a["w"], a["h"]))   # 04.12: у HP для полосы свой, более высокий кадр
                src = (f'src="{rel}art/{sk}-960.jpg" srcset="{rel}art/{sk}-960.jpg 960w, {rel}art/{sk}.jpg {sw_}w" '
                       f'sizes="(max-width:760px) 100vw, 50vw" alt="" width="{sw_}" height="{sh_}"')
                simg = f'<img class="duo" {src}><img class="col" {src}>'
            strips.append(f'<a class="strip s-{cls}" href="#{k}" style="--i:{n}">{simg}<span class="s-lbl"><span class="s-pos">{num}</span>'
                          + (f'<span class="s-nm s-logo" translate="no">{a["logo"].replace("@", rel)}</span>'   # 03.12 Ваня: «и давай лого сделаем» — лого как в блоке
                             f'<span class="s-sub" translate="no">{esc(" · ".join(x for x in (f"v{ver}" if ver else "", " / ".join(x["year"] for x in reversed(mine))) if x))}</span></span></a>'
                             if a.get("logo") else
                             f'<span class="s-nm" translate="no">{esc(word)}</span><span class="s-sub" translate="no">{esc(sub)}</span></span></a>'))
            nav.append(f'<a href="#{k}" translate="no">{esc(word)}</a>')

            def link(u, label, c=None, tr=False):
                cl = f' class="btn {c}"' if c else ""
                no = "" if tr else ' translate="no"'
                return f'<a{cl} href="{esc(u)}" target="_blank" rel="noopener"{no}>{label}</a>'
            # 04.12 (Ваня: «2 кнопки было скачать и сайт и остальное мелкими ссылками») — крупные кнопки только «Завантажити» и «Сайт»,
            # все остальное — мелкими ссылками строкой (как до 03.12); сетку карточек убрал
            cta = []
            if cfg.get(f"{k}_site"):
                cta.append(link(cfg[f"{k}_site"].rstrip("/") + "/" + path_of(L), T["b_site"], "b1", True))
            if cfg.get(f"{k}_download"):
                cta.append(link(cfg[f"{k}_download"], T["b_download"], "b2", True))
            more = []
            if cfg.get(f"{k}_steamos"):   # 02.12: zip для Steam Deck / SteamOS (второй файл релиза)
                more.append(link(cfg[f"{k}_steamos"], "Steam Deck"))
            if cfg.get(f"{k}_code"):
                more.append(link(cfg[f"{k}_code"], T["b_code"], None, True))
            for key, label in (("nfsmods", "NFSMods"), ("nexus", "Nexus Mods"), ("nfsaddons", "NFSAddons")):   # подписи — имена сайтов
                if cfg.get(f"{k}_{key}"):
                    if key == "nexus" and cfg[f"{k}_{key}"] == "BUSTED":
                        more.append('<div class="btn busted" role="img" aria-label="BUSTED: Nexus Mods link seized"><i class="busted-staple left" aria-hidden="true"></i><span class="busted-top" translate="no">BUSTED</span><span class="busted-mid" translate="no">NEXUS MODS</span><span class="busted-bottom" translate="no">LINK SEIZED</span><i class="busted-staple right" aria-hidden="true"></i></div>')
                    else:
                        more.append(link(cfg[f"{k}_{key}"], label))
            if cfg.get(f"{k}_guide"):     # 18.11: Steam-гайд на языке страницы (<k>_guide_<яз>), нет своего — общий (EN)
                more.insert(0, link(cfg.get(f"{k}_guide_{L}", cfg[f"{k}_guide"]), "Steam"))   # 04.12 макеты Вани: Steam первым
            for part in cfg.get(f"{k}_guides", "").split(";"):   # 02.12: гайд на каждую игру постера (HP) — «Игра | ссылка ; …»
                gn, _, u = part.partition("|")
                if u.strip():
                    more.append(link(u.strip(), f"Steam · {esc(gn.strip())}"))

            # 04.12 (Ваня: «2 раза написано нфс, можно 1 раз 2010 / 2020») — несколько игр одной программы — одна строка: годы через « / » + имя первой
            game_lines = f'<span><b>{" / ".join(x["year"] for x in mine)}</b> · {esc(mine[0]["name"])}</span>' if mine else ""
            pimg = ""
            if art:
                cv = a.get("car"); cst = (f' style="--cl:{cv[0]};--ct:{cv[1]};--cr:{cv[2]};--cb:{cv[3]};--ar:{a["h"] / a["w"]:.4f}"' if cv else "")
                pimg = (f'<div class="p-art"{cst}><img src="{rel}art/{k}.jpg" srcset="{rel}art/{k}-960.jpg 960w, {rel}art/{k}.jpg {a["w"]}w" '
                        f'sizes="(max-width:900px) 100vw, 74vw" alt="{esc(mine[-1]["name"])}" width="{a["w"]}" height="{a["h"]}" loading="lazy"></div>')
            logo = a.get("logo", "").replace("@", rel) or f'<span class="lg-any" translate="no">{esc(word)} <i>{esc(sig)}</i></span>'
            posters.append(
                f'<section class="poster p-{cls}{" flip" if n % 2 else ""}" id="{k}" aria-labelledby="{k}-h">\n'
                + a.get("before", "") + pimg + a.get("after", "")
                # 04.12 (Ваня: «убирай их вообще») — большие слова-фон UNBOUND / HOT PURSUIT / HEAT из карточек убраны
                + f'<div class="p-in"><div class="p-box rv">\n<p class="p-top"><span class="p-num">{num}</span><span class="p-game">{game_lines}</span></p>\n'
                + f'<h2 class="p-logo" id="{k}-h">{logo}</h2>\n'
                + f'<p class="p-meta"><span class="st">{T["st_" + st]}</span>' + (f'<span class="vr">v{esc(ver)}</span>' if ver else "") + "</p>\n"
                + (f'<div class="p-cta">{"".join(cta)}</div>\n' if cta else "")
                + (f'<ul class="p-more">{"".join(f"<li>{x}</li>" for x in more)}</ul>\n' if more else "")
                + "</div></div>\n</section>")

        for g in games:
            small, big = split_name(g["name"])
            st, k = g["st"], g["prog"]
            if st == "wait":
                stat = (f'<span class="q" title="{esc(plain(T["st_wait"]))} — {esc(plain(T["l_wait"]))}">'
                        f'<i aria-hidden="true">?</i><span class="vh">{T["st_wait"]}</span></span>')
            else:
                stat = f'<span class="chip {st}">{T["st_" + st]}</span>'
            inner = (f'<span class="y">{g["year"]}</span><span class="n">'
                     + (f'<small>{esc(small)}</small>' if small else "") + f'{esc(big)}</span>{stat}')
            cl = f"{st} {ART.get(k, {}).get('cls', k)}".strip()
            rows.append(f'<li class="{cl}">' + (f'<a class="r" href="#{esc(k)}">{inner}</a>' if k else f'<div class="r">{inner}</div>')
                        + "</li>")

        # --- SEO в <head> ---
        head = [
            f"<title>{esc(title)}</title>",
            f'<meta name="description" content="{esc(desc)}">',
            f'<link rel="canonical" href="{esc(me)}">',
        ]
        head += [f'<link rel="alternate" hreflang="{X}" href="{esc(url_of(X))}">' for X in langs]
        head.append(f'<link rel="alternate" hreflang="x-default" href="{esc(url_of(cfg.get("x_default", main_lang)))}">')
        head += [
            '<meta property="og:type" content="website">',
            f'<meta property="og:site_name" content="{SITE_NAME}">',
            f'<meta property="og:title" content="{esc(title)}">',
            f'<meta property="og:description" content="{esc(desc)}">',
            f'<meta property="og:url" content="{esc(me)}">',
            f'<meta property="og:locale" content="{esc(plain(T["og_locale"]))}">',
        ]
        head += [f'<meta property="og:locale:alternate" content="{esc(plain(get_text(X, "og_locale")))}">'
                 for X in langs if X != L]
        og_img = (ROOT / "static" / "og.jpg").exists()   # 15.11: картинка превью ссылки 1200×630 (исходник — ../dizajn/og.html)
        if og_img:
            head += [f'<meta property="og:image" content="{esc(base)}og.jpg">',
                     '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                     '<meta property="og:image:alt" content="NFS Own Music">']
        head += [
            f'<meta name="twitter:card" content="{"summary_large_image" if og_img else "summary"}">',
            f'<meta name="twitter:title" content="{esc(title)}">',
            f'<meta name="twitter:description" content="{esc(desc)}">',
        ]
        if og_img:
            head.append(f'<meta name="twitter:image" content="{esc(base)}og.jpg">')
        if cfg.get("google_verify"):
            head.append(f'<meta name="google-site-verification" content="{esc(cfg["google_verify"])}">')
        apps, seen_apps = [], set()
        for g in games:
            if g["st"] != "ready" or g["prog"] in seen_apps:   # 21.11: программа на две игры (hp) — одна запись
                continue
            k = g["prog"]
            seen_apps.add(k)
            app = {"@type": "SoftwareApplication", "name": cfg[k + "_name"],
                   "applicationCategory": "GameApplication", "operatingSystem": "Windows 10, Windows 11",
                   "url": cfg[k + "_site"].rstrip("/") + "/" + path_of(L),
                   "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                   "license": "https://www.gnu.org/licenses/gpl-3.0.html"}
            if cfg.get(k + "_version"):
                app["softwareVersion"] = cfg[k + "_version"]
            if cfg.get(k + "_download"):
                app["downloadUrl"] = cfg[k + "_download"]
            apps.append(app)
        ld = {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": SITE_NAME,
            "url": me,
            "inLanguage": HTML_LANG.get(L, L),
            "description": desc,
            "author": {"@type": "Person", "name": "Kitivski", "url": cfg["kitivski"]},
            "creditText": "Kitivski + Claude",
            "about": {"@type": "VideoGameSeries", "name": "Need for Speed"},
            "hasPart": apps,
            "sameAs": [cfg["github"]],
        }
        ld_txt = json.dumps(ld, ensure_ascii=False, indent=1).replace("</", "<\\/")
        head.append(f'<script type="application/ld+json">\n{ld_txt}\n</script>')

        langs_nav = "".join(
            f'<a href="{href_to(X)}" hreflang="{X}" lang="{HTML_LANG.get(X, X)}"'
            + (' aria-current="page"' if X == L else "")
            + f'><b>{LABEL.get(X, X.upper())}</b>{esc(plain(get_text(X, "lang_name")))}</a>'
            for X in langs)
        cur_label = f'<span class="lc"><b>{LABEL.get(L, L.upper())}</b><span> · {esc(plain(T["lang_name"]))}</span></span>'
        pages = {X: {"t": plain(get_text(X, "suggest")), "href": href_to(X)} for X in langs}
        n_ready = sum(1 for g in games if g["st"] == "ready")

        special = {
            "lang": HTML_LANG.get(L, L), "code": L, "cls": "cjk" if L in CJK else "", "rel": rel, "home": href_to(L),
            "head": "\n".join(head), "langs": langs_nav, "cur_label": cur_label,
            "strips": "\n".join(strips), "nav": "".join(nav), "posters": "\n\n".join(posters), "games": "\n".join(rows),
            "css": f"{rel}a.css?v={css_ver}", "podval_css": f"{rel}podval.css?v={podval_ver}",
            "podval": podval(L, cfg, series_href="#games", series_label=plain(T["series_h"]), note=T["foot"], ai_note=T["ai_note"]),
            "count": f"{n_ready} / {len(games)}",
            "pages_json": json.dumps(pages, ensure_ascii=False).replace("</", "<\\/"),
        }

        def fill(m):
            kind, key, attr = m.group(1), m.group(2), m.group(3)
            if kind == "!":
                if key not in special:
                    fail(f"shablon.html: неизвестное {{{{!{key}}}}}")
                return special[key]
            if kind == "@":
                if key not in cfg:
                    fail(f"shablon.html: {{{{@{key}}}}} — нет такого ключа в sajt.txt")
                return esc(cfg[key])
            v = T[key]
            return esc(plain(v)) if attr else v
        page = re.sub(r"\{\{([!@]?)([\w .-]+?)(\|attr)?\}\}", fill, template)
        if "{{" in page:
            fail(f"{L}: в странице остались {{{{...}}}} — проверь shablon.html")
        dest = OUT / path_of(L) / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page, encoding="utf-8")
        print(f"  {L:3} -> gotovo/{path_of(L)}index.html   «{title}»")

    # --- sitemap.xml (отдать в Google Search Console / Bing Webmaster) ---
    xdef = cfg.get("x_default", main_lang)
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for L in langs:
        rows.append(f"  <url>\n    <loc>{esc(url_of(L))}</loc>\n    <lastmod>{today}</lastmod>")
        rows += [f'    <xhtml:link rel="alternate" hreflang="{X}" href="{esc(url_of(X))}"/>' for X in langs]
        rows.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{esc(url_of(xdef))}"/>')
        rows.append("  </url>")
    rows.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("  sitemap.xml   (robots.txt не нужен: для адреса с /NFSOwnMusic/ поисковики его не читают)")

    seen = set()
    for w in warnings:
        if w not in seen:
            seen.add(w)
            print("  ! " + w)
    print(f"Готово: {len(langs)} страниц, игр {len(games)}. Папка: {OUT}")
    return cfg


def prosmotr():
    import functools
    import http.server
    import webbrowser
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    print(f"Просмотр: http://localhost:{PORT}/  (закрой это окно — просмотр остановится)")
    webbrowser.open(f"http://localhost:{PORT}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def opublikovat(cfg):
    if not (OUT / ".git").exists():
        fail("gotovo/ не подключена к GitHub (нет .git) — попроси Claude подключить ветку gh-pages")

    def git(where, *args, check=True):
        r = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, encoding="utf-8")
        if check and r.returncode != 0:
            fail("git " + " ".join(args) + "\n" + (r.stderr or r.stdout))
        return r
    # 1) исходник сайта (тексты, шаблон, списки) -> main: чтобы он тоже был на GitHub
    git(ROOT, "add", "-A", ".")
    if git(ROOT, "diff", "--cached", "--quiet", "--", ".", check=False).returncode:
        git(ROOT, "commit", "-q", "-m", "Site source update", "--", ".")
        git(ROOT, "push", "-q", "origin", "HEAD:main")
        print("Исходник -> GitHub (main)")
    # 2) готовый сайт -> gh-pages
    git(OUT, "add", "-A")
    if not git(OUT, "status", "--porcelain").stdout.strip():
        print("Сайт не изменился — на GitHub отправлять нечего.")
        return
    git(OUT, "commit", "-q", "-m", "Site update")
    git(OUT, "push", "-q", "origin", "gh-pages")
    print("Отправлено на GitHub. Сайт обновится через 1-2 минуты: " + cfg["base_url"])


if __name__ == "__main__":
    c = main()
    if "--prosmotr" in sys.argv:
        prosmotr()
    elif "--opublikovat" in sys.argv:
        opublikovat(c)
