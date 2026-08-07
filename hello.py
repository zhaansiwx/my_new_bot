import asyncio
import json
import logging
import os
import random

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ.get('TOKEN')

session = AiohttpSession(proxy="http://proxy.server:3128")
bot = Bot(token=TOKEN, session=session)

dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)


# === БАЗА ДАННЫХ КНИГ (16 ЖАНРОВ ПО 10 КНИГ = 160 КНИГ) ===
BOOKS_DATABASE = {
    "Фэнтези": [
        {"title": "Властелин колец", "author": "Дж. Р. Р. Толкин", "year": 1954, "description": "Эпическое путешествие с целью уничтожения Кольца Всевластия."},
        {"title": "Гарри Поттер и философский камень", "author": "Дж. К. Роулинг", "year": 1997, "description": "История сироты, узнавшего, что он волшебник."},
        {"title": "Игра престолов", "author": "Джордж Р. Р. Мартин", "year": 1996, "description": "Борьба великих домов за Железный трон Вестероса."},
        {"title": "Ведьмак: Последнее желание", "author": "Анджей Сапковский", "year": 1993, "description": "Приключения мутанта-охотника на монстров Геральта."},
        {"title": "Хроники Нарнии", "author": "Клайв С. Льюис", "year": 1950, "description": "Дети попадают в волшебную страну через шкаф."},
        {"title": "Имя ветра", "author": "Патрик Ротфусс", "year": 2007, "description": "История легендарного мага и музыканта Квоута."},
        {"title": "Темные начала: Северное сияние", "author": "Филип Пулман", "year": 1995, "description": "Лира отправляется на Север спасать похищенных детей."},
        {"title": "Путь королей", "author": "Брендон Сандерсон", "year": 2010, "description": "Эпическое фэнтези о разрушенном мире Рошар."},
        {"title": "Страж", "author": "Алексей Пехов", "year": 2010, "description": "История стража Людвига, уничтожающего темные души."},
        {"title": "Плоский мир: Цвет волшебства", "author": "Терри Пратчетт", "year": 1983, "description": "Юмористическое фэнтези о трусливом волшебнике Ринсвинде."}
    ],
    "Детектив": [
        {"title": "Приключения Шерлока Холмса", "author": "Артур Конан Дойл", "year": 1892, "description": "Гениальный сыщик раскрывает запутанные преступления."},
        {"title": "Десять негритят", "author": "Агата Кристи", "year": 1939, "description": "Десять незнакомцев погибают один за другим на острове."},
        {"title": "Девушка с татуировкой дракона", "author": "Стиг Ларссон", "year": 2005, "description": "Журналист и хакерша расследуют исчезновение девушки."},
        {"title": "Убийство в Восточном экспрессе", "author": "Агата Кристи", "year": 1934, "description": "Эркюль Пуаро расследует убийство в замкнутом поезде."},
        {"title": "Безмолвный пациент", "author": "Алекс Михаэлидес", "year": 2019, "description": "Художница убивает мужа и замолкает навсегда."},
        {"title": "Зов Кукушки", "author": "Роберт Гэлбрейт", "year": 2013, "description": "Детектив Корморан Страйк расследует гибель топ-модели."},
        {"title": "Черный обелиск", "author": "Жан-Кристоф Гранже", "year": 2000, "description": "Мрачный детектив о серии ритуальных убийств."},
        {"title": "Тайна жёлтой комнаты", "author": "Гастон Леру", "year": 1907, "description": "Классическое детективное расследование в запертой комнате."},
        {"title": "Снеговик", "author": "Ю Несбё", "year": 2007, "description": "Инспектор Харри Холе ищет серийного убийцу."},
        {"title": "Багровые реки", "author": "Жан-Кристоф Гранже", "year": 1997, "description": "Загадочные убийства в изолированном университетском городке."}
    ],
    "Фантастика": [
        {"title": "Дюна", "author": "Фрэнк Герберт", "year": 1965, "description": "Борьба за песчаную планету Арракис и ценнейший ресурс."},
        {"title": "451 градус по Фаренгейту", "author": "Рэй Брэдбери", "year": 1953, "description": "Мир будущего, где пожарные сжигают книги."},
        {"title": "Солярис", "author": "Станислав Лем", "year": 1961, "description": "Ученые исследуют разумный океан далекой планеты."},
        {"title": "Пикник на обочине", "author": "Аркадий и Борис Стругацкие", "year": 1972, "description": "Сталкеры рискуют жизнью в загадочной Аномальной Зоне."},
        {"title": "Автостопом по галактике", "author": "Дуглас Адамс", "year": 1979, "description": "Комическое путешествие по Вселенной после уничтожения Земли."},
        {"title": "Гиперион", "author": "Дэн Симмонс", "year": 1989, "description": "Шесть паломников отправляются к загадочной Гробнице Времени."},
        {"title": "Задача трех тел", "author": "Лю Cыцин", "year": 2008, "description": "Человечество готовится к вторжению инопланетной цивилизации."},
        {"title": "Нейромант", "author": "Уильям Гибсон", "year": 1984, "description": "Культовый киберпанк о хакере и искусственном интеллекте."},
        {"title": "Марсианин", "author": "Энди Вейер", "year": 2011, "description": "Астронавт выживает в одиночку на Марсе."},
        {"title": "Мечтают ли андроиды об электроовцах?", "author": "Филип К. Дик", "year": 1968, "description": "Охотник за головами отслеживает сбежавших андроидов."}
    ],
    "Роман": [
        {"title": "Гордость и предубеждение", "author": "Джейн Остин", "year": 1813, "description": "Сложные взаимоотношения Элизабет Беннет и мистера Дарси."},
        {"title": "Джейн Эйр", "author": "Шарлотта Бронте", "year": 1847, "description": "История сироты, ставшей гувернанткой и нашедшей любовь."},
        {"title": "Великий Гэтсби", "author": "Фрэнсис Скотт Фицджеральд", "year": 1925, "description": "История любви и трагедии миллионера Джея Гэтсби."},
        {"title": "Поющие в терновнике", "author": "Колин Маккалоу", "year": 1977, "description": "Сага о трех поколениях австралийской семьи."},
        {"title": "Унесенные ветром", "author": "Маргарет Митчелл", "year": 1936, "description": "Любовь и выживание во время Гражданской войны в США."},
        {"title": "До встречи с тобой", "author": "Джоджо Мойес", "year": 2012, "description": "История сиделки Луизы и парализованного Уилла."},
        {"title": "Дневник памяти", "author": "Николас Спаркс", "year": 1996, "description": "Трогательная история любви Ноа и Элли пронесенная сквозь года."},
        {"title": "Норвежский лес", "author": "Харуки Мураками", "year": 1987, "description": "Воспоминания студентка о взрослении, любви и потерях."},
        {"title": "Одиночество в Сети", "author": "Януш Леон Вишневский", "year": 2001, "description": "Романтическая переписка двух людей в интернетах конца 90-х."},
        {"title": "Грозовой перевал", "author": "Эмили Бронте", "year": 1847, "description": "Роковая и бурная страсть Хитклиффа и Кэтрин."}
    ],
    "Ужасы": [
        {"title": "Оно", "author": "Стивен Кинг", "year": 1986, "description": "Семеро друзей сражаются с монстром-клоуном Пеннивайзом."},
        {"title": "Сияние", "author": "Стивен Кинг", "year": 1977, "description": "Писатель медленно сходит с ума в горном отеле."},
        {"title": "Дракула", "author": "Брэм Стокер", "year": 1897, "description": "Классический роман о древнем вампире из Трансильвании."},
        {"title": "Франкенштейн", "author": "Мэри Шелли", "year": 1818, "description": "Ученый создает ожившее чудовище из частей тел."},
        {"title": "Кладбище домашних животных", "author": "Стивен Кинг", "year": 1983, "description": "Древнее индейское кладбище возвращает мертвых."},
        {"title": "Хребты безумия", "author": "Говард Ф. Лавкрафт", "year": 1936, "description": "Экспедиция в Антарктиду сталкивается с древним злом."},
        {"title": "Призрак дома на холме", "author": "Ширли Джексон", "year": 1959, "description": "Исследователи паранормального в проклятом особняке."},
        {"title": "Изгоняющий дьявола", "author": "Уильям Питер Блэтти", "year": 1971, "description": "Священники пытаются спасти одержимую девочку."},
        {"title": "Звонок", "author": "Кодзи Судзуки", "year": 1991, "description": "Проклятая кассета убивает зрителя через 7 дней."},
        {"title": "Ритуал", "author": "Адам Нэвилл", "year": 2011, "description": "Друзья заблудились в шведском лесу с древним чудовищем."}
    ],
    "Триллер": [
        {"title": "Молчание ягнят", "author": "Томас Харрис", "year": 1988, "description": "Кларисса Старлинг консультируется с каннибалом Лектером."},
        {"title": "Исчезнувшая", "author": "Гиллиан Флинн", "year": 2012, "description": "Мужа подозревают в загадочном исчезновения жены."},
        {"title": "Код да Винчи", "author": "Дэн Браун", "year": 2003, "description": "Профессор разгадывает тайны Священного Грааля."},
        {"title": "Девушка в поезде", "author": "Пола Хокинс", "year": 2015, "description": "Пассажирка поезда становится свидетелем преступления."},
        {"title": "Шестое чувство", "author": "Франк Тилье", "year": 2004, "description": "Запутанное расследование на грани безумия."},
        {"title": "Остров проклятых", "author": "Деннис Лихейн", "year": 2003, "description": "Маршалы ищут сбежавшую пациентку в психбольнице."},
        {"title": "Психо", "author": "Роберт Блох", "year": 1959, "description": "Триллер о владельце мотеля Нормане Бейтсе."},
        {"title": "Пассажир", "author": "Жан-Кристоф Гранже", "year": 2011, "description": "Психиатр расследует убийства с амнезией."},
        {"title": "Хирург", "author": "Тесс Герритсен", "year": 2001, "description": "Серийный убийца орудует с хирургической точностью."},
        {"title": "Каштановый человечек", "author": "Сорен Свейструп", "year": 2018, "description": "Детективы ищут маньяка, оставляющего кукол из каштанов."}
    ],
    "Исторический роман": [
        {"title": "Война и мир", "author": "Лев Толстой", "year": 1869, "description": "Эпопея о русском обществе во время войн с Наполеоном."},
        {"title": "Собор Парижской Богоматери", "author": "Виктор Гюго", "year": 1831, "description": "Трагическая любовь горбуна Квазимодо к Эсмеральде."},
        {"title": "Камо грядеши", "author": "Генрик Сенкевич", "year": 1896, "description": "Жизнь первых христиан во времена императора Нерона."},
        {"title": "Столпы Земли", "author": "Кен Фоллетт", "year": 1989, "description": "Строительство собора в Англии XII века."},
        {"title": "Имя розы", "author": "Умберто Эко", "year": 1980, "description": "Детективное расследование серии убийств в средневековом монастыре."},
        {"title": "Петр Первый", "author": "Алексей Толстой", "year": 1945, "description": "Эпоха становления Российской империи при Петре I."},
        {"title": "Клавдий, бог", "author": "Роберт Грейвс", "year": 1934, "description": "Автобиография римского императора Клавдия."},
        {"title": "Граф Монте-Кристо", "author": "Александр Дюма", "year": 1844, "description": "Невинно осужденный Эдмон Дантес мстит своим врагам."},
        {"title": "Троецарствие", "author": "Ло Гуаньчжун", "year": 1368, "description": "Борьба за власть в Китае в эпоху распавшейся империи."},
        {"title": "Девственницы ночи", "author": "Филиппа Грегори", "year": 2001, "description": "Интриги при дворе Генриха VIII и судьба сестер Болейн."}
    ],
    "Приключения": [
        {"title": "Остров сокровищ", "author": "Роберт Льюис Стивенсон", "year": 1883, "description": "Поиски пиратского клада на далеком острове."},
        {"title": "Дети капитана Гранта", "author": "Жюль Верн", "year": 1868, "description": "Путешествие вдоль 37-й параллели в поисках пропавшего капитана."},
        {"title": "Три мушкетера", "author": "Александр Дюма", "year": 1844, "description": "Приключения д'Артаньяна и его верных друзей."},
        {"title": "Робинзон Крузо", "author": "Даниэль Дефо", "year": 1719, "description": "Моряк выживает 28 лет на необитаемом острове."},
        {"title": "Вокруг света за 80 дней", "author": "Жюль Верн", "year": 1872, "description": "Филеас Фогг держит пари о совершении кругосветки."},
        {"title": "Сердца трех", "author": "Джек Лондон", "year": 1920, "description": "Поиски сокровищ майя и любовный треугольник."},
        {"title": "Копьё Судьбы", "author": "Генри Райдер Хаггард", "year": 1885, "description": "Приключения Аллана Квотермейна в дебрях Африки."},
        {"title": "Затерянный мир", "author": "Артур Конан Дойл", "year": 1912, "description": "Экспедиция на южноамериканское плато с динозаврами."},
        {"title": "Одиссея капитана Блада", "author": "Рафаэль Сабатини", "year": 1922, "description": "Врач становится благородным пиратским капитаном."},
        {"title": "Белый Клык", "author": "Джек Лондон", "year": 1906, "description": "Судьба полуволка-полусобаки на Аляске."}
    ],
    "Биография": [
        {"title": "Стив Джобс", "author": "Уолтер Айзексон", "year": 2011, "description": "Официальная биография основателя компании Apple."},
        {"title": "Илон Маск", "author": "Эшли Вэнс", "year": 2015, "description": "История успеха основателя SpaceX и Tesla."},
        {"title": "Дневник Анны Франк", "author": "Анна Франк", "year": 1947, "description": "Записи еврейской девочки во время нацистской оккупации."},
        {"title": "Моя жизнь, мои достижения", "author": "Генри Форд", "year": 1922, "description": "Автобиография создателя конвейерного производства."},
        {"title": "Продавец обуви", "author": "Фил Найт", "year": 2016, "description": "История создания бренда Nike от его основателя."},
        {"title": "Черчилль: Тяжесть славы", "author": "Рой Дженкинс", "year": 2001, "description": "Подробное жизнеописание легендарного премьер-министра."},
        {"title": "Леонардо да Винчи", "author": "Уолтер Айзексон", "year": 2017, "description": "Жизнь гения Возрождения на основе его дневников."},
        {"title": "Фрида Кало", "author": "Хейден Эррера", "year": 1983, "description": "Трагическая и яркая судьба мексиканской художницы."},
        {"title": "Вы, конечно, шутите, мистер Фейнман!", "author": "Ричард Фейнман", "year": 1985, "description": "Воспоминания физика-нобелевщика и веселого человека."},
        {"title": "Автобиография Бенджамина Франклина", "author": "Бенджамин Франклин", "year": 1791, "description": "Жизненный путь одного из отцов-основателей США."}
    ],
    "Бизнес": [
        {"title": "Богатый папа, бедный папа", "author": "Роберт Кийосаки", "year": 1997, "description": "Уроки финансовой грамотности и инвестирования."},
        {"title": "От хорошего к великому", "author": "Джим Коллинз", "year": 2001, "description": "Почему одни компании совершают прорыв, а другие нет."},
        {"title": "Думай и богатей", "author": "Наполеон Хилл", "year": 1937, "description": "Классические законы достижения материального успеха."},
        {"title": "Квадрант денежного потока", "author": "Роберт Кийосаки", "year": 1998, "description": "Как перейти от работы по найму к инвестициям."},
        {"title": "Разумный инвестор", "author": "Бенджамин Грэм", "year": 1949, "description": "Базовое руководство по стоимостному инвестированию."},
        {"title": "Rework: Бизнес без предрассудков", "author": "Джейсон Фрайд", "year": 2010, "description": "Новый взгляд на организацию и ведение бизнеса."},
        {"title": "Клиенты на всю жизнь", "author": "Карл Сьюэлл", "year": 1990, "description": "Практическое руководство по удержанию клиентов."},
        {"title": "Жесткий менеджмент", "author": "Дэн Кеннеди", "year": 2008, "description": "Как заставить людей работать на результат."},
        {"title": "Стратегия голубого океана", "author": "В. Чан Ким", "year": 2004, "description": "Как создать бесконкурентный рынок."},
        {"title": "Самый богатый человек в Вавилоне", "author": "Джордж Клейсон", "year": 1926, "description": "Древние секреты финансового успеха в притчах."}
    ],
    "Психология": [
        {"title": "Думай медленно... Решай быстро", "author": "Даниэль Канеман", "year": 2011, "description": "Две системы мышления и ошибки принятия решений."},
        {"title": "Человек в поисках смысла", "author": "Виктор Франкл", "year": 1946, "description": "Опыт выживания в концлагере и поиск смысла жизни."},
        {"title": "Игры, в которые играют люди", "author": "Эрик Берн", "year": 1964, "description": "Психология человеческих взаимоотношений и сценарии."},
        {"title": "Сказать жизни Да!", "author": "Виктор Франкл", "year": 1946, "description": "Психолог в нацистском концентрационном лагере."},
        {"title": "Психология влияния", "author": "Роберт Чалдини", "year": 1984, "description": "6 механизмах убеждения и защиты от них."},
        {"title": "7 навыков высокоэффективных людей", "author": "Стивен Кови", "year": 1989, "description": "Развитие личности и достижение целей."},
        {"title": "Сила подсознания", "author": "Джо Диспенза", "year": 2012, "description": "Как изменить свое мышление за 4 недели."},
        {"title": "Тонкое искусство пофигизма", "author": "Марк Мэнсон", "year": 2016, "description": "Парадоксальный способ жить счастливой жизнью."},
        {"title": "Эмоциональный интеллект", "author": "Дэниел Гоулман", "year": 1995, "description": "Почему EQ может быть важнее IQ."},
        {"title": "Тело помнит все", "author": "Бессел ван дер Колк", "year": 2014, "description": "Влияние психологических травм на тело и разум."}
    ],
    "Классика": [
        {"title": "Преступление и наказание", "author": "Федор Достоевский", "year": 1866, "description": "Мучения Раскольникова после убийства процентщицы."},
        {"title": "Мастер и Маргарита", "author": "Михаил Булгаков", "year": 1940, "description": "Визит Дьявола в Москву 30-х годов и история любви."},
        {"title": "Евгений Онегин", "author": "Александр Пушкин", "year": 1833, "description": "Роман в стихах о разочарованном дворянине."},
        {"title": "Анна Каренина", "author": "Лев Толстой", "year": 1877, "description": "Трагическая история любви замужней женщины."},
        {"title": "Отцы и дети", "author": "Иван Тургенев", "year": 1862, "description": "Конфликт поколений и нигилизм Базарова."},
        {"title": "Мертвые души", "author": "Николай Гоголь", "year": 1842, "description": "Авантюры Чичикова по скупке умерших крестьян."},
        {"title": "Герой нашего времени", "author": "Михаил Лермонтов", "year": 1840, "description": "Портрет лишнего человека Григория Печорина."},
        {"title": "Портрет Дориана Грея", "author": "Оскар Уайльд", "year": 1890, "description": "Портрет стареет вместо своего юного владельца."},
        {"title": "Отверженные", "author": "Виктор Гюго", "year": 1862, "description": "Жизнь каторжника Жана Вальжана во Франции."},
        {"title": "Сто лет одиночества", "author": "Габриэль Гарсиа Маркес", "year": 1967, "description": "История семи поколений рода Буэндиа в Макондо."}
    ],
    "Драма": [
        {"title": "Гамлет", "author": "Уильям Шекспир", "year": 1603, "description": "Принц Датский мстит за убийство своего отца."},
        {"title": "Ромео и Джульетта", "author": "Уильям Шекспир", "year": 1597, "description": "Трагическая любовь юноши и девушки из враждующих семей."},
        {"title": "На дне", "author": "Максим Горький", "year": 1902, "description": "Жизнь обитателей ночлежного дома."},
        {"title": "Смерть коммивояжера", "author": "Артур Миллер", "year": 1949, "description": "Крах американской мечты в жизни обычного продавца."},
        {"title": "Трамвай «Желание»", "author": "Теннесси Уильямс", "year": 1947, "description": "Конфликт увядающей южной аристократки и грубого работяги."},
        {"title": "Вишневый сад", "author": "Антон Чехов", "year": 1903, "description": "Упадок дворянского гнезда и продажа имения за долги."},
        {"title": "Кто боится Вирджинии Вулф?", "author": "Эдвард Олби", "year": 1962, "description": "Психологические игры зрелой семейной пары."},
        {"title": "Чайка", "author": "Антон Чехов", "year": 1896, "description": "Пьеса о неразделенной любви и поисках в искусстве."},
        {"title": "Гроза", "author": "Александр Островский", "year": 1859, "description": "Трагедия Катерины в душной атмосфере купеческого города."},
        {"title": "Король Лир", "author": "Уильям Шекспир", "year": 1606, "description": "Старый король делит царство между предательницами-дочерьми."}
    ],
    "Комедия": [
        {"title": "Горе от ума", "author": "Александр Грибоедов", "year": 1825, "description": "Сатира на фамусовское общество глазами Чацкого."},
        {"title": "Ревизор", "author": "Николай Гоголь", "year": 1836, "description": "Чиновники принимают мелкого проезжего за важного ревизора."},
        {"title": "Мещанин во дворянстве", "author": "Мольер", "year": 1670, "description": "Богатый мещанин пытается обучиться дворянским манерам."},
        {"title": "Двенадцать стульев", "author": "Илья Ильф, Евгений Петров", "year": 1928, "description": "Поиски бриллиантов, спрятанных в одном из стульев."},
        {"title": "Золотой теленок", "author": "Илья Ильф, Евгений Петров", "year": 1931, "description": "Остап Бендер охотится за миллионом подпольного Корейко."},
        {"title": "Собака на сене", "author": "Лопе де Вега", "year": 1618, "description": "Знать гордая не хочет любить, но и отдавать слуге не желает."},
        {"title": "Труффальдино из Бергамо", "author": "Карло Гольдони", "year": 1746, "description": "Проворотливый слуга обслуживает двух господ одновременно."},
        {"title": "Как важно быть серьезным", "author": "Оскар Уайльд", "year": 1895, "description": "Легкая комедия выдуманных имен и светских условностей."},
        {"title": "Недоросль", "author": "Денис Фонвизин", "year": 1782, "description": "Сатира на дворянское воспитание глуповатого Митрофанушки."},
        {"title": "Женитьба Фигаро", "author": "Пьер Бомарше", "year": 1784, "description": "Интриги слуги Фигаро против своего сластолюбивого графа."}
    ],
    "Научно-популярная литература": [
        {"title": "Краткая история времени", "author": "Стивен Хокинг", "year": 1988, "description": "Происхождение Вселенной, черные дыры и теория струн."},
        {"title": "Sapiens: Краткая история человечества", "author": "Юваль Ной Харари", "year": 2011, "description": "Как вид Homo Sapiens стал хозяином планеты Earth."},
        {"title": "Эгоистичный ген", "author": "Ричард Докинз", "year": 1976, "description": "Взгляд на эволюцию с точки зрения генов."},
        {"title": "Космос", "author": "Карл Саган", "year": 1980, "description": "Путешествие по Вселенной, история науки и цивилизации."},
        {"title": "Элегантно Вселенная", "author": "Брайан Грин", "year": 1999, "description": "Теория струн и скрытые измерения пространства."},
        {"title": "Ружья, микробы и сталь", "author": "Джаред Даймонд", "year": 1997, "description": "Географические причины успехов разных цивилизаций."},
        {"title": "Сомневаюсь, значит существую", "author": "Нил Деграсс Тайсон", "year": 2017, "description": "Астрофизика для тех, кому некогда читать толстые книги."},
        {"title": "Занимательная физика", "author": "Яков Перельман", "year": 1913, "description": "Занимательные задачи и парадоксы повседневной физики."},
        {"title": "Мозг и душа", "author": "Крис Фрит", "year": 2007, "description": "Как нейробиология объясняет наш внутренний мир."},
        {"title": "Сумма технологии", "author": "Станислав Лем", "year": 1964, "description": "Философский анализ будущего науки, ИИ и виртуальности."}
    ],
    "Детская литература": [
        {"title": "Маленький принц", "author": "Антуан де Сент-Экзюпери", "year": 1943, "description": "Философская сказка о дружбе, любви и ответственности."},
        {"title": "Приключения Тома Сойера", "author": "Марк Твен", "year": 1876, "description": "Веселая жизнь мальчишки на берегу Миссисипи."},
        {"title": "Алиса в Стране чудес", "author": "Льюис Кэрролл", "year": 1865, "description": "Девочка падает в кроличью нору в мир сюрреализма."},
        {"title": "Волшебник Изумрудного города", "author": "Александр Волков", "year": 1939, "description": "Элли и ее друзья идут к великому Гудвину."},
        {"title": "Пеппи Длинныйчулок", "author": "Астрид Линдгрен", "year": 1945, "description": "Приключения невероятно сильной и независимой девочки."},
        {"title": "Приключения Незнайки", "author": "Николай Носов", "year": 1953, "description": "Жизнь коротышек в Цветочном городе."},
        {"title": "Сказка о царе Салтане", "author": "Александр Пушкин", "year": 1831, "description": "Классическая сказка о князе Гвидоне и Лебеди."},
        {"title": "Денискины рассказы", "author": "Виктор Драгунский", "year": 1959, "description": "Забавные истории советского школьника Дениски."},
        {"title": "Муми-тролль и комета", "author": "Туве Янссон", "year": 1946, "description": "Жители Долины муми-троллей спасаются от кометы."},
        {"title": "Винни-Пух и все-все-все", "author": "Алан Милн", "year": 1926, "description": "История плюшевого медвежонка и его лесных друзей."}
    ]
}


