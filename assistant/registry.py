"""Справочник: все сущности, которые ассистент знает. Добавить сайт/программу/клавишу = добавить одну строку.

Формат строк: поля через "|", синонимы через ";" (первый синоним — название, которое ассистент произносит).
"""


def _rows(text, n):
    out = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        f = [x.strip() for x in line.split("|")]
        assert len(f) == n, line
        out.append(f)
    return out


def _al(s):
    return [a.strip() for a in s.split(";") if a.strip()]


# ------------------------------------------------------------------ САЙТЫ: синонимы | адрес
SITES = {r[0].split(";")[0]: (_al(r[0]), r[1]) for r in _rows("""
ютуб;youtube;ютьюб;ютубчик;видеохостинг|https://youtube.com
гугл;google;гугл поиск|https://www.google.com
яндекс;yandex;яндекс поиск|https://yandex.ru
вк;вконтакте;контакт|https://vk.com
одноклассники;ок|https://ok.ru
телеграм веб;телеграм;телега;telegram|https://web.telegram.org
ватсап;whatsapp;вотсап|https://web.whatsapp.com
фейсбук;facebook|https://facebook.com
инстаграм;instagram;инста|https://instagram.com
твиттер;twitter;икс|https://x.com
тикток;tiktok;тик ток|https://tiktok.com
реддит;reddit|https://reddit.com
линкедин;linkedin|https://linkedin.com
пинтерест;pinterest|https://pinterest.com
твич;twitch|https://twitch.tv
дискорд веб;дискорд сайт|https://discord.com/app
гмайл;gmail;почта гугл;гугл почта|https://mail.google.com
яндекс почта;почта яндекс|https://mail.yandex.ru
майл ру;mail ru;мейл|https://mail.ru
аутлук веб;outlook почта|https://outlook.live.com
почта;электронная почта;письма;емейл|https://mail.google.com
гугл диск;google drive;облако гугл|https://drive.google.com
гугл документы;google docs;гугл докс|https://docs.google.com
гугл таблицы;google sheets|https://sheets.google.com
гугл презентации;google slides|https://slides.google.com
гугл календарь;календарь;google calendar|https://calendar.google.com
гугл карты;карты;карту;навигатор;google maps|https://maps.google.com
яндекс карты|https://yandex.ru/maps
двагис;2гис;2gis|https://2gis.ru
гугл переводчик;переводчик;перевод;google translate|https://translate.google.com
яндекс переводчик|https://translate.yandex.ru
дипл;deepl|https://www.deepl.com/translator
википедия;вики;энциклопедия;wikipedia|https://ru.wikipedia.org
английская википедия;wikipedia en|https://en.wikipedia.org
викисловарь;wiktionary|https://ru.wiktionary.org
грамота ру;грамота;проверка орфографии|https://gramota.ru
гитхаб;github;гит|https://github.com
гитлаб;gitlab|https://gitlab.com
стэковерфлоу;stackoverflow;стак оверфлоу|https://stackoverflow.com
хабр;habr;хабрахабр|https://habr.com
пикабу;pikabu|https://pikabu.ru
дзен;яндекс дзен|https://dzen.ru
кинопоиск;фильмы онлайн;кино онлайн|https://www.kinopoisk.ru
иви;ivi|https://www.ivi.ru
окко;okko|https://okko.tv
нетфликс;netflix|https://netflix.com
рутуб;rutube|https://rutube.ru
вк видео|https://vkvideo.ru
ютуб музыка;youtube music|https://music.youtube.com
яндекс музыка;музыка;музыку;послушать музыку|https://music.yandex.ru
спотифай веб;spotify веб|https://open.spotify.com
саундклауд;soundcloud|https://soundcloud.com
вк музыка|https://vk.com/audio
авито;объявления;барахолка;avito|https://www.avito.ru
озон;ozon|https://www.ozon.ru
вайлдберриз;wildberries;вб|https://www.wildberries.ru
яндекс маркет;маркет|https://market.yandex.ru
алиэкспресс;aliexpress;али|https://aliexpress.ru
амазон;amazon|https://amazon.com
ебей;ebay|https://ebay.com
сбермегамаркет;мегамаркет|https://megamarket.ru
днс;dns;днс шоп|https://www.dns-shop.ru
мвидео;м видео|https://www.mvideo.ru
ситилинк;citilink|https://www.citilink.ru
леруа мерлен;леруа|https://leroymerlin.ru
икея;ikea|https://www.ikea.com
ламода;lamoda|https://www.lamoda.ru
яндекс еда;доставка еды|https://eda.yandex.ru
вкусвилл|https://vkusvill.ru
госуслуги;gosuslugi|https://www.gosuslugi.ru
налоговая;налоговая служба;налоги|https://www.nalog.gov.ru
сбербанк онлайн;сбер;сбербанк|https://online.sberbank.ru
тинькофф;т банк;t bank|https://www.tbank.ru
альфа банк;альфа|https://alfabank.ru
втб|https://www.vtb.ru
хедхантер;хх;поиск работы;вакансии;hh|https://hh.ru
суперджоб;superjob|https://www.superjob.ru
хабр карьера|https://career.habr.com
чат джипити;chatgpt;чатгпт;чат гпт|https://chatgpt.com
клод;claude;клауд|https://claude.ai
джемини;gemini|https://gemini.google.com
перплексити;perplexity|https://www.perplexity.ai
яндекс алиса;алиса|https://alice.yandex.ru
прогноз погоды;погода;прогноз;яндекс погода|https://yandex.ru/pogoda
гисметео;gismeteo|https://www.gismeteo.ru
яндекс новости;новости|https://dzen.ru/news
лента ру;лента|https://lenta.ru
рбк;rbc|https://www.rbc.ru
риа новости;риа|https://ria.ru
бибиси;bbc|https://www.bbc.com
спортс ру;спорт;sports ru|https://www.sports.ru
чемпионат;championat|https://www.championat.com
ржд;поезда;железная дорога|https://www.rzd.ru
аэрофлот;aeroflot|https://www.aeroflot.ru
авиасейлс;авиабилеты;aviasales|https://www.aviasales.ru
букинг;booking;бронирование отелей|https://www.booking.com
трипадвайзор;tripadvisor|https://www.tripadvisor.ru
стим веб;steam сайт|https://store.steampowered.com
эпик геймс;epic games сайт|https://store.epicgames.com
курсера;coursera|https://www.coursera.org
степик;stepik|https://stepik.org
хан академи;khan academy|https://www.khanacademy.org
дуолинго;duolingo|https://www.duolingo.com
юдеми;udemy|https://www.udemy.com
канва;canva|https://www.canva.com
фигма;figma|https://www.figma.com
ношн;notion|https://www.notion.so
трелло;trello|https://trello.com
миро;miro|https://miro.com
зум веб;zoom сайт|https://zoom.us
гугл мит;google meet;видеозвонок|https://meet.google.com
эн пи эм;npm|https://www.npmjs.com
пайпи;pypi|https://pypi.org
мдн;mdn|https://developer.mozilla.org
w3schools;даблью три скулс|https://www.w3schools.com
кодпен;codepen|https://codepen.io
реплит;replit|https://replit.com
литкод;leetcode|https://leetcode.com
докер хаб;docker hub|https://hub.docker.com
дропбокс;dropbox|https://dropbox.com
яндекс диск;диск яндекс|https://disk.yandex.ru
мега;mega|https://mega.nz
спидтест;speedtest;проверка скорости интернета|https://www.speedtest.net
вольфрам альфа;wolframalpha|https://www.wolframalpha.com
десмос;desmos;график функций|https://www.desmos.com/calculator
веб архив;archive org;internet archive|https://archive.org
временная почта;temp mail|https://temp-mail.org
имдб;imdb|https://www.imdb.com
кинопоиск плюс;яндекс плюс|https://plus.yandex.ru
""", 2)}

