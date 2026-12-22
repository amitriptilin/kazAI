import json
import random
import re

from collections import Counter
from pathlib import Path

from actions import ACTION_SCHEMA

LETTERS = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"

APP_NAMES = {
    "notepad": ["блокнот", "нотпад", "ноутпад"],
    "calc": ["калькулятор"],
    "explorer": ["проводник", "эксплоурер", "эксплорер"],
    "discord": ["дискорд", "дс", "дис"],
    "telegram": ["телеграм", "телегу", "тг"],
    "vscode": ["вс код", "вскод", "вижуал студио код"],
    "yandex_music": ["яндекс музыка", "яндекс музыку", "яндекс музыки",],
}

FIXED_APP_TEMPLATES = {
    "покажи содержимое моих файлов": "explorer",
    "открой мои файлы": "explorer",
    "покажи мои файлы": "explorer",
    "открой проводник с файлами": "explorer",
}

COMMON_LEVELS = [
    0, 5, 10, 15, 20,
    25, 30, 40, 50,
    60, 70, 80, 90, 100,
]

VOLUME_MIN, VOLUME_MAX = 0, 100

MUTE_TEMPLATES = [
    "выключи звук",
    "отключи звук",
    "заглуши звук",
    "убери звук",
    "выруби звук",
    "выключи звук на компьютере",
    "отключи звук на пк",
    "замьюти звук",
    "замьюти компьютер",
    "сделай компьютер без звука",
    "переведи звук в беззвучный режим",
    "отключи аудио",
    "выключи аудио",
    "заглуши аудио",
    "сделай так чтобы ничего не звучало",
    "выключи системный звук",
    "отключи системное аудио",
    "убери все звуки компьютера",
    "сделай звук беззвучным",
    "заглуши все системные звуки",
    "ничего не было слышно",
]

UNMUTE_TEMPLATES = [
    "включи звук",
    "восстанови звук",
    "верни звук",
    "включи звук обратно",
    "сними мут",
    "размьюти компьютер",
    "размьюти звук",
    "убери мут",
    "сними заглушение",
    "восстанови аудио",
    "включи аудио",
    "верни звук на компьютере",
    "сними беззвучный режим",
    "сделай звук снова доступным",
    "включи системный звук",
    "восстанови системное аудио",
    "верни все звуки компьютера",
    "перестань заглушать звук",
    "отмени отключение звука",
    "снова включи аудио",
    "верни мне звук",
    "хватит выключенного звука",
]

PLAY_PAUSE_TEMPLATES = [
    "поставь музыку на паузу",
    "приостанови воспроизведение",
    "останови музыку",
    "поставь трек на паузу",
    "возобнови воспроизведение",
    "продолжи воспроизведение",
    "продолжи музыку",
    "включи воспроизведение",
    "поставь музыку",
    "останови воспроизведение",
]

NEXT_TEMPLATES = [
    "включи следующий трек",
    "переключи на следующую песню",
    "следующий трек",
    "следующая песня",
    "пропусти эту песню",
    "переключи музыку дальше",
    "перейди к следующему треку",
    "вруби следующий трек",
    "давай следующую песню",
    "переключи композицию",
    "следующую композицию",
]

PREV_TEMPLATES = [
    "включи предыдущий трек",
    "верни предыдущую песню",
    "предыдущий трек",
    "предыдущая песня",
    "переключи на прошлый трек",
    "верни прошлую композицию",
    "перейди к предыдущему треку",
    "вруби предыдущий трек",
    "давай предыдущую песню",
    "верни предыдущий трек",
    "предыдущую песню",
]

