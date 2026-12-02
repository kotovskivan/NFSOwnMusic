ОБЩИЙ ПОДВАЛ NFS Own Music (02.12.2026) — колонки: Unbound / Hot Pursuit / Heat / «Мы в сети» / «Проект», 14 языков.

  podval.py   разметка и подписи (функция podval)
  podval.css  стиль, все классы nomf-*
  Адреса — ТОЛЬКО в sajt.txt хаба (папка выше): <программа>_site/_download/_steamos/_drive/_code/_nexus/_nfsmods/_nfsaddons/_guide*,
  youtube, twitch, kitivski, github_user, bug, claude.

ПОСТАВИТЬ НА САЙТ ПРОГРАММЫ
  1. Скопировать podval.py к sobrat.py того сайта (или добавить эту папку в sys.path), podval.css -> в static\.
  2. В sobrat.py: прочитать sajt.txt хаба тем же read_kv и вызвать
       podval(L, hub_cfg, series_href=hub_cfg["base_url"] + ("" if L == "uk" else L + "/") + "#games",
              series_label=<«Вся серия» на языке L>, note=<дисклеймер сайта>, ai_note=<«переводы — ИИ»>)
  3. В шаблоне заменить старый <footer>…</footer> на результат и подключить <link rel="stylesheet" href="…podval.css">
     (после основного стиля). Свои правила на голые footer / footer p в том шаблоне убрать, иначе перебьют.
  4. Шрифты Google (Sofia Sans Extra Condensed, IBM Plex Sans) не обязательны: свои — через --nomf-disp / --nomf-body.

НЕ НАЙДЕНО В ФАЙЛАХ СТАНЦИИ (не выдумано, в подвале нет): профиль автора на Nexus Mods, NFSMods, NFSAddons;
Discord / Telegram / Instagram / TikTok / X, если они есть.