# ------------------------------------------------------------------ ПРОГРАММЫ: синонимы | Windows | macOS | Linux  ("-" нет)
APPS = {r[0].split(";")[0]: (_al(r[0]), {"windows": r[1], "darwin": r[2], "linux": r[3]}) for r in _rows("""
калькулятор;счетчик;calculator|calc|open -a Calculator|gnome-calculator
блокнот;текстовый редактор;нотпад;notepad|notepad|open -a TextEdit|gedit
проводник;файловый менеджер;менеджер файлов;файлы|explorer|open ~|xdg-open .
терминал;консоль;командная строка;cmd;командную строку|cmd|open -a Terminal|x-terminal-emulator
повершелл;powershell|powershell|-|pwsh
диспетчер задач;таск менеджер;список процессов;мониторинг системы|taskmgr|open -a 'Activity Monitor'|gnome-system-monitor
панель управления;control panel|control|-|-
редактор реестра;реестр;regedit|regedit|-|-
диспетчер устройств|devmgmt.msc|-|-
управление дисками|diskmgmt.msc|-|gnome-disks
службы виндовс;службы|services.msc|-|-
просмотр событий;журнал событий|eventvwr|open -a Console|-
монитор ресурсов|resmon|-|-
сведения о системе|msinfo32|open -a 'System Information'|-
диагностика directx;dxdiag|dxdiag|-|-
очистка диска|cleanmgr|-|baobab
экранная клавиатура|osk|-|onboard
экранная лупа;лупа|magnify|-|-
таблица символов|charmap|open -a 'Character Viewer'|gucharmap
ножницы;snipping tool|snippingtool|-|gnome-screenshot
рисовалка;паинт;paint;графический редактор;порисовать|mspaint|open -a Preview|pinta
вордпад;wordpad|write|-|-
удаленный рабочий стол;rdp|mstsc|-|remmina
камера;веб камера;вебку;камеру|start microsoft.windows.camera:|open -a 'Photo Booth'|cheese
часы;будильники и часы|start ms-clock:|open -a Clock|gnome-clocks
календарь приложение|start outlookcal:|open -a Calendar|gnome-calendar
фотографии;фото приложение|start ms-photos:|open -a Photos|shotwell
магазин приложений;microsoft store;магазин|start ms-windows-store:|open -a 'App Store'|gnome-software
карты приложение|start bingmaps:|open -a Maps|gnome-maps
хбокс;xbox|start xbox:|-|-
запись голоса;диктофон|start ms-soundrecorder:|open -a 'Voice Memos'|gnome-sound-recorder
ворд;word;майкрософт ворд;microsoft word|start winword|open -a 'Microsoft Word'|libreoffice --writer
эксель;excel;майкрософт эксель|start excel|open -a 'Microsoft Excel'|libreoffice --calc
повер поинт;powerpoint;презентации;пауэрпоинт|start powerpnt|open -a 'Microsoft PowerPoint'|libreoffice --impress
аутлук;outlook|start outlook|open -a 'Microsoft Outlook'|thunderbird
ванноут;onenote|start onenote|open -a 'Microsoft OneNote'|-
аксесс;access|start msaccess|-|-
либре офис;libreoffice|start soffice|open -a LibreOffice|libreoffice
тимс;teams;майкрософт тимс|start msteams:|open -a 'Microsoft Teams'|teams
скайп;skype|start skype:|open -a Skype|skypeforlinux
зум;zoom;зум приложение|start zoommtg:|open -a zoom.us|zoom
слэк;slack|start slack:|open -a Slack|slack
телеграм приложение;телеграм десктоп;telegram desktop|start tg:|open -a Telegram|telegram-desktop
ватсап приложение;whatsapp desktop|start whatsapp:|open -a WhatsApp|-
вайбер;viber|start viber|open -a Viber|viber
дискорд;discord|start discord:|open -a Discord|discord
стим;steam|start steam:|open -a Steam|steam
эпик лаунчер;epic games launcher|start com.epicgames.launcher:|open -a 'Epic Games Launcher'|-
спотифай;spotify|start spotify:|open -a Spotify|spotify
ви эл си;vlc;видеоплеер;плеер|start vlc|open -a VLC|vlc
обс;obs;запись экрана;obs studio|start obs64|open -a OBS|obs
аудасити;audacity|start audacity|open -a Audacity|audacity
гимп;gimp|start gimp|open -a GIMP|gimp
блендер;blender|start blender|open -a Blender|blender
фотошоп;photoshop|start photoshop|open -a 'Adobe Photoshop 2024'|-
иллюстратор;illustrator|start illustrator|open -a 'Adobe Illustrator'|inkscape
премьер;premiere pro|start premiere|open -a 'Adobe Premiere Pro 2024'|kdenlive
давинчи;davinci resolve|start resolve|open -a 'DaVinci Resolve'|resolve
инкскейп;inkscape|start inkscape|open -a Inkscape|inkscape
хром;chrome;гугл хром;хромиум|start chrome|open -a 'Google Chrome'|google-chrome
фаерфокс;firefox;лиса;огненный лис|start firefox|open -a Firefox|firefox
едж;edge;эдж;майкрософт едж|start msedge|open -a 'Microsoft Edge'|microsoft-edge
опера;opera|start opera|open -a Opera|opera
брейв;brave|start brave|open -a 'Brave Browser'|brave-browser
яндекс браузер|start browser|open -a 'Yandex'|yandex-browser
вивальди;vivaldi|start vivaldi|open -a Vivaldi|vivaldi
тор браузер;tor browser|start torbrowser|open -a 'Tor Browser'|torbrowser-launcher
визуал студио код;vs code;vscode;вс код;код редактор|start code|open -a 'Visual Studio Code'|code
визуал студио;visual studio|start devenv|-|-
пайчарм;pycharm|start pycharm64|open -a PyCharm|pycharm
идея;intellij idea;интеллиджей|start idea64|open -a 'IntelliJ IDEA'|idea
андроид студио;android studio|start studio64|open -a 'Android Studio'|android-studio
саблайм;sublime text|start sublime_text|open -a 'Sublime Text'|subl
нотпад плюс плюс;notepad++|start notepad++|-|-
гит баш;git bash|start git-bash|-|-
докер;docker desktop|start docker desktop|open -a Docker|-
постман;postman|start postman|open -a Postman|postman
семь зип;7zip;архиватор|start 7zFM|open -a Archive Utility|file-roller
винрар;winrar|start winrar|-|-
кьюбиттор;qbittorrent;торрент|start qbittorrent|open -a qBittorrent|qbittorrent
энидеск;anydesk|start anydesk|open -a AnyDesk|anydesk
тимвьювер;teamviewer|start teamviewer|open -a TeamViewer|teamviewer
вирт бокс;virtualbox|start virtualbox|open -a VirtualBox|virtualbox
виндовс медиаплеер;медиаплеер|start wmplayer|open -a QuickTime Player|totem
скриншотер;lightshot|start lightshot|-|-
паинт тул сай;krita;крита|start krita|open -a Krita|krita
оркад;autocad;автокад|start acad|open -a AutoCAD|-
матлаб;matlab|start matlab|open -a MATLAB|matlab
джупитер;jupyter;юпитер ноутбук|start jupyter-notebook|jupyter-notebook|jupyter-notebook
питон консоль;python;интерпретатор питона|start python|python3|python3
""", 4)}