TEMPLATES = {
    "lock_pc": [
        "заблокируй компьютер",
        "заблокируй пк",
        "заблокируй мой компьютер",
        "заблокируй рабочий стол",
        "поставь компьютер на блокировку",
        "включи блокировку экрана",
        "переведи компьютер в режим блокировки",
        "заблокируй устройство",

        "заблочь комп",
        "запри комп",
        "заблочь компьютер",
        "закрой комп на замок",
        "комп заблокируй",
        "давай заблокируем комп",
        "пора заблокировать компьютер",

        "мне нужно заблокировать компьютер",
        "хочу заблокировать пк",
        "можешь заблокировать компьютер",
        "не мог бы ты заблокировать компьютер",
        "сделай так чтобы компьютер заблокировался",
        "пусть компьютер перейдет на экран блокировки",
        "переведи мой пк на экран блокировки",

        "блокируй комп",
        "лочни комп",
        "запри компьютер",
        "залочь комп",
        "заблокируй этот компьютер",
        "заблокируй мой пк",
        "заблокируй сеанс Windows",
        "поставь экран компьютера на блокировку",
        "лочни компьютер",
        "лочни мой компьютер",
        "лочни мой пк",
        "лочни устройство",
        "лочни рабочий стол",
    ],
    "open_browser": [
        "открой браузер",
        "запусти браузер",
        "включи браузер",
        "мне нужен браузер",
        "открой интернет-браузер",
        "запусти интернет",
        "перейди в браузер",
        "открой веб-браузер",
        "хочу открыть браузер",
        "можешь запустить браузер",
        "открой мне браузер",
        "давай откроем браузер",
        "пора открыть браузер",
        "вруби браузер",

        "открой сайт {url}",
        "перейди на сайт {url}",
        "зайди на сайт {url}",
        "открой в браузере {url}",
        "перейди в браузере на {url}",
        "перейди по адресу {url}",
        "загрузи страницу {url}",
        "хочу открыть {url}",
        "можешь открыть {url}",
        "найди и открой сайт {url}",
        "перейди по ссылке {url}",
        "открой мне сайт {url}",

        "открой гугл",
        "зайди в гугл",
        "перейди в гугл",
        "открой яндекс",
        "зайди в яндекс",
        "перейди в яндекс",
        "хочу посмотреть гугл",
        
        "открой ютуб",
        "зайди в ютуб",
        "перейди в ютуб",
        "открой youtube",
        "запусти youtube",
        "перейди на youtube",
        "открой сайт youtube",
        "открой мне ютуб",
        "хочу открыть ютуб",
        "запусти ютуб",
        "отправь меня на ютуб",
        
        "открой интернет",
        "зайди в интернет",
        "выйди в интернет",
        "перейди в интернет",
        "открой мне интернет",
        "запусти мне интернет",
        "мне нужно открыть интернет",
        "хочу выйти в интернет",
        "открой доступ в браузер",
        "запусти веб-браузер",
        "запусти мне браузер",
        "запусти мне веб-браузер",
        "открой мне веб-браузер",
        "мне нужно запустить браузер",
        "мне нужно выйти в интернет",
        "хочу запустить браузер",
        "хочу запустить интернет",
        "можешь запустить интернет",
        "можешь открыть интернет",
        "открой мне доступ в интернет",
    ],
    "open_app": [
        "открой {app}",
        "запусти {app}",
        "включи {app}",
        "открой мне {app}",
        "запусти мне {app}",
        "вруби {app}",
        "мне нужно открыть {app}",
        "хочу открыть {app}",
        "можешь открыть {app}",
        "можешь запустить {app}",

        "давай откроем {app}",
        "давай запустим {app}",
        "пора открыть {app}",
        "пора запускать {app}",
        "открой наконец {app}",
        "не мог бы ты открыть {app}",
        "не мог бы ты запустить {app}",
        "мне понадобится открыть {app}",


        "открой приложение {app}",
        "запусти приложение {app}",
        "открой программу {app}",
        "запусти программу {app}",
        "мне нужно запустить {app}",
        "мне нужно воспользоваться {app}",
        "можешь мне включить {app}",
        "открой {app}, пожалуйста",
        "запусти {app}, пожалуйста",
        "давай откроем {app}, пожалуйста",
        
        "мне нужно запустить приложение {app}",
        "хочу запустить приложение {app}",
        "можешь мне запустить {app}",
        "запусти для меня {app}",
        "открой для меня {app}",
        "мне нужно открыть программу {app}",
        "покажи содержимое моих файлов",
        "открой мои файлы",
        "покажи мои файлы",
        "открой проводник с файлами",
    ],
    "set_volume": [
        "установи громкость на {level} процентов",
        "поставь громкость на {level} процентов",
        "сделай громкость {level} процентов",
        "измени громкость на {level} процентов",
        "выставь громкость на {level} процентов",
        "отрегулируй громкость до {level} процентов",
        "установи уровень звука на {level} процентов",
        "поставь звук на {level} процентов",
        "сделай звук на уровне {level} процентов",
        "измени уровень звука на {level} процентов",

        "убавь громкость до {level} процентов",
        "прибавь громкость до {level} процентов",
        "убавь звук до {level} процентов",
        "прибавь звук до {level} процентов",
        "сделай звук потише, до {level} процентов",
        "сделай звук погромче, до {level} процентов",
        "давай громкость на {level} процентов",

        "громкость {level} процентов",
        "звук {level} процентов",
        "поставь {level} процентов громкости",
        "выставь звук на {level}",
        "громкость на {level}",
        "звук на {level}",
        "сделай {level} процентов громкости",
        "мне нужна громкость {level} процентов",
        "хочу громкость {level} процентов",
        "установи звук на {level}",
    ],
    "mute_volume": MUTE_TEMPLATES + UNMUTE_TEMPLATES,
    "media_control": (PLAY_PAUSE_TEMPLATES + NEXT_TEMPLATES + PREV_TEMPLATES),
    "take_screenshot": [
        "сделай скриншот",
        "сделай снимок экрана",
        "сними экран",
        "сделай снимок рабочего стола",
        "сделай скрин",
        "заскринь экран",
        "мне нужен скриншот",
        "мне нужен снимок экрана",
        "хочу сделать скриншот",
        "хочу заскринить экран",
        "можешь сделать скриншот",
        "можешь снять экран",
        "сделай мне скрин",
        "давай сделаем скриншот",
        "сделай скрин рабочего стола",
        "сними скриншот",
        "сделай скрин экрана",
        "мне нужно сделать скриншот",
        "создай снимок экрана",
        "сделай снимок текущего экрана",
        "сделай скрин текущего экрана",
        "сними скрин рабочего стола",
        "можешь заскринить рабочий стол",
        "мне нужен скрин моего экрана",
        "сделай скриншот моего рабочего стола",
        "создай скрин моего экрана",
        "хочу получить скриншот экрана",
        "можешь снять скрин моего рабочего стола",
        "сделай скрин того, что сейчас на экране",
        "получи снимок текущего рабочего стола",
        "запечатлей происходящее на экране",
        "сохрани изображение моего рабочего стола",
    ],
    "system_info": [
        "чё по системе",
        "чо по системе",
        "что по системе",
        "дай информацию о системе",
        "расскажи о системе",
        "что у меня за компьютер",
        "какой у меня компьютер",
        "какое у меня железо",
        "покажи характеристики моего пк",
        "какие у меня характеристики",
        "выведи характеристики системы",
        "узнай характеристики компьютера",
        "скажи характеристики моего компьютера",
        "что у меня за железо",
        "покажи информацию о железе",
        "расскажи, что у меня за компьютер",
        "хочу узнать характеристики своего пк",
        "можешь рассказать о моём железе",
        "какая конфигурация у моего компьютера",
        "что внутри моего компьютера",
        "какие комплектующие стоят в моём пк",
        "покажи конфигурацию моего компьютера",
        "расскажи о характеристиках моего железа",
        "дай сводку по компьютеру",
        "выведи сводку по системе",
        "что за комплектующие у меня установлены",
        "какой процессор стоит в моём компьютере",
        "сколько у меня оперативной памяти",
        "какая у меня видеокарта",
        "хочу посмотреть параметры своего компьютера",
        "сколько оперативки установлено на компьютере",
        "какой объём оперативной памяти у меня",
        "сколько гб озу в моём пк",
        "покажи объём моей оперативки",
        "сколько памяти у моего компьютера",
        "узнай сколько у меня озу",
        "какая оперативная память установлена",
        "сколько оперативки в компьютере",
        "какой процессор у меня установлен",
        "покажи модель моего процессора",
        "какая модель видеокарты стоит в пк",
        "сколько видеопамяти у моей видеокарты",
        "сколько свободного места на диске",
        "покажи информацию о дисках",
        "какая операционная система установлена",
        "какая версия виндовс у меня",
        "какой процессор используется сейчас",
    ],
}