# === ДАННЫЕ ПОЛЬЗОВАТЕЛЕЙ (JSON) ===
user_data = {}

def load_data():
    global user_data
    if os.path.exists("users.json"):
        with open("users.json", "r", encoding="utf-8") as f:
            user_data = json.load(f)

def save_data():
    with open("users.json", "w", encoding="utf-8") as f:
        json.dump(user_data, f, ensure_ascii=False, indent=4)


# === FSM СОСТОЯНИЯ ===
class UserProfileState(StatesGroup):
    waiting_for_name = State()
    waiting_for_favorite_genre = State()
    waiting_for_favorite_book = State()
    edit_single_name = State()
    edit_single_genre = State()
    edit_single_book = State()
    waiting_for_search_query = State()


# === КЛАВИАТУРЫ ===
def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎲 Рекомендация"), KeyboardButton(text="📚 По жанрам")],
            [KeyboardButton(text="🔍 Поиск"), KeyboardButton(text="📁 Мои списки")],
            [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="⚙️ Изменить профиль")]
        ],
        resize_keyboard=True
    )
    return keyboard

def get_genres_inline_keyboard():
    genres = [
        ("📚 Фэнтези", "genre_Фэнтези"), ("🕵️ Детектив", "genre_Детектив"),
        ("🚀 Фантастика", "genre_Фантастика"), ("❤️ Роман", "genre_Роман"),
        ("😱 Ужасы", "genre_Ужасы"), ("🔍 Триллер", "genre_Триллер"),
        ("🏛 Исторический", "genre_Исторический роман"), ("🌍 Приключения", "genre_Приключения"),
        ("👤 Биография", "genre_Биография"), ("💼 Бизнес", "genre_Бизнес"),
        ("🧠 Психология", "genre_Психология"), ("📖 Классика", "genre_Классика"),
        ("🎭 Драма", "genre_Драма"), ("😂 Комедия", "genre_Комедия"),
        ("🔬 Научпоп", "genre_Научно-популярная литература"), ("👶 Детская", "genre_Детская литература")
    ]
    
    inline_keyboard = []
    for i in range(0, len(genres), 2):
        row = [InlineKeyboardButton(text=genres[i][0], callback_data=genres[i][1])]
        if i + 1 < len(genres):
            row.append(InlineKeyboardButton(text=genres[i+1][0], callback_data=genres[i+1][1]))
        inline_keyboard.append(row)
        
    return InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