# ------------------------------------------------------------------ НАСТРОЙКИ: синонимы | страница Windows (ms-settings:) | панель GNOME
SETTINGS = {r[0].split(";")[0]: (_al(r[0]), r[1], r[2]) for r in _rows("""
настройки вайфая;настройки wifi;вай фай;wifi настройки|network-wifi|wifi
настройки блютуз;блютуз;bluetooth|bluetooth|bluetooth
настройки экрана;параметры экрана;разрешение экрана;дисплей|display|display
настройки звука;звук настройки;параметры звука|sound|sound
настройки батареи;электропитание;питание|batterysaver|power
настройки сети;сеть настройки|network|network
настройки впн;vpn;впн|network-vpn|network
настройки хранилища;хранилище;память компьютера|storagesense|system
настройки приложений;установленные программы;удалить программу|appsfeatures|applications
приложения по умолчанию;программы по умолчанию|defaultapps|default-apps
обновления виндовс;центр обновлений;обновление системы;проверить обновления|windowsupdate|software-properties
конфиденциальность;настройки приватности|privacy|privacy
персонализация;оформление|personalization|background
обои;фон рабочего стола;сменить обои|personalization-background|background
темы оформления;темы|themes|appearance
экран блокировки|lockscreen|screen
панель задач настройки|taskbar|dock
язык и регион;язык системы;регион|regionlanguage|region
дата и время настройки;часовой пояс;настройка времени|dateandtime|datetime
учетные записи;аккаунты пользователей;пользователи|yourinfo|user-accounts
уведомления настройки|notifications|notifications
не беспокоить;режим фокусировки;фокусировка|quiethours|notifications
клавиатура настройки|easeofaccess-keyboard|keyboard
мышь настройки;настройки мыши|mousetouchpad|mouse
тачпад настройки|devices-touchpad|mouse
принтеры;принтеры и сканеры;настройки принтера|printers|printers
доступ к камере;приватность камеры|privacy-webcam|privacy
доступ к микрофону;приватность микрофона|privacy-microphone|privacy
о системе;характеристики компьютера;информация о компьютере|about|about
восстановление системы;сброс системы|recovery|system
ночной свет;ночной режим;режим для глаз|nightlight|display
автозагрузка;программы при запуске|startupapps|-
специальные возможности|easeofaccess|universal-access
игровой режим;настройки игр|gaming-gamemode|-
прокси сервер;настройки прокси|network-proxy|network
мобильная точка доступа;раздать вайфай;точка доступа|network-mobilehotspot|wifi
режим полета;авиарежим|network-airplanemode|-
настройки микрофона;ввод звука|sound-devices|sound
шрифты;настройки шрифтов|fonts|-
""", 3)}

