"""
Поиск данных в Shikimori (далее — SH) и их обработка.
"""
# import json
from shikimori_api import Shikimori

# from input import *
from config import FORM_WA_SH, FORM_SH_WA, IGNORED_GENRES, GENRES_SH
from decode_name import normal_name, hours_minutes
from constants import A, M, SH


# OAuth
# def token_saver(token: dict):
#     with open('token.json', 'w') as f:
#         f.write(json.dumps(token))
#
#
# session = Shikimori('APP_NAME', client_id='CLIENT_ID', client_secret='CLIENT_SECRET', token_saver=token_saver)
#
# print(session.get_auth_url())
# code = input('Authorization Code: ')
# session.fetch_token(code)
#
# # After receiving and saving token, you can load it from file:
# with open('token.json') as f:
#     token = json.load(f)
# session = Shikimori('APP_NAME', client_id='CLIENT_ID', client_secret='CLIENT_SECRET',
#                     token=token, token_saver=token_saver)


session = Shikimori()
api = session.get_api()

external_links = {}

# GET /api/animes?search=KonoSuba&kind=movie
# animes = api.animes.GET(search=title, kind=FORM_WA_SH[form], season=str(year))
# roles = api.animes(animes[0]['id']).roles.GET()
# d = []
# for r in roles:
#     if not r['character'] and "Director" in r['roles']:
#         d.append(r['person']['name'])
# print(animes[0]['name'])
# print(d)
# # GET /api/animes/1
# a1 = api.animes(1).GET()
# print(a1)
# # GET /api/animes/1/screenshots
# a1s = api.animes(1).screenshots.GET()
# print(a1s)


def search_anime(
        search: str, year: int, form: str
) -> dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None]]:
    """
    Поиск anime в SH.
    :param search: Наименование anime.
    :param year: Год премьеры.
    :param form: Формат.
    :return: Словарь словарей данных по anime в SH.
    """
    animes = api.animes.GET(search=search, season=str(year), kind=FORM_WA_SH[form])
    return {anime['id']: api.animes(anime['id']).GET() for anime in animes}


def search_manga(
        search: str, year: int
) -> dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None]]:
    """
    Поиск манги в SH.
    :param search: Наименование манги.
    :param year: Год премьеры.
    :return: Словарь словарей данных по манге в SH.
    """
    mangas = api.mangas.GET(search=search, season=str(year), kind="!light_novel,!novel,!doujin")
    return {manga['id']: api.mangas(manga['id']).GET() for manga in mangas
            if normal_name(manga['name']) == normal_name(search)}


def manga_pages_from_anime(
        sh_anime_pages: dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] |
                                            bool | None]],
        sh_manga_pages: dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] |
                                            bool | None]]
) -> tuple[dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None]],
           dict[int, int]]:
    """
    Поиск связанной с anime манги и добавление её в словарь страниц манги в SH.
    А также составление словаря связей anime с мангой.
    :param sh_anime_pages: Словарь словарей данных по anime в SH.
    :param sh_manga_pages: Словарь словарей данных по манге в SH.
    :return: Кортеж: обновлённый словарь страниц манги в SH и словарь связей anime с мангой.
    """
    def related_manga(mid: int) -> None:
        """
        Добавление манги в словарь страниц манги в SH.
        :param mid: ID манги в SH.
        """
        nonlocal sh_manga_pages
        manga = api.mangas(mid).GET()
        if not sh_manga_pages:
            sh_manga_pages = {}
        sh_manga_pages[mid] = manga
        related_m = api.mangas(mid).related.GET()
        for rel in related_m:
            if rel[M]:
                nid = rel[M]['id']
                if nid not in sh_manga_pages:
                    related_manga(nid)

    rm = {}
    for aid, anime in sh_anime_pages.items():
        related = api.animes(aid).related.GET()
        for el in related:
            if el[M]:
                mid = el[M]['id']
                if not sh_manga_pages or mid not in sh_manga_pages:
                    related_manga(mid)
                rm[aid] = mid
    return sh_manga_pages, rm


def related_anime(
        aid: int,
        sh_anime_pages: dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] |
                                            bool | None]]
) -> dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None]]:
    """
    Поиск связанного anime в SH и добавление его в словарь страниц anime в SH.
    :param aid: ID anime в SH.
    :param sh_anime_pages: Словарь словарей данных по anime в SH.
    :return: Обновлённый словарь словарей данных по anime в SH.
    """
    anime = api.animes(aid).GET()
    if not sh_anime_pages:
        sh_anime_pages = {}
    sh_anime_pages[aid] = anime
    related = api.animes(aid).related.GET()
    for el in related:
        if el[A]:
            nid = el[A]['id']
            if nid not in sh_anime_pages:
                sh_anime_pages = related_anime(nid, sh_anime_pages)
    return sh_anime_pages


