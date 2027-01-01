#!/usr/bin/python
###################################
# # __author__ = "Lululla"      # #
# # __copyright__ = "AGP Team"  # #
# # __modified_by__ = "MNASR"   # #
###################################

# Standard library
import logging
import threading
from datetime import datetime
from functools import lru_cache
from json import loads as json_loads
from os import makedirs, remove
from os.path import exists, getsize, join, splitext
from re import DOTALL, IGNORECASE, compile, findall, sub
from threading import Thread
from time import sleep
from unicodedata import normalize

import urllib3

# Third-party libraries
from PIL import Image  # pyright: ignore[reportMissingImports]
from Plugins.Extensions.CustomChannelSelection.api_config import cfg
from requests import codes
from requests.exceptions import HTTPError, RequestException

# Enigma2 specific
from Components.config import config

from .Css_apikeys import tmdb_api

# Local imports
from .Css_lib import split_title_and_year
from .Css_Requests import request_agent

# ========================
# DISABLE URLLIB3 DEBUG LOGS
# ========================
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("requests").setLevel(logging.WARNING)

# =========================================================
# CONFIGURABLE DEBUG FLAG
# Set to True to enable logging. Log file: /tmp/csslog/CsspDownloadThread.log
# =========================================================
DEBUG = True


def safe_log(msg, level="INFO"):
    if DEBUG or level in ["ERROR", "WARNING"]:
        try:
            log_dir = "/tmp/csslog"
            if not exists(log_dir):
                makedirs(log_dir)
            with open(join(log_dir, "CsspDownloadThread.log"), "a") as f:
                f.write("{} [{}] {}\n".format(datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"), level.upper(), msg))
        except Exception:
            pass


global my_cur_skin, srch

try:
    lng = config.osd.language.value[:-3]
except BaseException:
    lng = 'en'


isz = "185,278"


class CsspDownloadThread(Thread):

    def __init__(self, *args, **kwargs):
        Thread.__init__(self)
        self._stop_event = threading.Event()
        self.search_year = ""
        self.checkMovie = [
            "film", "movie", "фильм", "кино", "ταινία",
            "película", "cinéma", "cine", "cinema", "filma"
        ]
        self.checkTV = [
            "serial", "series", "serie", "serien", "série", "séries",
            "serious", "folge", "episodio", "episode", "épisode",
            "l'épisode", "ep.", "animation", "staffel", "soap", "doku",
            "tv", "talk", "show", "news", "factual", "entertainment",
            "telenovela", "dokumentation", "dokutainment", "documentary",
            "informercial", "information", "sitcom", "reality", "program",
            "magazine", "mittagsmagazin", "т/с", "м/с", "сезон", "с-н",
            "эпизод", "сериал", "серия", "actualité", "discussion",
            "interview", "débat", "émission", "divertissement", "jeu",
            "magasine", "information", "météo", "journal", "sport",
            "culture", "infos", "feuilleton", "téléréalité", "société",
            "clips", "concert", "santé", "éducation", "variété"
        ]

        if config.plugins.Css.cache.value:
            self.search_tmdb = lru_cache(maxsize=250)(self.search_tmdb)
            self.search_tvdb = lru_cache(maxsize=100)(self.search_tvdb)
            self.search_fanart = lru_cache(maxsize=100)(self.search_fanart)
            self.search_omdb = lru_cache(maxsize=250)(self.search_omdb)
            self.search_imdb = lru_cache(maxsize=100)(self.search_imdb)
            self.search_programmetv_google = lru_cache(
                maxsize=100)(self.search_programmetv_google)
            self.search_molotov_google = lru_cache(
                maxsize=100)(self.search_molotov_google)
            self.search_elcinema = lru_cache(maxsize=100)(self.search_elcinema)
            self.search_google = lru_cache(maxsize=100)(self.search_google)

    def _extract_year(self, description):
        try:
            years = findall(r'\b(?:19|20)\d{2}\b', description)
            if years:
                valid_years = [int(y) for y in years if 1900 <= int(y) <= 2100]
                if valid_years:
                    return str(max(valid_years))
            return ""
        except Exception:
            return ""

    def _normalize_match_title(self, value):
        value = str(value or "").lower().strip()
        value = value.replace("&", " and ")
        value = sub(r"[^a-z0-9\u0600-\u06FF]+", " ", value)
        value = sub(r"\s+", " ", value).strip()
        return value

    def _contains_arabic(self, value):
        try:
            return bool(compile(r'[\u0600-\u06FF]').search(str(value or "")))
        except Exception:
            return False

    def _get_tmdb_search_language(self, title):
        try:
            if self._contains_arabic(title):
                return "ar"
            return lng if lng else "en"
        except Exception:
            return "en"

    def checkType(self, title, shortdesc, fulldesc, original_title=""):
        fd = shortdesc.splitlines()[0] if shortdesc else fulldesc.splitlines()[
            0] if fulldesc else ''
        text = "{} {} {}".format(
            original_title or title or "", shortdesc or "", fulldesc or "").lower()

        # --- FIX 1: Removed 'global srch' to prevent Thread Race Conditions ---
        srch = "multi"

        title_lower = str(original_title or title or "").lower().strip()

        # --- FIX 2: Restricted regex to \d{1,3} to prevent matching 4-digit years like 1987 ---
        if compile(r'\s+-\s*\d{1,3}$').search(title_lower):
            srch = "tv"
            return srch, fd
        if compile(r'\b\d{1,2}\s*-\s*\d{1,3}$').search(title_lower):
            srch = "tv"
            return srch, fd
        if compile(r'\b\d{1,2}x\d{1,4}$').search(title_lower):
            srch = "tv"
            return srch, fd

        # --- NEW CZECH/SLOVAK EPISODE PATTERN ---
        # Matches events ending with "(21)" or "i (21)" (Roman numerals), ignoring years like (2000)
        if compile(r'(?:\s+[ivxlcdm]{1,4})?\s*\(\d{1,3}\)$').search(title_lower):
            srch = "tv"
            return srch, fd
        # ----------------------------------------

        tv_patterns = [
            r'\bseason\s*\d+\b', r'\bs\d+\s*e\d+\b', r'\bepisode\s*\d+\b',
            r'\bepisodio\s*\d+\b', r'\bstagione\s*\d+\b', r'\bep\.?\s*\d+\b',
            r'\bج\s*\d+\b', r'\bح\s*\d+\b', r'\bجزء\s*\d+\b',
            r'\bحلقة\s*\d+\b', r'\bالموسم\s*\d+\b', r'\bالحلقة\s*\d+\b',
            r'\bodc\.?\s*\d+\b', r'\bodcinek\s*\d+\b',
            r'\b\d{1,2}\s*-\s*\d{1,3}\b', r'\b\d{1,2}x\d{1,4}\b',
            r'\s+-\s*\d{1,3}\b'  # Restricted to 1-3 digits to ignore years
        ]

        # --- FIX 3: Added Arabic keyword for Movie (فيلم) ---
        movie_patterns = [
            r'\bfilm\b', r'\bmovie\b', r'\bpel[íi]cula\b', r'\bcinema\b',
            r'\bcin[eé]ma\b', r'\bфильм\b', r'\bkino\b', r'\bfilma\b', r'\bفيلم\b'
        ]

        for pattern in tv_patterns:
            if compile(pattern, IGNORECASE).search(text):
                srch = "tv"
                return srch, fd
        for pattern in movie_patterns:
            if compile(pattern, IGNORECASE).search(text):
                srch = "movie"
                return srch, fd
        return srch, fd

    def _select_best_tmdb_result(self, results, title_safe, srch, year=None):
        target = self._normalize_match_title(title_safe)
        candidates = []

        for each in results:
            title = each.get('name', each.get('title', ''))
            original_title = each.get(
                'original_name', each.get('original_title', ''))
            media_type = str(each.get('media_type', '')).lower()

            poster_path = each.get('poster_path')

            # --- FIX: Strictly enforce poster_path requirement BEFORE overriding media_type ---
            if not poster_path:
                continue

            if not media_type:
                if srch == "tv":
                    media_type = "serie"
                elif srch == "movie":
                    media_type = "movie"
            if media_type == "tv":
                media_type = "serie"

            if media_type not in ['movie', 'serie']:
                continue

            title_n = self._normalize_match_title(title)
            orig_n = self._normalize_match_title(original_title)
            result_year = each.get(
                'release_date', each.get('first_air_date', ''))[:4]

            score = 0
            if title_n == target:
                score += 500
            if orig_n == target:
                score += 500
            if target and target in title_n:
                score += 120
            if target and target in orig_n:
                score += 120
            if title_n and title_n in target:
                score += 80
            if orig_n and orig_n in target:
                score += 80

            if srch == 'movie' and media_type == 'movie' or srch in ('tv', 'serie') and media_type == 'serie':
                score += 200
            elif srch == 'multi':
                if media_type == 'movie' or media_type == 'serie':
                    score += 20

            if year:
                if result_year:
                    if str(year) == str(result_year):
                        score += 600
                    else:
                        score -= 500
                else:
                    score -= 150

            # --- ENHANCED TIE-BREAKER ---
            try:
                popularity = float(each.get('popularity', 0))
                vote_count = int(each.get('vote_count', 0))
                
                # 1. Popularity (Max 50 points): Helps trending/new TV shows beat old obscure movies
                score += min(popularity, 50)
                
                # 2. Vote Count (Max 120 points): Strongly favors blockbuster movies over classic TV shows
                score += min(vote_count / 20.0, 120)
            except Exception:
                popularity = 0
                
            candidates.append((each, score, popularity, result_year))

        if not candidates:
            return None, -1

        if year:
            exact_year = [(each, score, pop, ry) for each, score,
                          pop, ry in candidates if str(ry) == str(year)]
            if exact_year:
                exact_year.sort(key=lambda x: (x[1], x[2]), reverse=True)
                if exact_year[0][1] >= 0:
                    return exact_year[0][0], exact_year[0][1]

        candidates.sort(key=lambda x: (x[1], x[2]), reverse=True)
        if candidates[0][1] >= 0:
            return candidates[0][0], candidates[0][1]

        return None, -1

    def search_tmdb(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        def _strip_year_for_search(t):
            t = str(t).strip()
            t = sub(r"\s*[\(\[]\s*(?:19|20)\d{2}\s*[\)\]]\s*", " ", t)
            t = sub(r"(?<!^)\s+(?:19|20)\d{2}\s*$", "", t)
            return sub(r"\s+", " ", t).strip()

        tmdb_api_key = api_key or tmdb_api
        if not tmdb_api_key:
            return False, "No API key"

        try:
            if not dwn_poster or not title:
                return False, "Invalid input parameters"

            clean_input_title = title.replace(
                "+", " ").replace('–', '').strip()

            forced_year = ""
            split_title = clean_input_title
            try:
                split_title, forced_year = split_title_and_year(
                    clean_input_title)
            except Exception:
                forced_year = ""
                split_title = clean_input_title

            local_title_safe = _strip_year_for_search(split_title)
            if not local_title_safe:
                return False, "Invalid title after cleaning"

            srch, fd = self.checkType(
                title, shortdesc, fulldesc, original_title)
            search_language = self._get_tmdb_search_language(local_title_safe)

            desc_year = ""
            if not year:
                desc_year = self._extract_year(fd)
                year = desc_year

            if forced_year and not year:
                year = forced_year

            local_search_year = year or ""

            old_title_safe = getattr(self, "title_safe", None)
            old_search_year = getattr(self, "search_year", None)
            self.title_safe = local_title_safe
            self.search_year = local_search_year

            url = f"https://api.themoviedb.org/3/search/{srch}"
            params = {
                "api_key": tmdb_api_key,
                "language": search_language,
                "query": local_title_safe
            }

            # --- NEW: Properly handle the year parameter for TV shows ---
            if year:
                if srch in ("movie", "multi"):
                    params["year"] = year
                elif srch == "tv":
                    params["first_air_date_year"] = year
            # ------------------------------------------------------------

            try:
                safe_log("[tmdb] title flow | original='{}' | final='{}' | year='{}' | channel='{}' | srch='{}' | fd='{}'".format(
                    str(original_title or title or ""), str(
                        local_title_safe or ""), str(year or ""), str(channel or ""), str(srch), str(fd)
                ), "INFO")
            except Exception:
                pass

            response = request_agent.smart_request(
                url, params=params, verify=False)
            safe_log(f"[tmdb] search link | url={response.url}", "INFO")
            response.raise_for_status()

            if response.status_code == codes.ok:
                data = response.json()
                if data and data.get('results'):
                    rank_year = local_search_year
                    if srch == "tv":
                        rank_year = ""
                    success, msg = self.downloadData2(
                        data, dwn_poster,
                        title_safe=local_title_safe, srch=srch, search_year=rank_year
                    )
                    if success:
                        return success, msg

                # --- TMDB YEAR FALLBACK ---
                if "year" in params or "first_air_date_year" in params:
                    safe_log(
                        f"[tmdb] No results with year '{year}', retrying without year", "INFO")

                    params.pop("year", None)
                    params.pop("first_air_date_year", None)

                    fallback_response = request_agent.smart_request(
                        url, params=params, verify=False)
                    if fallback_response.status_code == codes.ok:
                        fallback_data = fallback_response.json()
                        if fallback_data and fallback_data.get('results'):
                            return self.downloadData2(
                                fallback_data, dwn_poster,
                                title_safe=local_title_safe, srch=srch, search_year=""
                            )

                safe_log("No results found on TMDB", "WARNING")
                return False, "No results"

        except HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                return False, "No results found on TMDb"
            safe_log("TMDb HTTP error: " + str(e), "ERROR")
            return False, "HTTP error during TMDb search"
        except Exception as e:
            safe_log("TMDb search error: " + str(e), "ERROR")
            return False, "Unexpected error during TMDb search"
        finally:
            try:
                self.title_safe = old_title_safe
                self.search_year = old_search_year
            except Exception:
                pass

    def downloadData2(self, data, dwn_poster, title_safe="", srch="multi", search_year=""):
        if not data.get('results'):
            return False, "No results"

        if isinstance(data, bytes):
            data = data.decode("utf-8", errors="ignore")
        data_json = data if isinstance(data, dict) else json_loads(data)

        old_title_safe = getattr(self, "title_safe", None)
        old_search_year = getattr(self, "search_year", None)
        self.title_safe = title_safe or ""
        self.search_year = search_year or ""

        try:
            results = data_json.get('results', [])
            best, best_score = self._select_best_tmdb_result(
                results, title_safe, srch, search_year
            )

            if not best or best_score < 0:
                safe_log(
                    "No valid TMDB result after ranking (Score too low or negative)", "WARNING")
                return False, "No valid result"

            title = best.get('name', best.get('title', ''))
            poster_path = best.get('poster_path')

            # --- Fetch user's configured poster size ---
            p_size = cfg.download_poster_size.value

            poster = f"http://image.tmdb.org/t/p/{p_size}{poster_path}"
            if not poster.strip():
                poster = f"http://image.tmdb.org/t/p/original{poster_path}"

            try:
                # --- NEW: Added poster_size to the log output ---
                safe_log("[tmdb] selected result | title='{}' | media_type='{}' | score='{}' | poster_path='{}' | poster_size='{}'".format(
                    str(title or ""), str(best.get('media_type', '') or ""), str(best_score), str(poster_path or ""), str(p_size)), "INFO")
            except Exception:
                pass

            if poster.strip():
                success = self.savePoster(poster, dwn_poster)
                if success and exists(dwn_poster):
                    return True, f"[SUCCESS] Poster match: {title}"

            return False, "[SKIP] No valid Result"

        finally:
            self.title_safe = old_title_safe
            self.search_year = old_search_year

    def search_tvdb(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()
        thetvdb_api_key = api_key

        if not thetvdb_api_key:
            return False, "No API key"

        try:
            if not exists(dwn_poster):
                return (False, "[ERROR] File not created")

            series_nb = -1
            chkType, fd = self.checkType(
                title, shortdesc, fulldesc, original_title)
            if not year:
                year = self._extract_year(fd)

            url_tvdbg = "https://thetvdb.com/api/GetSeries.php"
            # --- FIRST REQUEST ---
            resp = request_agent.smart_request(
                url_tvdbg, params={"seriesname": self.title_safe})
            url_read = resp.text

            series_id = findall(r"<seriesid>(.*?)</seriesid>", url_read)
            series_name = findall(r"<SeriesName>(.*?)</SeriesName>", url_read)
            series_year = findall(
                r"<FirstAired>(19\d{2}|20\d{2})-\d{2}-\d{2}</FirstAired>", url_read)

            i = 0
            for iseries_year in series_year:
                if year == '':
                    series_nb = 0
                    break
                elif year == iseries_year:
                    series_nb = i
                    break
                i += 1

            poster = None
            if series_nb >= 0 and len(series_id) > series_nb and series_id[series_nb]:
                if series_name and len(series_name) > series_nb:
                    series_name_clean = series_name[series_nb]
                else:
                    series_name_clean = ""

                if self.PMATCH(self.title_safe, series_name_clean):
                    url_tvdb = f"https://thetvdb.com/api/{thetvdb_api_key}/series/{series_id[series_nb]}/{lng if 'lng' in globals() and lng else 'en'}"

                    url_read = request_agent.smart_request(url_tvdb).text
                    poster = findall(r"<poster>(.*?)</poster>", url_read)
                    if poster and poster[0]:
                        url_poster = f"https://artworks.thetvdb.com/banners/{poster[0]}"
                        self.savePoster(url_poster, dwn_poster)
                        if exists(dwn_poster):
                            return True, f"[SUCCESS : tvdb] {self.title_safe}"

            return False, f"[SKIP : tvdb] {self.title_safe} (Not found)"

        except Exception as e:
            safe_log(f"tvdb search error: {e!s}", "ERROR")
            return False, f"[ERROR : tvdb] {self.title_safe} ({e!s})"

    def search_fanart(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()
        fanart_api_key = api_key
        if not fanart_api_key:
            return False, "No API key"
        if not exists(dwn_poster):
            return (False, "[ERROR] File not created")

        chkType, fd = self.checkType(
            title, shortdesc, fulldesc, original_title)
        tvmaze_id = "-"

        try:
            url_maze = "http://api.tvmaze.com/singlesearch/shows"
            resp = request_agent.smart_request(
                url_maze, params={"q": self.title_safe})
            resp.raise_for_status()
            mj = resp.json()
            tvmaze_id = mj.get("externals", {}).get("thetvdb", "-")
        except RequestException as err:
            safe_log("TVMaze error: " + str(err), "WARNING")

        try:
            url_fanart = f"https://webservice.fanart.tv/v3/tv/{tvmaze_id}?api_key={fanart_api_key}"
            resp = request_agent.smart_request(url_fanart, verify=False)
            resp.raise_for_status()
            fjs = resp.json()
            url = ""

            if fjs.get("tvposter"):
                url = fjs["tvposter"][0]["url"]
            elif fjs.get("movieposter"):
                url = fjs["movieposter"][0]["url"]

            if url:
                self.savePoster(url, dwn_poster)
                if exists(dwn_poster):
                    return True, f"[SUCCESS poster: fanart] {self.title_safe}"
            return False, f"[SKIP : fanart] {self.title_safe} (Not found)"

        except Exception as e:
            safe_log(f"fanart search error: {e!s}", "ERROR")
            return False, f"[ERROR : fanart] {e!s}"

    def search_omdb(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()
        omdb_api_key = api_key

        if not exists(dwn_poster):
            return (False, "File not created")

        chkType, fd = self.checkType(
            title, shortdesc, fulldesc, original_title)
        if not year:
            year = self._extract_year(fd)
        try:
            params = {"t": self.title_safe, "apikey": omdb_api_key,
                      "plot": "short", "r": "json"}
            if year:
                params["y"] = year

            response = request_agent.smart_request(
                "https://www.omdbapi.com/", params=params, verify=False)
            data = response.json()

            if data.get("Response") == "False" and year:
                del params["y"]
                response = request_agent.smart_request(
                    "https://www.omdbapi.com/", params=params, verify=False)
                data = response.json()

            url_poster = data.get("Poster", "")
            if data.get("Response") == "True" and url_poster and url_poster != "N/A":
                self.savePoster(url_poster, dwn_poster)
                if exists(dwn_poster):
                    return True, f"[SUCCESS url_poster: omdb] {self.title_safe}"

            return False, f"[SKIP : omdb] {self.title_safe} (No valid poster)"

        except Exception as e:
            safe_log("OMDb search error: " + str(e), "ERROR")
            return False, f"[ERROR : omdb] {e!s}"

    def search_imdb(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()
        if not exists(dwn_poster):
            return (False, "[ERROR] File not created")

        chkType, fd = self.checkType(
            title, shortdesc, fulldesc, original_title)
        if not year:
            year = self._extract_year(fd)
        aka_info = self._extract_aka(fd)
        try:
            search_url = "https://m.imdb.com/find"
            query_str = f"{self.title_safe} ({aka_info})" if aka_info and aka_info != self.title_safe else self.title_safe
            params = {"q": query_str}

            response = request_agent.smart_request(
                search_url, params=params, verify=False)
            response.raise_for_status()
            results = self._parse_imdb_results(response.text)

            if not results and aka_info:
                fallback_url = "https://m.imdb.com/find"
                response = request_agent.smart_request(
                    fallback_url, params={"q": self.title_safe}, verify=False)
                response.raise_for_status()
                results = self._parse_imdb_results(response.text)

            match = self._find_best_match(
                results, year, self.title_safe, aka_info)
            if not match or "imdb_id" not in match:
                return (False, f"[SKIP] No IMDb match for {self.title_safe}")

            url_poster = match['poster_url']
            if url_poster and url_poster[0]:
                self.savePoster(url_poster, dwn_poster)
                if exists(dwn_poster):
                    return (True, f"[SUCCESS] IMDb poster match: {match['title']} ({match['year']})")

            return (False, f"[SKIP] Download failed for {self.title_safe}")

        except Exception as e:
            safe_log(f"IMDb poster processing error: {e!s}", "ERROR")
            return (False, f"[ERROR] IMDb search: {e!s}")

    def _parse_imdb_results(self, html_content):
        pattern = compile(
            r'<a href="/title/(tt\d+)/".*?<img src="(.*?)".*?<span class="h3">\n(.*?)\n</span>.*?\((\d+)\)(\s\(.*?\))?(.*?)</a>', DOTALL)
        return [{"imdb_id": match[0], "url_poster": match[1], "title": match[2], "year": match[3], "aka": self._parse_aka_title(match[5])} for match in pattern.findall(html_content)]

    def search_programmetv_google(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()
        if not exists(dwn_poster):
            return (False, "[ERROR] File not created")
        try:
            chkType, fd = self.checkType(
                title, shortdesc, fulldesc, original_title)
            if chkType.startswith("movie"):
                return False, "[SKIP : programmetv] Skip movie title"

            query = f'site:programme-tv.net "{self.title_safe}"'
            if channel and self.title_safe.find(channel.split()[0]) < 0:
                query += f' "{channel}"'

            url_ptv = "https://www.google.com/search"
            ff = request_agent.smart_request(url_ptv, params={
                                             "q": query, "tbm": "isch", "tbs": "ift:jpg,isz:m"}, cookies={'CONSENT': 'YES+'}).text

            plst = findall(
                r'\],\["https://www.programme-tv.net(.*?)",\d+,\d+]', ff)
            for posterlst in plst:
                url_poster = f"https://www.programme-tv.net{posterlst}"
                url_poster = sub(r"\\u003d", "=", url_poster)
                url_poster_size = findall(
                    r'([\d]+)x([\d]+).*?([\w\.-]+).jpg', url_poster)
                if url_poster_size and url_poster_size[0]:
                    get_title = url_poster_size[0][2].replace('-', '')
                    if self.title_safe == get_title:
                        w_tar = int(
                            float(url_poster_size[0][0]) / (float(url_poster_size[0][1]) / 278.0))
                        url_poster = sub(
                            r'/\d+x\d+/', f"/{w_tar}x278/", url_poster)
                        self.savePoster(url_poster, dwn_poster)
                        if exists(dwn_poster):
                            return True, "[SUCCESS url_poster: ptv] Found"
            return False, "[SKIP : programmetv] Not found"
        except Exception as e:
            return False, f"[ERROR : programmetv] {e!s}"

    def search_molotov_google(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()
        if not exists(dwn_poster):
            return (False, "[ERROR] File not created")
        try:
            chkType, fd = self.checkType(
                title, shortdesc, fulldesc, original_title)
            if chkType.startswith("movie"):
                return False, "[SKIP : molotov] Skip movie title"

            pchannel = channel.replace(' ', '') if channel else ''
            query = f'site:molotov.tv "{self.title_safe}"'
            if channel and self.title_safe.find(channel.split()[0]) < 0:
                query += f' "{channel}"'

            url_mgoo = "https://www.google.com/search"
            ff = request_agent.smart_request(
                url_mgoo, params={"q": query, "tbm": "isch"}, cookies={'CONSENT': 'YES+'}).text

            plst = findall(r'https://www.molotov.tv/(.*?)"(?:.*?)?"(.*?)"', ff)
            molotov_table = [0, 0, None, None, 0]

            for pl in plst:
                get_name = pl[1]
                get_title_match = findall(
                    r'(.*?)[ ]+en[ ]+streaming', get_name)
                get_title = get_title_match[0] if get_title_match else ""
                get_channel = self.extract_channel(get_name)
                partialtitle = self.PMATCH(self.title_safe, get_title)
                partialchannel = self.PMATCH(pchannel, get_channel or '')

                if partialtitle > molotov_table[0]:
                    molotov_table = [partialtitle, partialchannel, get_name,
                                     f"https://www.molotov.tv/{pl[0]}", len(molotov_table)]
                if partialtitle == 100 and partialchannel == 100:
                    break

            if molotov_table[0]:
                return self.handle_poster_result(molotov_table, dwn_poster, "molotov")
            else:
                return self.handle_fallback(ff, pchannel, self.title_safe, dwn_poster)

        except Exception as e:
            return False, f"[ERROR : molotov] {e!s}"

    def extract_channel(self, get_name):
        get_channel = findall(r'(?:streaming|replay)?[ ]+sur[ ]+(.*?)[ ]+molotov.tv',
                              get_name) or findall(r'regarder[ ]+(.*?)[ ]+en', get_name)
        return get_channel[0].replace(' ', '') if get_channel else None

    def handle_poster_result(self, molotov_table, dwn_poster, platform):
        ffm = request_agent.smart_request(molotov_table[3]).text
        pltt = findall(
            r'"https://fusion.molotov.tv/(.*?)/jpg" alt="(.*?)"', ffm)
        if len(pltt) > 0:
            url_poster = f"https://fusion.molotov.tv/{pltt[0][0]}/jpg"
            self.savePoster(url_poster, dwn_poster)
            if exists(dwn_poster):
                return True, f"[SUCCESS {platform}] Found poster"
        return False, f"[SKIP : {platform}] No suitable poster found."

    def handle_fallback(self, ff, pchannel, title_safe, dwn_poster):
        plst = findall(
            r'\],\["https://(.*?)",\d+,\d+].*?"https://.*?","(.*?)"', ff)
        if plst:
            for pl in plst:
                if pl[1].startswith("Regarder"):
                    url_poster = f"https://{pl[0]}"
                    self.savePoster(url_poster, dwn_poster)
                    if exists(dwn_poster):
                        return True, "[SUCCESS fallback] Found"
        return False, "[SKIP : fallback] Not found."

    def search_google(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        self.title_safe = title.replace("+", " ").strip()

        if not exists(dwn_poster):
            return (False, "[ERROR] File not created")

        try:
            chkType, fd = self.checkType(
                title, shortdesc, fulldesc, original_title)
            if not year:
                year = self._extract_year(fd)

            query = f'"{self.title_safe}"'
            if channel and self.title_safe.find(channel) < 0:
                query += f' "{channel}"'
            if chkType.startswith("movie"):
                query += f' {chkType[6:]}'
            if year:
                query += f' {year}'

            url_google = "https://www.google.com/search"
            ff = request_agent.smart_request(url_google, params={
                                             "q": query, "tbm": "isch", "tbs": "sbd:0"}, cookies={'CONSENT': 'YES+'}).text

            posterlst = findall(r'\],\["https://(.*?)",\d+,\d+]', ff)
            if not posterlst:
                ff = request_agent.smart_request(url_google, params={"q": self.title_safe, "tbm": "isch", "tbs": "ift:jpg,isz:m"}, cookies={
                    'CONSENT': 'YES+'}).text
                posterlst = findall(r'\],\["https://(.*?)",\d+,\d+]', ff)

            for pl in posterlst:
                url_poster = f"https://{pl}"
                url_poster = sub(r"\\u003d", "=", url_poster)
                self.savePoster(url_poster, dwn_poster)
                if exists(dwn_poster):
                    return True, "[SUCCESS google] Found"

            return False, "[SKIP : google] Not found"

        except Exception as e:
            return False, f"[ERROR : google] {e!s}"

    def search_elcinema(self, dwn_poster, title, shortdesc, fulldesc, year=None, channel=None, api_key=None, original_title=""):
        return False, "[SKIP] No valid result"

    def savePoster(self, url, filepath):
        if not url:
            return False

        # Ensure filepath matches the .jpg extension used by atomic_download
        filepath = splitext(filepath)[0] + '.jpg'

        lock = threading.Lock()
        with lock:
            if exists(filepath):
                if request_agent.validate_image(filepath) and getsize(filepath) > 1024:
                    return True
                try:
                    remove(filepath)
                except BaseException:
                    pass

            for attempt in range(3):
                try:
                    success, msg = request_agent.atomic_download(url, filepath)

                    if success and request_agent.validate_image(filepath):
                        safe_log(f"Successfully saved: {url}", "DEBUG")
                        return True
                    else:
                        if exists(filepath):
                            remove(filepath)
                        raise ValueError(f"Download failed or corrupted: {msg}")

                except Exception as e:
                    safe_log(f"Poster download failed attempt {attempt + 1}: {e!s}", "WARNING")
                    sleep(2 * (attempt + 1))
            return False

    def resizePoster(self, dwn_poster):
        try:
            img = Image.open(dwn_poster)
            width, height = img.size
            ratio = float(width) // float(height)
            new_height = int(isz.split(",")[1])
            new_width = int(ratio * new_height)
            try:
                rimg = img.resize((new_width, new_height), Image.LANCZOS)
            except BaseException:
                rimg = img.resize((new_width, new_height), Image.ANTIALIAS)
            img.close()
            rimg.save(dwn_poster)
            rimg.close()
        except Exception:
            pass

    def verifyPoster(self, dwn_poster):
        try:
            img = Image.open(dwn_poster)
            img.verify()
            if img.format != "JPEG":
                remove(dwn_poster)
                return False
        except Exception:
            try:
                remove(dwn_poster)
            except BaseException:
                pass
            return False
        return True

    def _extract_aka(self, description):
        try:
            return next((a for a in findall(r"\((.*?)\)", description) if not a.isdigit()), None)
        except Exception:
            return None

    def _parse_aka_title(self, raw_text):
        match = findall(r'aka <i>"(.*?)"</i>', raw_text)
        return match[0] if match else ""

    def _find_best_match(self, results, target_year, original_title, aka):
        best_match = None
        highest_score = 0
        for idx, result in enumerate(results):
            score = self._calculate_match_score(
                result, target_year, original_title, aka)
            if score > highest_score:
                highest_score = score
                best_match = {'url_poster': self._format_url_poster(
                    result['url_poster']), 'title': result['title'], 'year': result['year'], 'index': idx}
        return best_match if highest_score > 50 else None

    def _calculate_match_score(self, result, target_year, original_title, aka):
        score = 0
        result_title = result.get("title", "").lower()
        result_year = result.get("year")
        clean_title = sub(r"\b\d{4}\b", "", original_title.lower()).strip()
        if clean_title in result_title:
            score += 50
        if aka and aka.lower() in result_title:
            score += 30
        if target_year and result_year:
            if str(result_year) == str(target_year):
                score += 20
            elif abs(int(result_year) - int(target_year)) <= 1:
                score += 10
        return score

    def _format_url_poster(self, url):
        if not url:
            return ""
        url = url.replace("\\/", "/")
        if url.startswith("//"):
            return "https:" + url
        return url

    def UNAC(self, string):
        string = normalize('NFD', string)
        string = sub(r"u0026", "&", string)
        string = sub(r"u003d", "=", string)
        string = sub(r'[\u0300-\u036f]', '', string)
        string = sub(r"[,!?\.\"]", ' ', string)
        return sub(r'\s+', ' ', string).strip()

    def PMATCH(self, textA, textB):
        if not textB or textB == '' or not textA or textA == '':
            return 0
        if textA == textB or textA.replace(" ", "") == textB.replace(" ", ""):
            return 100
        lId = len(textA.replace(" ", "")) if len(textA) > len(
            textB) else len(textB.replace(" ", ""))
        textA = textA.split()
        cId = sum(len(id) for id in textA if id in textB)
        return 100 * cId // lId