# ------------------------------------------------------------------ ПАПКИ: синонимы | папка в домашнем каталоге (или спец.)
FOLDERS = {r[0].split(";")[0]: (_al(r[0]), r[1]) for r in _rows("""
загрузки;скачанное;скачанные файлы;downloads;папка загрузок|Downloads
документы;мои документы;папка с документами|Documents
рабочий стол;десктоп;стол|Desktop
картинки;изображения;фото;фотки;папка с фотографиями|Pictures
моя музыка;папка с музыкой;музыкальная папка|Music
мои видео;папка с видео;видеоролики|Videos
домашняя папка;моя папка;домой|~
корзина;удаленные файлы|@trash
этот компьютер;мой компьютер;диски|@computer
папка скриншотов;скриншоты|Pictures/Screenshots
""", 2)}

# ------------------------------------------------------------------ ПОИСК НА САЙТАХ: синонимы | шаблон адреса ({q} — запрос)
SEARCH_ON = {r[0].split(";")[0]: (_al(r[0]), r[1]) for r in _rows("""
гугле;google;гугл;интернете;сети;браузере|https://www.google.com/search?q={q}
ютубе;youtube;ютуб;видео;роликах|https://www.youtube.com/results?search_query={q}
яндексе;яндекс;yandex|https://yandex.ru/search/?text={q}
бинге;bing|https://www.bing.com/search?q={q}
дакдакго;duckduckgo|https://duckduckgo.com/?q={q}
гугл картинках;картинках;картинки;изображения|https://www.google.com/search?tbm=isch&q={q}
гугл картах;картах;google maps|https://www.google.com/maps/search/{q}
яндекс картах|https://yandex.ru/maps/?text={q}
двагис;2гис|https://2gis.ru/search/{q}
википедии;вики;википедия|https://ru.wikipedia.org/w/index.php?search={q}
английской википедии|https://en.wikipedia.org/w/index.php?search={q}
викисловаре;словаре|https://ru.wiktionary.org/w/index.php?search={q}
переводчике;гугл переводчике|https://translate.google.com/?sl=auto&tl=ru&text={q}
гитхабе;github|https://github.com/search?q={q}
стэковерфлоу;stackoverflow|https://stackoverflow.com/search?q={q}
хабре;habr|https://habr.com/ru/search/?q={q}
пайпи;pypi|https://pypi.org/search/?q={q}
эн пи эм;npm|https://www.npmjs.com/search?q={q}
мдн;mdn|https://developer.mozilla.org/search?q={q}
озоне;ozon|https://www.ozon.ru/search/?text={q}
вайлдберриз;вайлдберриз;wildberries|https://www.wildberries.ru/catalog/0/search.aspx?search={q}
авито;avito|https://www.avito.ru/rossiya?q={q}
яндекс маркете;маркете|https://market.yandex.ru/search?text={q}
алиэкспресс;али|https://aliexpress.ru/wholesale?SearchText={q}
амазоне;amazon|https://www.amazon.com/s?k={q}
ебее;ebay|https://www.ebay.com/sch/i.html?_nkw={q}
днс;dns|https://www.dns-shop.ru/search/?q={q}
мвидео;м видео|https://www.mvideo.ru/product-list-page?q={q}
ситилинке;ситилинк|https://www.citilink.ru/search/?text={q}
ламоде;ламода|https://www.lamoda.ru/catalogsearch/result/?q={q}
кинопоиске;кинопоиск|https://www.kinopoisk.ru/index.php?kp_query={q}
имдб;imdb|https://www.imdb.com/find/?q={q}
яндекс музыке;музыке|https://music.yandex.ru/search?text={q}
спотифае;spotify|https://open.spotify.com/search/{q}
саундклауде;soundcloud|https://soundcloud.com/search?q={q}
вк;вконтакте|https://vk.com/search?c%5Bq%5D={q}
твиче;twitch|https://www.twitch.tv/search?term={q}
реддите;reddit|https://www.reddit.com/search/?q={q}
пинтересте;pinterest|https://www.pinterest.com/search/pins/?q={q}
хедхантере;хх;hh;вакансиях|https://hh.ru/search/vacancy?text={q}
ржд;поездах|https://www.rzd.ru/
авиасейлс;авиабилетах|https://www.aviasales.ru/search?origin={q}
букинге;booking|https://www.booking.com/searchresults.html?ss={q}
рутубе;rutube|https://rutube.ru/search/?query={q}
новостях;яндекс новостях|https://dzen.ru/news/search?text={q}
вольфрам альфа;wolframalpha|https://www.wolframalpha.com/input?i={q}
архиве;archive org|https://archive.org/search?query={q}
""", 2)}