URLS = [
    "https://google.com",
    "https://ya.ru",
    "https://github.com",
    "https://youtube.com",
    "https://wikipedia.org",
]

DEFAULT_URL = "https://google.com"

SYNONYMS = {
    "компьютер": ["пк", "комп"],
    "заблокируй": ["заблочь", "запри"],
}


CHAT_TEMPLATES = [
    "привет",
    "приветик",
    "прив",
    "здравствуй",
    "здравствуйте",
    "здорово",
    "хай",
    "хеллоу",
    "доброе утро",
    "добрый день",
    "добрый вечер",
    "доброго времени суток",
    "ну привет",
    "о, привет",
    "давно не общались",
    "рад тебя видеть",
    "как жизнь",
    "ну что, как дела",
    "есть кто",
    "алло, ты тут",
    "эй",
    "ку",
    "салют",
    "ну здравствуй",
    "привет, дружище",
    "привет, как поживаешь",
    "как настроение",
    "как сам",
    "как ты там",
    "что нового",

    "пока",
    "пока-пока",
    "до свидания",
    "до встречи",
    "увидимся",
    "до скорого",
    "до связи",
    "спокойной ночи",
    "доброй ночи",
    "мне пора",
    "ладно, я пошел",
    "ладно, до встречи",
    "ну давай",
    "давай, счастливо",
    "бывай",
    "всего хорошего",
    "хорошего дня",
    "хорошего вечера",
    "приятного отдыха",
    "до завтра",
    "увидимся позже",
    "пойду отдыхать",
    "пора заканчивать разговор",
    "еще увидимся",
    "пока, не скучай",
    "спишемся позже",
    "на сегодня хватит",
    "я пошел",
    "ладно, бывай",
    "до новых встреч",
    "ну всё, пока",
    "ладно, пока",
    "всё, я пошел",
    "давай, до скорого",
    "пока, дружище",
    "ну, до связи",
    "всё, до встречи",
    "пойду, пока",
    "мне пора идти",
    "на этом закончим",

    "спасибо",
    "большое спасибо",
    "огромное спасибо",
    "благодарю",
    "спасибки",
    "пасиб",
    "спс",
    "ты молодец",
    "красава",
    "выручил",
    "ты мне помог",
    "очень помог",
    "благодарен тебе",
    "респект",
    "спасибо за помощь",
    "спасибо за ответ",
    "вот это помощь",
    "ценю твою помощь",
    "от души",
    "спасибо, дружище",
    "извини",
    "прости меня",
    "прошу прощения",
    "сорян",
    "мой косяк",
    "я ошибся",
    "не хотел обидеть",
    "ничего страшного",
    "всё нормально",
    "не парься",

    "кто ты",
    "как тебя зовут",
    "у тебя есть имя",
    "кто тебя создал",
    "кто тебя разработал",
    "ты настоящий",
    "ты человек",
    "ты искусственный интеллект",
    "ты нейросеть",
    "сколько тебе лет",
    "ты умеешь думать",
    "ты понимаешь русский язык",
    "на каких языках ты говоришь",
    "ты можешь ошибаться",
    "откуда ты знаешь ответы",
    "как ты работаешь",
    "у тебя есть чувства",
    "ты умеешь шутить",
    "ты можешь рассказывать истории",
    "ты можешь помогать с учебой",
    "ты можешь программировать",
    "ты любишь общаться",
    "ты меня понимаешь",
    "ты всегда на связи",
    "что ты можешь рассказать о себе",
    "ты запоминаешь наши разговоры",
    "ты можешь учиться",
    "ты умный",
    "ты скучаешь",
    "у тебя есть любимый цвет",

    "почему небо голубое",
    "почему трава зеленая",
    "сколько планет в солнечной системе",
    "какая самая большая планета",
    "кто написал войну и мир",
    "кто создал интернет",
    "что такое искусственный интеллект",
    "что такое машинное обучение",
    "как работает интернет",
    "почему идет дождь",
    "откуда берется снег",
    "почему море соленое",
    "сколько континентов на земле",
    "какая самая высокая гора",
    "кто был первым человеком в космосе",
    "сколько часов в сутках",
    "почему звезды светятся",
    "что такое черная дыра",
    "как образуется радуга",
    "почему листья опадают осенью",
    "какое животное самое быстрое",
    "какая самая длинная река",
    "что такое фотосинтез",
    "почему человек зевает",
    "сколько костей у человека",
    "как работает память человека",
    "что такое гравитация",
    "почему Луна меняет форму",
    "когда появились динозавры",
    "что такое эволюция",

    "расскажи анекдот",
    "расскажи смешную историю",
    "придумай историю",
    "расскажи сказку",
    "расскажи что-нибудь интересное",
    "задай мне загадку",
    "загадай загадку",
    "расскажи интересный факт",
    "придумай шутку",
    "скажи что-нибудь смешное",
    "придумай стихотворение",
    "напиши короткий рассказ",
    "сочини песню",
    "придумай название для проекта",
    "предложи необычную идею",
    "расскажи страшную историю",
    "придумай персонажа",
    "придумай сюжет для игры",
    "задай интересный вопрос",
    "расскажи исторический факт",
    "придумай мне прозвище",
    "составь загадочный вопрос",
    "расскажи что-нибудь необычное",
    "придумай несколько вариантов",
    "помоги придумать тему",
    "расскажи короткую притчу",
    "напиши мотивационную фразу",
    "придумай интересный эксперимент",
    "объясни простыми словами",
    "помоги разобраться в теме",

    "мне скучно",
    "я сегодня устал",
    "у меня отличное настроение",
    "что-то грустно",
    "сегодня прекрасный день",
    "я немного раздражен",
    "я очень рад",
    "у меня плохой день",
    "сегодня всё получилось",
    "я хочу отдохнуть",
    "мне нечем заняться",
    "я немного волнуюсь",
    "я устал от учебы",
    "сегодня был тяжелый день",
    "настроение отличное",
    "мне весело",
    "я не выспался",
    "хочется чего-нибудь интересного",
    "я сейчас задумался",
    "у меня куча дел",
    "сегодня я продуктивен",
    "мне немного грустно",
    "я очень доволен",
    "хочу немного отвлечься",
    "день проходит неплохо",
    "я сегодня ленюсь",
    "всё идет по плану",
    "что-то пошло не так",
    "я в хорошем настроении",
    "хочется поговорить",

    "давай поговорим",
    "чем займемся",
    "есть минутка",
    "как проходит твой день",
    "слушай, есть вопрос",
    "короче, такая ситуация",
    "кароче, слушай",
    "прикинь, что произошло",
    "а знаешь что",
    "ну и дела",
    "вот это поворот",
    "да ладно",
    "серьезно",
    "не может быть",
    "а что если",
    "как считаешь",
    "что думаешь по этому поводу",
    "мне интересно твое мнение",
    "давай обсудим кое-что",
    "можно вопрос",
    "слушай, у меня появилась идея",
    "у меня есть интересная мысль",
    "хочу поделиться одной мыслью",
    "давай кое-что обсудим",
    "у меня возник один вопрос",
    "слушай, прикол",
    "есть одна идея",
    "хочу кое-что обсудить",
    "давай поболтаем",
    "поговорим о чем-нибудь",
    "мне нужна компания",
    "расскажи, как прошел день",
    "ну что скажешь",
    "а ты как думаешь",
]

