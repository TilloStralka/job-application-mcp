"""Resolve employer names to public Wikidata and Wikipedia records."""

import os
import re
from urllib.parse import urlencode, urlsplit

import httpx

from .http import fetch_public_page
from .models import CompanyDiscovery

_WIKIDATA = "https://www.wikidata.org/w/api.php"
_ORGANIZATION_TYPES = {"Q43229", "Q783794", "Q167037", "Q4830453", "Q891723"}
_ORGANIZATION_WORDS = re.compile(
    r"company|corporation|business|enterprise|organization|organisation|"
    r"unternehmen|unternehmen|gesellschaft|gmbh|netzbetreiber|system operator|"
    r"utility|bank|group|konzern|agentur|institution|provider",
    re.I,
)


def _name_key(name: str) -> str:
    name = re.split(r"\s+[–—|]\s+|\s+-\s+", name, maxsplit=1)[0]
    name = re.sub(
        r"\b(gmbh|ag|inc\.?|ltd\.?|llc|se|plc|corp\.?)\s*$", "", name,
        flags=re.I,
    )
    return " ".join(re.findall(r"\w+", name.casefold()))


def _api(endpoint: str, **params: str) -> dict:
    user_agent = os.environ.get(
        "WIKIMEDIA_USER_AGENT",
        "job-application-mcp/0.1 (https://github.com/TilloStralka/job-application-mcp)",
    )
    response = fetch_public_page(
        endpoint + "?" + urlencode({**params, "format": "json"}), user_agent=user_agent
    )
    data = response.json()
    if not isinstance(data, dict) or "error" in data:
        raise ValueError("Die Wikimedia-Schnittstelle lieferte keine gültigen Daten.")
    return data


def _values(entity: dict, prop: str) -> list:
    values = []
    for statement in entity.get("claims", {}).get(prop, []):
        if statement.get("rank") == "deprecated" or "P582" in statement.get("qualifiers", {}):
            continue
        value = statement.get("mainsnak", {}).get("datavalue", {}).get("value")
        if value is not None:
            values.append(value)
    return values


def _matches(entity: dict, name: str) -> bool:
    labels = [v.get("value", "") for v in entity.get("labels", {}).values()]
    labels.extend(
        item.get("value", "")
        for aliases in entity.get("aliases", {}).values()
        for item in aliases
    )
    if not any(_name_key(label) == _name_key(name) for label in labels):
        return False
    types = {v.get("id") for v in _values(entity, "P31") if isinstance(v, dict)}
    descriptions = " ".join(v.get("value", "") for v in entity.get("descriptions", {}).values())
    return bool(types & _ORGANIZATION_TYPES or _ORGANIZATION_WORDS.search(descriptions))


def discover_company(name: str) -> CompanyDiscovery:
    """Resolve only a unique matching organization and follow its linked article."""
    search_name = re.split(r"\s+[–—|]\s+|\s+-\s+", name, maxsplit=1)[0]
    warnings: list[str] = []
    try:
        search = _api(
            _WIKIDATA, action="wbsearchentities", search=search_name,
            language="de", uselang="de", limit="8", type="item",
        ).get("search", [])
        if not search:
            search = _api(
                _WIKIDATA, action="wbsearchentities", search=search_name,
                language="en", uselang="en", limit="8", type="item",
            ).get("search", [])
        ids = [item["id"] for item in search if re.fullmatch(r"Q\d+", item.get("id", ""))]
        if not ids:
            return CompanyDiscovery(warnings=("Kein passender Wikidata-Eintrag gefunden.",))
        entities = _api(
            _WIKIDATA, action="wbgetentities", ids="|".join(ids),
            props="labels|aliases|descriptions|claims|sitelinks",
            languages="de|en", sitefilter="dewiki|enwiki",
        ).get("entities", {})
        matches = [(key, entity) for key, entity in entities.items() if _matches(entity, name)]
        if len(matches) != 1:
            return CompanyDiscovery(warnings=(
                "Wikidata-Zuordnung fehlt oder ist mehrdeutig. Firmenwebsite manuell prüfen.",
            ))
        entity_id, entity = matches[0]
        website = next((
            value for value in _values(entity, "P856")
            if isinstance(value, str) and urlsplit(value).scheme in {"http", "https"}
            and urlsplit(value).hostname
        ), None)
        links = entity.get("sitelinks", {})
        wiki = links.get("dewiki") or links.get("enwiki")
        wiki_url = None
        extract = None
        if wiki:
            language = "de" if links.get("dewiki") else "en"
            title = wiki.get("title")
            if title:
                try:
                    result = _api(
                        f"https://{language}.wikipedia.org/w/api.php",
                        action="query", prop="extracts|info", exintro="1",
                        explaintext="1", inprop="url", redirects="1", titles=title,
                    )
                    pages = result.get("query", {}).get("pages", {})
                    page = next(iter(pages.values()), {})
                    wiki_url = page.get("fullurl")
                    extract = (page.get("extract") or "")[:1500] or None
                except (ValueError, httpx.HTTPError, OSError):
                    warnings.append("Wikipedia-Artikel konnte nicht geladen werden.")
        return CompanyDiscovery(
            entity_url=f"https://www.wikidata.org/wiki/{entity_id}",
            website=website, wikipedia_url=wiki_url, wikipedia_extract=extract,
            warnings=tuple(warnings),
        )
    except (ValueError, httpx.HTTPError, OSError) as error:
        return CompanyDiscovery(warnings=(f"Wikidata-Recherche fehlgeschlagen: {error}",))