def anime_pages_from_manga(
        sh_manga_pages: dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] |
                                            bool | None]],
        sh_anime_pages: dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] |
                                            bool | None]]
) -> dict[int, dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None]]:
    """
    Добавление anime, связанных с мангой из словаря страниц манги в SH, в словарь страниц anime в SH.
    :param sh_manga_pages: Словарь словарей данных по манге в SH.
    :param sh_anime_pages: Словарь словарей данных по anime в SH.
    :return: Обновлённый словарь словарей данных по anime в SH.
    """
    for mid, manga in sh_manga_pages.items():
        related = api.mangas(mid).related.GET()
        for el in related:
            if el[A]:
                aid = el[A]['id']
                if not sh_anime_pages or aid not in sh_anime_pages:
                    sh_anime_pages = related_anime(aid, sh_anime_pages)
    return sh_anime_pages


def _manga_id(id_: int, _res: str) -> int | None:
    """
    Извлечение ID манги во внешнем ресурсе по ссылке в SH.
    :param id_: ID манги в БД SH.
    :return: ID манги во внешнем ресурсе, если найдена ссылка в SH. Иначе — None.
    """
    global external_links
    if M not in external_links:
        external_links[M] = api.mangas(id_).external_links.GET()
    for el in external_links[M]:
        if el['kind'] == _res:
            return int(el['url'][el['url'].find("?id=") + 4:])


def ann_manga_id(id_: int) -> int | None:
    """
    Извлечение ID манги в ANN по ссылке в SH.
    :param id_: ID манги в БД SH.
    :return: ID манги в ANN, если найдена ссылка в SH. Иначе — None.
    """
    return _manga_id(id_, "anime_news_network")


def person(pid: int) -> dict[str, str]:
    """
    Извлечение персоны из БД SH.
    :param pid: ID персоны в SH.
    :return: Словарь персоны в SH.
    """
    p = api.people(pid).GET()
    res = {'name_orig': p['japanese']}
    for k, pn in {'name_rom': p['name'], 'name_rus': p['russian']}.items():
        n = pn.split()
        res[k] = (n[1] + " " if len(n) > 1 else "") + n[0]
    return res


def authors(mid: int) -> dict[int, dict[str, str]]:
    """
    Извлечение имён авторов из БД SH.
    :param mid: ID манги в SH.
    :return: Словарь словарей авторов манги.
    """
    roles = api.mangas(mid).roles.GET()
    d = []
    for r in roles:
        if not r['character'] and "Story & Art" in r['roles']:
            d.append(person(r['person']['id']))
    if len(d):
        return d


def publications(publishers: list) -> dict[int, dict[str, str]]:
    """
    Извлечение изданий из БД SH.
    :param publishers: Список издательств.
    :return: Словарь изданий.
    """
    # Пока не понятно, что будет в списке.
    return publishers if publishers else {}


def extraction_manga(
        manga: dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None]
) -> dict[str, str | dict[int, dict[str, str]] | list[str] | int | None]:
    """
    Извлечение манги из SH.
    :param manga: Словарь данных по манге в SH.
    :return: Итоговый словарь данных по манге в SH.
    {
        'name_orig': str,
        'name_rom': str,
        'name_eng': str,
        'name_rus': str,
        'author_of_manga': dict[int, dict[str, str]],
        'date_of_premiere': str,
        'publication': dict[int, dict[str, str]],
        'genre': list[str],
        'poster': str,
        'wa': int,
        'ann': int
    }
    """
    print("- sh.extraction_manga(manga):", end=" ")
    result = {
        'name_orig': manga['japanese'][0],
        'name_rom': manga['name'],
        'name_eng': manga['english'][0],
        'name_rus': manga['russian'],
        'author_of_manga': authors(manga['id']),
        'date_of_premiere': manga['aired_on'],
        'publication': publications(manga['publishers']),
        'genre': [GENRES_SH[g['name']] for g in manga['genres'] if g['name'] not in IGNORED_GENRES],
        'poster': SH + manga['image']['original'],
        'wa': _manga_id(manga['id'], "world_art"),
        'ann': _manga_id(manga['id'], "anime_news_network")
    }
    print(result['name_rom'])
    return result