BROWSER_SITES = {
    "открой гугл": "https://google.com",
    "зайди в гугл": "https://google.com",
    "перейди в гугл": "https://google.com",

    "открой яндекс": "https://ya.ru",
    "зайди в яндекс": "https://ya.ru",
    "перейди в яндекс": "https://ya.ru",
    
    "открой ютуб": "https://youtube.com",
    "зайди в ютуб": "https://youtube.com",
    "перейди в ютуб": "https://youtube.com",
    "открой youtube": "https://youtube.com",
    "запусти youtube": "https://youtube.com",
    "перейди на youtube": "https://youtube.com",
    "открой сайт youtube": "https://youtube.com",
    "открой мне ютуб": "https://youtube.com",
    "хочу открыть ютуб": "https://youtube.com",
    "запусти ютуб": "https://youtube.com",
    "хочу посмотреть гугл": "https://google.com",
    "отправь меня на ютуб": "https://youtube.com",
}

DATASET_CONFIG = {
    "open_browser": TEMPLATES["open_browser"],
    "open_app": TEMPLATES["open_app"],
    "set_volume": TEMPLATES["set_volume"],
    "mute_volume": TEMPLATES["mute_volume"],
    "media_control": TEMPLATES["media_control"],
    "take_screenshot": TEMPLATES["take_screenshot"],
    "lock_pc": TEMPLATES["lock_pc"],
    "system_info": TEMPLATES["system_info"],
    "chat_fallback": CHAT_TEMPLATES,
}