# ------------------------------------------------------------------ ГОРЯЧИЕ КЛАВИШИ: id | фразы | комбинация (в стиле Windows; на macOS ctrl -> cmd)
SHORTCUTS = {r[0]: (_al(r[1]), r[2]) for r in _rows("""
copy|скопируй;копировать;скопируй это;копируй выделенное;скопируй текст|ctrl+c
paste|вставь;вставить;вставь текст;вставь из буфера;вставь скопированное|ctrl+v
cut|вырежи;вырезать;вырежи это;вырежи текст|ctrl+x
undo|отмени последнее действие;верни как было;откати;отменить действие;отмени последнее|ctrl+z
redo|повтори действие;верни отмененное;вернуть отмену;отмену отмени|ctrl+y
select_all|выдели все;выбери все;выделить все;выдели весь текст;выдели все на странице|ctrl+a
save|сохрани;сохрани файл;сохранить;сохрани документ;сохрани изменения|ctrl+s
save_as|сохрани как;сохранить как;сохрани под другим именем;сохрани копию файла|ctrl+shift+s
open_file|открой файл;открыть файл;диалог открытия файла;хочу открыть документ|ctrl+o
print|распечатай;напечатай документ;печать;отправь на печать;распечатать страницу|ctrl+p
find|найди на странице;поиск по странице;поиск по тексту;найти слово на странице;открой поиск по документу|ctrl+f
replace|найди и замени;замена текста;открой замену;замени слово в документе|ctrl+h
new_window|новое окно;создай новый документ;создай новый файл;открой новое окно;новый документ|ctrl+n
bold|жирный шрифт;сделай жирным;выдели жирным;жирным|ctrl+b
italic|курсив;сделай курсивом;наклонный шрифт;курсивом|ctrl+i
underline|подчеркни;подчеркнутый текст;сделай подчеркнутым;подчеркнуть|ctrl+u
new_tab|новая вкладка;открой новую вкладку;создай вкладку;добавь вкладку;нужна новая вкладка|ctrl+t
close_tab|закрой вкладку;закрой эту вкладку;убери вкладку;закрыть вкладку;закрой текущую вкладку|ctrl+w
reopen_tab|верни закрытую вкладку;открой закрытую вкладку;восстанови вкладку;вкладку обратно|ctrl+shift+t
next_tab|следующая вкладка;перейди на следующую вкладку;вкладка вправо;переключи вкладку|ctrl+tab
prev_tab|предыдущая вкладка;вкладка влево;прошлая вкладка;вернись на прошлую вкладку|ctrl+shift+tab
refresh|обнови страницу;перезагрузи страницу;обнови;освежи страницу;обновить страницу;перезагрузи вкладку|F5
hard_refresh|обнови страницу без кэша;жесткое обновление страницы;обнови полностью|ctrl+F5
address_bar|адресная строка;перейди в адресную строку;выдели адрес;строка адреса|ctrl+l
bookmark|добавь в закладки;сохрани закладку;закладка;добавь страницу в избранное|ctrl+d
browser_history|история браузера;открой историю;история посещений;что я смотрел|ctrl+h
browser_downloads|загрузки браузера;что скачалось в браузере;покажи загрузки браузера|ctrl+j
private_window|режим инкогнито;приватное окно;окно инкогнито;открой инкогнито|ctrl+shift+n
dev_tools|инструменты разработчика;открой консоль браузера;код страницы;открой девтулс|F12
zoom_in|приблизь;увеличь масштаб;крупнее;увеличь страницу;зум плюс|ctrl+plus
zoom_out|отдали;уменьши масштаб;мельче;уменьши страницу;зум минус|ctrl+minus
zoom_reset|сбрось масштаб;масштаб по умолчанию;верни обычный масштаб;сто процентов масштаб|ctrl+0
back|назад в браузере;вернись на прошлую страницу;страница назад;назад;вернись назад|alt+left
forward|вперед в браузере;страница вперед;на следующую страницу;вперед|alt+right
fullscreen|на весь экран;полный экран;развернуть на весь экран;включи полноэкранный режим;фуллскрин;выйди из полноэкранного режима|F11
switch_window|переключи окно;следующее окно;смени окно;перейди в другое окно;альт таб;другое окно|alt+tab
task_view|обзор окон;покажи все окна;все открытые окна;режим обзора|win+tab
maximize|разверни окно;окно на максимум;максимизируй окно;увеличь окно|win+up
minimize_window|сверни окно;убери окно вниз;свернуть это окно;спрячь окно|win+down
snap_left|окно влево;прижми окно влево;левая половина экрана;окно на левую половину|win+left
snap_right|окно вправо;прижми окно вправо;правая половина экрана;окно на правую половину|win+right
show_desktop|сверни все окна;покажи рабочий стол;убери все окна;скрой окна;свернуть все;покажи десктоп|win+d
next_desktop|следующий рабочий стол;перейди на соседний рабочий стол вправо;рабочий стол вправо|ctrl+win+right
prev_desktop|предыдущий рабочий стол;рабочий стол влево;перейди на рабочий стол влево|ctrl+win+left
new_desktop|новый рабочий стол;создай рабочий стол;добавь виртуальный рабочий стол|ctrl+win+d
close_desktop|закрой рабочий стол;удали виртуальный рабочий стол;убери этот рабочий стол|ctrl+win+F4
run_dialog|окно выполнить;диалог запуска;открой выполнить;команда запуска|win+r
start_menu|меню пуск;открой пуск;покажи меню пуск;стартовое меню|win
search_windows|поиск по компьютеру;найди на компьютере;поиск виндовс;общий поиск|win+s
clipboard_history|история буфера обмена;что я копировал;буфер обмена история;покажи буфер|win+v
emoji_panel|открой эмодзи;смайлики;панель эмодзи;вставь смайлик|win+.
screenshot_region|скриншот области;вырежи кусок экрана;выделенную область экрана;скрин части экрана;ножницы область|win+shift+s
quick_settings|быстрые настройки;центр управления;панель быстрых настроек;быстрые переключатели|win+a
notifications_panel|центр уведомлений;покажи уведомления;открой уведомления;панель уведомлений|win+n
project_display|проектор;второй экран;подключить второй монитор;режим проецирования;дублируй экран|win+p
game_bar|игровая панель;запись игры;игровой бар;game bar|win+g
magnifier_on|включи лупу;увеличь экран лупой;экранная лупа включить|win+plus
home_key|в начало строки;к началу строки;курсор в начало;нажми хоум|home
end_key|в конец строки;к концу строки;курсор в конец;нажми энд|end
page_up|страница вверх;пролистай вверх;листай вверх;прокрути вверх страницу|pageup
page_down|страница вниз;пролистай вниз;листай вниз;прокрути вниз страницу|pagedown
scroll_top|в начало страницы;наверх страницы;в самый верх;промотай в начало|ctrl+home
scroll_bottom|в конец страницы;вниз страницы;в самый низ;промотай в конец|ctrl+end
press_enter|нажми энтер;нажми ввод;подтверди;энтер;нажми enter|enter
press_escape|нажми эскейп;нажми эскейп выйди;эскейп;нажми esc;выйди из меню|esc
press_delete|нажми делит;нажми delete;удали выделенное;сотри выделенное|delete
press_backspace|нажми бэкспейс;сотри символ;удали символ слева;бэкспейс|backspace
press_tab|нажми таб;нажми tab;перейди к следующему полю;следующее поле|tab
press_space|нажми пробел;пробел;стукни пробел;нажми space|space
delete_word|удали слово;сотри слово;удали слово слева;стереть слово|ctrl+backspace
rename_file|переименуй файл;переименовать;переименуй это;дай другое имя файлу|F2
file_properties|свойства файла;свойства;покажи свойства;информация о файле|alt+enter
new_folder|создай папку;новая папка;создать папку;сделай папку|ctrl+shift+n
refresh_folder|обнови папку;обнови список файлов;обнови проводник|F5
go_up_folder|на уровень вверх;выйди из папки;папка выше;перейди в родительскую папку|alt+up
select_line|выдели строку;выбери строку;выдели всю строку|home;shift+end
comment_line|закомментируй;закомментируй строку;добавь комментарий в код;комментарий строки|ctrl+/
toggle_terminal|открой терминал в редакторе;терминал в вс коде;встроенный терминал|ctrl+`
command_palette|палитра команд;командная палитра;открой палитру команд|ctrl+shift+p
quick_open|быстро открой файл по имени;быстрый переход к файлу;найди файл в проекте|ctrl+p
mute_tab|заглуши вкладку;выключи звук вкладки;без звука вкладку|ctrl+m
pin_tab|закрепи вкладку;зафиксируй вкладку;открепи вкладку|ctrl+shift+m
""", 3)}