# def studios(_studios: list[dict[str, str | int | bool | None] | None]) -> list[str] | None:
#     """
#     Форматирование списка студий из SH.
#     :param _studios: Список словарей студий из SH.
#     :return: Форматированный список студий.
#     """
#     return [s['name'] for s in _studios]


def directors(aid: int) -> list[dict[str, str]] | None:  # anime: dict[str, str]; aid = anime['id']
    """
    Извлечение режиссёров из БД SH.
    :param aid: ID anime в БД SH.
    :return: Список словарей режиссёров в SH. None — если нет информации о режиссёрах.
    """
    roles = api.animes(aid).roles.GET()
    d = []
    for r in roles:
        if not r['character'] and "Director" in r['roles']:
            d.append(person(r['person']['id']))
    if len(d):
        return d


# def genres(_genres: list[dict[str, str | int] | None]) -> list[str] | None:
#     """
#     Форматирование списка жанров из SH.
#     :param _genres: Список словарей жанров по anime в SH.
#     :return: Форматированный список жанров.
#     """
#     return [GENRES_SH[g['name']] for g in _genres if g['name'] not in IGNORED_GENRES]


# def poster(anime: dict[str, str | int | dict[str, str] | list[str | dict[str, int | str] | None] | None] | None
#            ) -> str | None:
#     """
#     Извлечение URL постера из SH.
#     :param anime: Словарь данных по anime в SH.
#     :return: URL постера в SH.
#     """
#     return SH + anime['image']['original']


def _anime_id(id_: int, _res: str) -> int | None:
    """
    Извлечение ID anime во внешнем ресурсе по ссылке в SH.
    :param id_: ID anime в БД SH.
    :return: ID anime во внешнем ресурсе, если найдена ссылка в SH. Иначе — None.
    """
    global external_links
    if A not in external_links:
        external_links[A] = api.animes(id_).external_links.GET()
    for el in external_links[A]:
        if el['kind'] == _res:
            return int(el['url'][el['url'].find("?id=") + 4:])


# def wa_anime_id(id_: int) -> int | None:
#     """
#     Извлечение ID anime в WA по ссылке в SH.
#     :param id_: ID anime в БД SH.
#     :return: ID anime в WA, если найдена ссылка в SH. Иначе — None.
#     """
#     return _anime_id(id_, "world_art")


def ann_anime_id(id_: int) -> int | None:
    """
    Извлечение ID anime в ANN по ссылке в SH.
    :param id_: ID anime в БД SH.
    :return: ID anime в ANN, если найдена ссылка в SH. Иначе — None.
    """
    return _anime_id(id_, "anime_news_network")


def extraction_anime(
        anime: dict[str, int | str | dict[str, str] | list[str | dict[str, str | int] | None] | bool | None] | None,
        mid: int | None = None
) -> dict[str, str | int | list[str] | list[dict[str, str]] | None]:
    """
    Извлечение anime из SH.
    :param anime: Словарь данных по anime в SH.
    :param mid: ID связанной манги в SH.
    :return: Итоговый словарь данных по anime в SH.
    {
        'name_orig': str,
        'name_rom': str,
        'name_eng': str,
        'name_rus': str,
        'format': str,
        'number_of_episodes': int,
        'duration': str,
        'date_of_premiere': str,
        'studio': list[str],
        'director': dict[int, dict[str, str]],
        'genre': list[str],
        'notes': str,
        'poster': str,
        'wa': int,
        'ann': int,
        ['manga_id': int]
    }
    """
    print("- sh.extraction_anime(anime):", end=" ")
    result = {
        'name_orig': anime['japanese'][0],
        'name_rom': anime['name'],
        'name_eng': anime['english'][0],
        'name_rus': anime['russian'],
        'format': FORM_SH_WA[anime['kind']],
        'number_of_episodes': anime['episodes'],
        'duration': hours_minutes(anime['duration']),
        'date_of_premiere': anime['aired_on'],
        'studio': [s['name'] for s in anime['studios']],
        'director': directors(anime['id']),
        'genre': [GENRES_SH[g['name']] for g in anime['genres'] if g['name'] not in IGNORED_GENRES],
        'notes': "",
        'poster': SH + anime['image']['original'],
        'wa': _anime_id(anime['id'], "world_art"),
        'ann': _anime_id(anime['id'], "anime_news_network")
    }
    if mid:
        result[M + '_id'] = mid
    print(result['name_rom'])
    return result