MUTE_BY_TEMPLATE = ( {t: True for t in MUTE_TEMPLATES} | {t: False for t in UNMUTE_TEMPLATES} )
MEDIA_BY_TEMPLATE = ( {t: "play_pause" for t in PLAY_PAUSE_TEMPLATES} | {t: "next" for t in NEXT_TEMPLATES} | {t: "prev" for t in PREV_TEMPLATES} )


def validate_dataset_config():
    expected_intents = set(TEMPLATES) | {"chat_fallback"}

    if set(DATASET_CONFIG) != expected_intents:
        raise ValueError("DATASET_CONFIG содержит неверный набор классов")
    
    seen_templates = {}

    for intent, templates in DATASET_CONFIG.items():
        if not templates:
            raise ValueError(f"Пустой класс: {intent}")

        for template in templates:
            if template in seen_templates:
                raise ValueError(
                    f"Повторяющийся шаблон {template!r}: "
                    f"{seen_templates[template]} / {intent}"
                )

            seen_templates[template] = intent

    seen_aliases = set()

    for app_name, aliases in APP_NAMES.items():
        if not aliases:
            raise ValueError(f"Нет алиасов у приложения: {app_name!r}")

        for alias in aliases:
            normalized = alias.lower().strip()

            if not normalized or normalized in seen_aliases:
                raise ValueError(
                    f"Пустой или повторяющийся алиас: {alias!r}"
                )

            seen_aliases.add(normalized)

    for template in TEMPLATES["open_app"]:
        if (
            "{app}" not in template
            and template not in FIXED_APP_TEMPLATES
        ):
            raise ValueError(
                f"В шаблоне open_app отсутствует {{app}}: {template!r}"
            )

    for template in TEMPLATES["set_volume"]:
        if "{level}" not in template:
            raise ValueError(
                f"В шаблоне set_volume отсутствует {{level}}: {template!r}"
            )

    if (VOLUME_MIN, VOLUME_MAX) != (0, 100):
        raise ValueError("Некорректный диапазон громкости")

    if any(
        type(level) is not int or not VOLUME_MIN <= level <= VOLUME_MAX
        for level in COMMON_LEVELS
    ):
        raise ValueError("COMMON_LEVELS содержит недопустимые значения")

    if set(MUTE_BY_TEMPLATE) != set(TEMPLATES["mute_volume"]):
        raise ValueError("MUTE_BY_TEMPLATE не соответствует mute_volume")

    if set(MEDIA_BY_TEMPLATE) != set(TEMPLATES["media_control"]):
        raise ValueError("MEDIA_BY_TEMPLATE не соответствует media_control")

    if not set(BROWSER_SITES).issubset(TEMPLATES["open_browser"]):
        raise ValueError("BROWSER_SITES содержит неизвестные шаблоны")

    return len(seen_templates)