def get_edit_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👤 Имя", callback_data="edit_name")],
            [InlineKeyboardButton(text="📚 Любимый жанр", callback_data="edit_genre")],
            [InlineKeyboardButton(text="❤️ Любимая книга", callback_data="edit_book")]
        ]
    )

def get_book_action_keyboard(book_title):
    """Клавиатура управления книгой (добавление в списки)"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить в список", callback_data=f"addlist_{book_title}")]
        ]
    )

def get_status_keyboard(book_title):
    """Клавиатура выбора статуса книги"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Прочитано", callback_data=f"setstatus_read_{book_title}")],
            [InlineKeyboardButton(text="📌 В планах", callback_data=f"setstatus_planned_{book_title}")],
            [InlineKeyboardButton(text="📖 Читаю", callback_data=f"setstatus_reading_{book_title}")],
            [InlineKeyboardButton(text="❤️ Любимые", callback_data=f"setstatus_favorite_{book_title}")],
            [InlineKeyboardButton(text="❌ Заброшена", callback_data=f"setstatus_dropped_{book_title}")]
        ]
    )


# === ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ ===
def format_book(book, genre_name=""):
    genre_str = f"🏷 <b>Жанр:</b> {genre_name}\n" if genre_name else ""
    return (
        f"📖 <b>{book['title']}</b> ({book['year']} г.)\n"
        f"✍️ <b>Автор:</b> {book['author']}\n"
        f"{genre_str}"
        f"📝 <b>Описание:</b> {book['description']}"
    )