# ------------------------------------------------------------------ БОЛТОВНЯ: id | фразы | ответы
SMALLTALK = {r[0]: (_al(r[1]), _al(r[2])) for r in _rows("""
greet|привет;здравствуй;добрый день;хай;здорово;приветствую;салют;ты здесь;алло;приветик;здравствуйте|Привет!;Здравствуй!;Привет, чем помочь?
good_morning|доброе утро;с добрым утром;утро доброе;доброго утречка|Доброе утро! Чем помочь?;Доброе! Какие планы?
good_evening|добрый вечер;добрый вечерок;вечер добрый|Добрый вечер!;Добрый! Чем помочь?
good_night|спокойной ночи;доброй ночи;я пошел спать;ложусь спать;спи спокойно|Спокойной ночи!;Сладких снов!
bye|пока;до свидания;увидимся;я пошел;все пока;до встречи;отбой;на сегодня все;до завтра;бывай|До встречи!;Пока!
thanks|спасибо;благодарю;спс;большое спасибо;thanks;ты лучший;класс спасибо;мерси;спасибо тебе|Пожалуйста!;Рада помочь!;Обращайся!
sorry|извини;прости;мой косяк;я ошибся;прошу прощения|Всё в порядке!;Ничего страшного.
how_are_you|как дела;как ты;как настроение;как жизнь;как поживаешь;что делаешь;ты как;как у тебя дела|Всё отлично, готова помогать.;Хорошо, работаю.
what_new|что нового;как оно;что интересного;чем занята|Работаю над твоими командами. А у тебя что нового?
about|кто ты;как тебя зовут;ты кто;расскажи о себе;ты робот;ты нейросеть;как ты работаешь;ты живая;как тебя называть|Я твой офлайн-ассистент: маленькая нейросеть, которая работает без интернета на твоём ПК.
creator|кто тебя создал;кто тебя сделал;кто твой создатель;кто тебя написал|Меня собрал ты вместе с Claude Code, а обучается моя нейросеть прямо на твоём компьютере.
age|сколько тебе лет;когда ты родилась;твой возраст|Я родилась совсем недавно, но учусь быстро.
mood_good|у меня все хорошо;я в отличном настроении;мне хорошо;все отлично;я счастлив|Здорово, рада за тебя!
mood_bad|мне плохо;мне грустно;я расстроен;у меня плохой день;мне тоскливо;мне одиноко|Мне жаль. Хочешь, расскажу шутку или включу музыку?
tired|я устал;я вымотался;совсем нет сил;хочу отдохнуть;я сегодня устал;я очень устал;как же я устал;устал сегодня;сил нет;я выдохся;вымотался за день|Тогда пора сделать перерыв. Могу поставить таймер на 10 минут или включить музыку.
bored|мне скучно;скучно;нечем заняться;чем заняться;развлеки меня|Давай я расскажу анекдот или подброшу монетку?
hungry|хочу есть;я голодный;проголодался;что поесть;хочу пообедать|Могу открыть доставку еды или поискать рецепт. Скажи «открой яндекс еду».
compliment|ты умная;ты молодец;ты классная;ты крутая;ты супер;хорошо работаешь;ты лучшая|Спасибо, мне приятно!
insult|ты тупая;ты глупая;ты бесполезная;ты ничего не понимаешь;плохо работаешь|Постараюсь лучше. Скажи «не то» после ошибки, и я научусь.
love|я тебя люблю;ты мне нравишься;обожаю тебя;ты мой друг|Мне очень приятно. Я тоже рада с тобой работать!
yes_word|да;ага;конечно;согласен;угу;именно;точно;верно|Поняла.
no_word|нет;не хочу;не надо;ни в коем случае;неа;вряд ли|Хорошо, не буду.
ok_word|ладно;окей;ок;хорошо;понятно;ясно;отлично;понял|Хорошо.
laugh|ха ха;хаха;смешно;ахах;лол;ржу|Рада, что тебе весело!
wow|ого;вот это да;ничего себе;вау;круто;офигеть|Да, неплохо!
wait|подожди;секунду;стой;погоди;минутку;минуту|Жду.
repeat_word|повтори;что ты сказала;повтори еще раз;не расслышал;еще раз|Я записываю только то, что делаю. Повтори свою команду, пожалуйста.
meaning_of_life|в чем смысл жизни;смысл жизни;зачем мы живем;что такое жизнь|42. Но лучше спроси у философов.
favorite_color|какой твой любимый цвет;любимый цвет;какой цвет тебе нравится|Мне нравится цвет терминала: тёмный фон и зелёный текст.
can_you_think|ты умеешь думать;ты понимаешь меня;ты умная нейросеть;ты мыслишь|Я считаю вероятности, но понимать стараюсь изо всех сил.
are_you_online|ты работаешь без интернета;тебе нужен интернет;ты офлайн|Да, я целиком на твоём компьютере: нейросеть работает офлайн. Интернет нужен только открытым сайтам.
weather_chat|как погода на улице;какая погода у тебя;тепло ли сегодня|Окон у меня нет, зато могу открыть прогноз: скажи «какая погода».
joke_request_more|еще шутку;еще один анекдот;давай еще;ещё одну|Скажи «расскажи анекдот».
music_mood|хочу послушать что-нибудь;включи что-нибудь послушать;музыки хочется;хочу музыку|Могу открыть Яндекс Музыку: скажи «открой музыку».
sleepy|хочу спать;я засыпаю;глаза закрываются;сонный|Поставить будильник? Скажи «разбуди меня в семь тридцать».
motivation|подбодри меня;мотивируй меня;скажи что-нибудь вдохновляющее;дай мотивацию|У тебя всё получится. Один шаг сегодня лучше, чем план на год.
birthday|у меня день рождения;сегодня мой день рождения;с днем рождения меня|С днём рождения! Желаю всего хорошего!
holiday_chat|с новым годом;с праздником;поздравляю тебя;с наступающим|Спасибо, и тебя с праздником!
good_job|так держать;отличная работа;все правильно сделала;ты справилась|Спасибо!
""", 3)}