def generate_browser_example(template):
    if "{url}" in template:
        url = random.choice(URLS)
        text = re.sub(r"\s+", " ", template.replace("{url}", f" {url}")).strip()

    else:
        url = BROWSER_SITES.get(template, DEFAULT_URL)
        text = template

    params = {"url": url}

    return text, params

def generate_app_example(template):
    if template in FIXED_APP_TEMPLATES:
        app_name = FIXED_APP_TEMPLATES[template]
        text = template
    else:
        app_name = random.choice(list(APP_NAMES.keys()))
        alias = random.choice(APP_NAMES[app_name])
        if "{app}" in template:
            text = template.replace("{app}", alias)
        else:
            text = template

    params = {"app_name": app_name}

    return text, params

def generate_volume_level():
    if random.random() < 0.70:
        return random.choice(COMMON_LEVELS)
    else:
        return random.randint(VOLUME_MIN, VOLUME_MAX)

def generate_volume_example(template):
    assert "{level}" in template, \
        f"Шаблон '{template}' не содержит {{level}} — относительные команды " \
        f"не должны попадать в generate_volume_example()."
    level = generate_volume_level()
    text = template.replace("{level}", str(level))
    params = {"level": level}
    return text, params

def generate_mute_example(template):
    if template not in MUTE_BY_TEMPLATE:
        raise ValueError(
            f"Шаблон {template!r} не найден ни в MUTE_TEMPLATES, "
            f"ни в UNMUTE_TEMPLATES"
        )
    mute = MUTE_BY_TEMPLATE[template]
    params = {"mute": mute}
    return template, params