# === ОБРАБОТЧИКИ КОМАНД ===

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)

    if user_id in user_data:
        await message.answer(
            f"С возвращением, {user_data[user_id]['name']}! 📚\nИспользуйте меню ниже.",
            reply_markup=get_main_keyboard()
        )
        return

    await state.set_state(UserProfileState.waiting_for_name)
    await message.answer("Добро пожаловать в «Мини-библиотеку»! 📚\n\n1. Как тебя зовут?")


# === FSM АНКЕТА ===
@router.message(UserProfileState.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(UserProfileState.waiting_for_favorite_genre)
    await message.answer("2. Какой у тебя любимый жанр книг?")

@router.message(UserProfileState.waiting_for_favorite_genre)
async def process_genre(message: Message, state: FSMContext):
    await state.update_data(favorite_genre=message.text.strip())
    await state.set_state(UserProfileState.waiting_for_favorite_book)
    await message.answer("3. Какая у тебя любимая книга?")

@router.message(UserProfileState.waiting_for_favorite_book)
async def process_book(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    data = await state.get_data()

    user_data[user_id] = {
        "name": data.get("name"),
        "favorite_genre": data.get("favorite_genre"),
        "favorite_book": message.text.strip(),
        "lists": {
            "read": [],
            "planned": [],
            "reading": [],
            "favorite": [],
            "dropped": []
        }
    }
    save_data()
    await state.clear()

    await message.answer("Регистрация завершена! 🎉", reply_markup=get_main_keyboard())


# === РЕКОМЕНДАЦИЯ И ЖАНРЫ ===

@router.message(F.text == "🎲 Рекомендация")
@router.message(Command("random"))
async def cmd_random_recommendation(message: Message):
    all_genres = list(BOOKS_DATABASE.keys())
    random_genre = random.choice(all_genres)
    random_book = random.choice(BOOKS_DATABASE[random_genre])

    text = f"🎲 <b>Случайная рекомендация:</b>\n\n" + format_book(random_book, random_genre)
    await message.answer(text, parse_mode="HTML", reply_markup=get_book_action_keyboard(random_book["title"]))


@router.message(F.text == "📚 По жанрам")
@router.message(Command("genre"))
async def cmd_show_genres(message: Message):
    await message.answer("Выберите интересующий вас жанр:", reply_markup=get_genres_inline_keyboard())


@router.callback_query(F.data.startswith("genre_"))
async def process_genre_click(call: CallbackQuery):
    genre_name = call.data.split("genre_")[1]
    
    if genre_name in BOOKS_DATABASE:
        random_book = random.choice(BOOKS_DATABASE[genre_name])
        text = f"📚 <b>Рекомендация в жанре «{genre_name}»:</b>\n\n" + format_book(random_book)
        
        await call.message.answer(
            text, 
            parse_mode="HTML", 
            reply_markup=get_book_action_keyboard(random_book["title"])
        )
    await call.answer()


# === ПОИСК КНИГ ===

@router.message(F.text == "🔍 Поиск")
@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    await state.set_state(UserProfileState.waiting_for_search_query)
    await message.answer("🔍 Введите название книги или имя автора для поиска:")


@router.message(UserProfileState.waiting_for_search_query)
async def process_search_query(message: Message, state: FSMContext):
    query = message.text.strip().lower()
    await state.clear()

    found_books = []
    for genre, books in BOOKS_DATABASE.items():
        for book in books:
            if query in book["title"].lower() or query in book["author"].lower():
                found_books.append((book, genre))

    if not found_books:
        await message.answer("❌ К сожалению, ничего не найдено.", reply_markup=get_main_keyboard())
        return

    await message.answer(f"🔎 Найдено книг: {len(found_books)}")
    for book, genre in found_books[:5]:  # Показываем первые 5 совпадений
        text = format_book(book, genre)
        await message.answer(text, parse_mode="HTML", reply_markup=get_book_action_keyboard(book["title"]))


# === ЛИЧНЫЕ СПИСКИ И СТАТУСЫ ===

@router.callback_query(F.data.startswith("addlist_"))
async def process_add_to_list(call: CallbackQuery):
    book_title = call.data.split("addlist_")[1]
    await call.message.answer(
        f"Выберите статус для книги <b>«{book_title}»</b>:",
        parse_mode="HTML",
        reply_markup=get_status_keyboard(book_title)
    )
    await call.answer()


@router.callback_query(F.data.startswith("setstatus_"))
async def process_set_status(call: CallbackQuery):
    user_id = str(call.from_user.id)
    _, status, book_title = call.data.split("_", 2)

    # Инициализация структуры списков, если ее еще нет
    if "lists" not in user_data[user_id]:
        user_data[user_id]["lists"] = {"read": [], "planned": [], "reading": [], "favorite": [], "dropped": []}

    # Удаляем книгу из других списков, чтобы не было дублей
    for s in user_data[user_id]["lists"]:
        if book_title in user_data[user_id]["lists"][s]:
            user_data[user_id]["lists"][s].remove(book_title)

    # Добавляем в выбранный список
    user_data[user_id]["lists"][status].append(book_title)
    save_data()

    status_names = {
        "read": "✅ Прочитано",
        "planned": "📌 В планах",
        "reading": "📖 Читаю",
        "favorite": "❤️ Любимые",
        "dropped": "❌ Заброшена"
    }

    await call.message.edit_text(f"Книга <b>«{book_title}»</b> добавлена в список <b>{status_names[status]}</b>!", parse_mode="HTML")
    await call.answer()


@router.message(F.text == "📁 Мои списки")
@router.message(Command("mylists"))
async def cmd_my_lists(message: Message):
    user_id = str(message.from_user.id)
    
    if user_id not in user_data or "lists" not in user_data[user_id]:
        await message.answer("У вас пока нет сохраненных книг.")
        return

    lists = user_data[user_id]["lists"]
    
    text = "📁 <b>Ваши списки книг:</b>\n\n"
    
    text += f"✅ <b>Прочитано ({len(lists.get('read', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('read', [])) if lists.get('read') else "Пусто") + "\n\n"
    
    text += f"📌 <b>В планах ({len(lists.get('planned', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('planned', [])) if lists.get('planned') else "Пусто") + "\n\n"

    text += f"📖 <b>Читаю ({len(lists.get('reading', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('reading', [])) if lists.get('reading') else "Пусто") + "\n\n"

    text += f"❤️ <b>Любимые ({len(lists.get('favorite', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('favorite', [])) if lists.get('favorite') else "Пусто") + "\n\n"

    text += f"❌ <b>Заброшены ({len(lists.get('dropped', []))}):</b>\n"
    text += ("• " + "\n• ".join(lists.get('dropped', [])) if lists.get('dropped') else "Пусто")

    await message.answer(text, parse_mode="HTML")


# === ПРОФИЛЬ И РЕДАКТИРОВАНИЕ ===

@router.message(F.text == "👤 Профиль")
@router.message(Command("profile"))
async def cmd_profile(message: Message):
    user_id = str(message.from_user.id)
    if user_id in user_data:
        profile = user_data[user_id]
        profile_text = (
            "📖 <b>Ваш профиль</b>\n\n"
            f"👤 <b>Имя:</b> {profile['name']}\n"
            f"📚 <b>Любимый жанр:</b> {profile['favorite_genre']}\n"
            f"❤️ <b>Любимая книга:</b> {profile['favorite_book']}"
        )
        await message.answer(profile_text, parse_mode="HTML")
    else:
        await message.answer("Профиль не найден. Пройдите регистрацию через /start")


@router.message(F.text == "⚙️ Изменить профиль")
@router.message(Command("edit_profile"))
async def cmd_edit_profile(message: Message):
    user_id = str(message.from_user.id)
    if user_id not in user_data:
        await message.answer("Сначала зарегистрируйтесь с помощью /start")
        return

    await message.answer("⚙️ Что вы хотите изменить?", reply_markup=get_edit_keyboard())


@router.callback_query(F.data == "edit_name")
async def cb_edit_name(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserProfileState.edit_single_name)
    await call.message.answer("✍️ Введите новое имя:")
    await call.answer()

@router.callback_query(F.data == "edit_genre")
async def cb_edit_genre(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserProfileState.edit_single_genre)
    await call.message.answer("✍️ Введите ваш новый любимый жанр:")
    await call.answer()

@router.callback_query(F.data == "edit_book")
async def cb_edit_book(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserProfileState.edit_single_book)
    await call.message.answer("✍️ Введите вашу новую любимую книгу:")
    await call.answer()


@router.message(UserProfileState.edit_single_name)
async def update_single_name(message: Message, state: FSMContext):
    user_data[str(message.from_user.id)]["name"] = message.text.strip()
    save_data()
    await state.clear()
    await message.answer("✅ Имя обновлено!", reply_markup=get_main_keyboard())

@router.message(UserProfileState.edit_single_genre)
async def update_single_genre(message: Message, state: FSMContext):
    user_data[str(message.from_user.id)]["favorite_genre"] = message.text.strip()
    save_data()
    await state.clear()
    await message.answer("✅ Любимый жанр обновлен!", reply_markup=get_main_keyboard())

@router.message(UserProfileState.edit_single_book)
async def update_single_book(message: Message, state: FSMContext):
    user_data[str(message.from_user.id)]["favorite_book"] = message.text.strip()
    save_data()
    await state.clear()
    await message.answer("✅ Любимая книга обновлена!", reply_markup=get_main_keyboard())


# === ЗАПУСК БОТА ===
async def main():
    load_data()
    bot = Bot(token=TOKEN)
    print("Бот успешно запущен!")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")