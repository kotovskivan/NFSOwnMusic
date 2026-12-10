# -*- coding: utf-8 -*-
"""
Общий подвал NFS Own Music — один кусок для хаба и сайтов программ: эта разметка + podval.css рядом.
Как поставить на другой сайт — README.txt рядом.

    from podval import podval
    html = podval(L, cfg, series_href="#games", series_label="Уся серія", note="…дисклеймер…", ai_note="…")

L    — код языка (14, как у всех сайтов серии)
cfg  — словарь из sajt.txt ХАБА (в нем все адреса: <программа>_*, youtube, twitch, kitivski, github_user, bug, claude, base_url)
note, ai_note — готовый HTML / текст с того сайта, куда ставится подвал
"""
import html

PROGRAMS = ("unbound", "hp", "heat")          # порядок колонок — как на хабе
MAIN = "uk"                                    # главный язык: у всех сайтов серии он в корне, остальные в /xx/

# подписи: сайт | скачать | гайд в Steam | профиль Steam | мы в сети | проект | сообщить об ошибке
KEYS = ("site", "download", "guide", "profile", "follow", "project", "bug")
T = {
    "uk": ("Сайт", "Завантажити", "Гайд у Steam", "Профіль Steam", "Ми в мережі", "Проєкт", "Повідомити про помилку"),
    "en": ("Website", "Download", "Steam guide", "Steam profile", "Follow", "Project", "Report a bug"),
    "de": ("Webseite", "Herunterladen", "Steam-Guide", "Steam-Profil", "Folgen", "Projekt", "Fehler melden"),
    "es": ("Sitio web", "Descargar", "Guía en Steam", "Perfil de Steam", "Síguenos", "Proyecto", "Informar de un error"),
    "fr": ("Site", "Télécharger", "Guide Steam", "Profil Steam", "Suivre", "Projet", "Signaler un bug"),
    "it": ("Sito", "Scarica", "Guida su Steam", "Profilo Steam", "Seguici", "Progetto", "Segnala un bug"),
    "pl": ("Strona", "Pobierz", "Poradnik Steam", "Profil Steam", "Obserwuj", "Projekt", "Zgłoś błąd"),
    "pt": ("Site", "Baixar", "Guia na Steam", "Perfil Steam", "Siga", "Projeto", "Relatar um erro"),
    "tr": ("Web sitesi", "İndir", "Steam rehberi", "Steam profili", "Takip et", "Proje", "Hata bildir"),
    "ru": ("Сайт", "Скачать", "Гайд в Steam", "Профиль Steam", "Мы в сети", "Проект", "Сообщить об ошибке"),
    "zh": ("网站", "下载", "Steam 指南", "Steam 个人资料", "关注我们", "项目", "报告错误"),
    "ja": ("サイト", "ダウンロード", "Steam ガイド", "Steam プロフィール", "フォロー", "プロジェクト", "不具合を報告"),
    "ko": ("사이트", "다운로드", "Steam 가이드", "Steam 프로필", "팔로우", "프로젝트", "버그 신고"),
    "fi": ("Sivusto", "Lataa", "Steam-opas", "Steam-profiili", "Seuraa", "Projekti", "Ilmoita virheestä"),
}


def _e(s):
    return html.escape(s, quote=True)


def _a(url, label, name=False, ext=True):
    """name=True — имя сайта / площадки, браузерный переводчик его не трогает."""
    if not url:
        return ""
    tail = ' target="_blank" rel="noopener"' if ext else ""
    no = ' translate="no"' if name else ""
    return f'<li><a href="{_e(url)}"{tail}{no}>{_e(label)}</a></li>'


def _sealed_nexus():
    return ('<li><div class="nomf-seized" role="img" aria-label="BUSTED: Nexus Mods link seized">'
            '<i class="nomf-seized-staple left" aria-hidden="true"></i>'
            '<span class="busted-top" translate="no">BUSTED</span>'
            '<span class="busted-mid" translate="no">NEXUS MODS</span>'
            '<span class="busted-bottom" translate="no">LINK SEIZED</span>'
            '<i class="nomf-seized-staple right" aria-hidden="true"></i></div></li>')


def _col(title, items, cls="", name=False, st=False):
    items = "".join(items)
    if not items:
        return ""
    no = ' translate="no"' if name else ""
    head = _e(title)
    if st and " " in title:   # 03.12: «Soundtrack» второй строкой у всех программ (Ваня: Heat был в одну строку)
        a, b = title.rsplit(" ", 1)
        head = f'{_e(a)} <span class="nomf-st">{_e(b)}</span>'
    return f'<div class="nomf-col {cls}"><h3{no}>{head}</h3><ul>{items}</ul></div>'


def podval(L, cfg, *, series_href, series_label, note, ai_note):
    t = dict(zip(KEYS, T.get(L) or T["en"]))
    path = "" if L == MAIN else f"{L}/"
    hub = cfg["base_url"].rstrip("/") + "/" + path

    cols = []
    for k in PROGRAMS:
        if not cfg.get(f"{k}_name"):
            continue
        site = cfg.get(f"{k}_site", "")
        items = [
            _a(site.rstrip("/") + "/" + path if site else "", t["site"]),
            _a(cfg.get(f"{k}_download", ""), t["download"]),
            _a(cfg.get(f"{k}_steamos", ""), "Steam Deck", True),
            _a(cfg.get(f"{k}_drive", ""), "Google Drive", True),
            _a(cfg.get(f"{k}_code", ""), "GitHub", True),
            (_sealed_nexus() if cfg.get(f"{k}_nexus", "").strip().upper() == "BUSTED"
             else _a(cfg.get(f"{k}_nexus", ""), "Nexus Mods", True)),
            _a(cfg.get(f"{k}_nfsmods", ""), "NFSMods", True),
            _a(cfg.get(f"{k}_nfsaddons", ""), "NFSAddons", True),
        ]
        if cfg.get(f"{k}_guide"):
            items.append(_a(cfg.get(f"{k}_guide_{L}", cfg[f"{k}_guide"]), t["guide"]))
        for part in cfg.get(f"{k}_guides", "").split(";"):
            game, _, url = part.partition("|")
            if url.strip():
                items.append(_a(url.strip(), f'{t["guide"]} · {game.strip()}'))
        cols.append(_col(cfg[f"{k}_name"], items, f"nomf-{k}", True, st=True))

    cols.append(_col(t["follow"], [
        _a(cfg.get("youtube", ""), "YouTube", True),
        _a(cfg.get("twitch", ""), "Twitch", True),
        _a(cfg.get("kitivski", ""), t["profile"]),
        _a(cfg.get("github_user", ""), "GitHub", True),
    ]))
    cols.append(_col(t["project"], [
        _a(hub, "NFS Own Music", True, False),
        _a(series_href, series_label, False, False),
        _a(cfg.get("bug", ""), t["bug"]),
        _a(cfg.get("github", ""), "GitHub · NFS Own Music", True),
        _a(cfg.get("claude", ""), "Claude", True),
    ]))

    return ('<footer class="nomf">\n<div class="nomf-in">\n<div class="nomf-cols">\n' + "\n".join(c for c in cols if c) + "\n</div>\n"
            f'<div class="nomf-base"><p>{note}</p><p><span translate="no">Kitivski + Claude</span> · {ai_note}</p></div>\n'
            '<p class="nomf-mark" aria-hidden="true" translate="no">NFS Own Music</p>\n</div>\n</footer>')