def generate_media_example(template):
    if template not in MEDIA_BY_TEMPLATE:
        raise ValueError(
            f"Шаблон {template!r} не найден ни в PLAY_PAUSE_TEMPLATES, "
            f"ни в NEXT_TEMPLATES, ни в PREV_TEMPLATES"
        )
    command = MEDIA_BY_TEMPLATE[template]
    params = {"command": command}
    return template, params

def generate_screenshot_example(template):
    return template, {}


def generate_system_info_example(template):
    return template, {}


def generate_chat_example(template):
    return template, {}


def apply_synonyms(text: str) -> str:
    def replace_match(match: re.Match[str]) -> str:
        word = match.group()
        return random.choice(
            SYNONYMS.get(word, [word])
        )
    return re.sub(
        r"\b(заблокируй|компьютер)\b",
        replace_match,
        text
    )
    
def add_typos(text):
    if random.random() > 0.20:
        return text

    words = text.split()

    candidates = [
        index
        for index, word in enumerate(words)
        if len(word) >= 5 and word.isalpha()
    ]

    if not candidates:
        return text

    word_index = random.choice(candidates)
    word = words[word_index]

    operation = random.choice(["delete", "replace", "insert", "swap"])

    if operation == "delete" and len(word) > 5:
        position = random.randrange(len(word))
        word = word[:position] + word[position + 1:]

    elif operation == "replace":
        position = random.randrange(len(word))
        new_letter = random.choice(LETTERS)
        word = word[:position] + new_letter + word[position + 1:]

    elif operation == "insert":
        position = random.randrange(len(word) + 1)
        new_letter = random.choice(LETTERS)
        word = word[:position] + new_letter + word[position:]

    elif operation == "swap" and len(word) > 5:
        position = random.randrange(len(word) - 1)
        word = (
            word[:position]
            + word[position + 1]
            + word[position]
            + word[position + 2:]
        )

    words[word_index] = word

    return " ".join(words)


def deduplicate_examples(examples):
    if not isinstance(examples, list):
        raise TypeError("examples должен быть списком")

    seen = {}
    unique = []

    for index, ex in enumerate(examples):
        if not isinstance(ex, dict):
            raise TypeError(
                f"Пример №{index + 1} должен быть словарём"
            )

        required_keys = {"text", "intent", "params"}
        if not required_keys.issubset(ex):
            missing = required_keys - ex.keys()
            raise ValueError(
                f"В примере №{index + 1} отсутствуют поля: {missing}"
            )

        text = ex["text"]
        intent = ex["intent"]
        params = ex["params"]

        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"Некорректный text в примере №{index + 1}"
            )

        if not isinstance(intent, str) or not intent:
            raise ValueError(
                f"Некорректный intent в примере №{index + 1}"
            )

        if not isinstance(params, dict):
            raise TypeError(
                f"params в примере №{index + 1} должен быть словарём"
            )

        if text not in seen:
            seen[text] = (intent, params)
            unique.append(ex)
            continue

        prev_intent, prev_params = seen[text]

        if prev_intent == intent and prev_params == params:
            continue

        raise ValueError(
            f"Конфликт текста {text!r}: "
            f"было {prev_intent}/{prev_params}, "
            f"стало {intent}/{params}"
        )

    return unique

def generate_static_examples(intent, templates, variations=1):
    examples = []

    for template_index, template in enumerate(templates, start=1):
        for _ in range(variations):
            if intent == "open_browser":
                text, params = generate_browser_example(template)
            elif intent == "open_app":
                text, params = generate_app_example(template)
            elif intent == "set_volume":
                text, params = generate_volume_example(template)
            elif intent == "mute_volume":
                text, params = generate_mute_example(template)
            elif intent == "media_control":
                text, params = generate_media_example(template)
            elif intent == "take_screenshot":
                text, params = generate_screenshot_example(template)
            elif intent == "lock_pc":
                text, params = template, {}
            elif intent == "system_info":
                text, params = generate_system_info_example(template)
            elif intent == "chat_fallback":
                text, params = generate_chat_example(template)
            else:
                raise ValueError(f"Неизвестный intent: {intent!r}")

            if intent == "open_browser":
                url = params["url"]
                phrase, separator, suffix = text.partition(url)

                phrase = add_typos(phrase)
                text = phrase + separator + suffix
            elif intent == "chat_fallback":
                text = add_typos(text)
            else:
                text = add_typos(apply_synonyms(text))

            example = {
                "text": text,
                "intent": intent,
                "params": params,
                "template_id": f"{intent}:{template_index:03d}",
            }

            examples.append(example)

    return examples

def generate_dataset(
    target_per_intent=1800,
    output_path="dataset.json",
    max_rounds=200,
):
    if type(target_per_intent) is not int or target_per_intent <= 0:
        raise ValueError("target_per_intent должен быть положительным числом")

    if type(max_rounds) is not int or max_rounds <= 0:
        raise ValueError("max_rounds должен быть положительным числом")

    total_templates = validate_dataset_config()
    print(f"Конфигурация проверена: {total_templates} шаблонов\n")

    all_examples = []
    globally_seen = set()

    for intent, templates in DATASET_CONFIG.items():
        class_examples = []
        class_seen = set()

        for round_number in range(max_rounds):
            candidates = generate_static_examples(
                intent,
                templates,
                variations=1,
            )

            for example in candidates:
                text = example["text"]

                if text in globally_seen or text in class_seen:
                    continue

                class_seen.add(text)
                globally_seen.add(text)
                class_examples.append(example)

                if len(class_examples) >= target_per_intent:
                    break

            if len(class_examples) >= target_per_intent:
                break

        if len(class_examples) < target_per_intent:
            raise RuntimeError(
                f"Недостаточно уникальных примеров для {intent}: "
                f"{len(class_examples)} / {target_per_intent}. "
                f"Нужно расширить шаблоны или генерацию."
            )

        all_examples.extend(class_examples)

        print(f"{intent}: {len(class_examples)}")

    random.shuffle(all_examples)

    counts = Counter(example["intent"] for example in all_examples)

    expected_total = target_per_intent * len(DATASET_CONFIG)

    if len(all_examples) != expected_total:
        raise RuntimeError(
            f"Неверное количество примеров: "
            f"{len(all_examples)} / {expected_total}"
        )

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    output_file.write_text(
        json.dumps(all_examples, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nГенерация завершена!")
    print(f"Всего примеров: {len(all_examples)}")
    print(f"Уникальных текстов: {len(globally_seen)}")
    print(f"Файл: {output_file.resolve()}")

    return all_examples


if __name__ == "__main__":
    generate_dataset(
        target_per_intent=1800,
        output_path="dataset.json",
        max_rounds=2000,
    )
    tests = [
        "перейди по ссылке {url}",
        "открой сайт {url}",
        "открой в браузере {url}",
    ]

    for template in tests:
        print(generate_browser_example(template))