from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .semantic_layer import (
    analyze_paper,
    analyze_papers,
    filter_relevant_papers,
    filter_plant_synthesis
)


import requests
import re
import json
import os
import hashlib
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed


# ============================================================
# MAGBOY
# MgO Nanoparticle Research Tool
# ============================================================

app = FastAPI(
    title="MagBoy",
    description="MgO nanoparticle research discovery engine",
    version="0.4.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# API CONFIGURATION
# ============================================================

OPENALEX_URL = "https://api.openalex.org/works"

CROSSREF_URL = "https://api.crossref.org/works"

CACHE_DIR = "cache"

CACHE_DURATION = 60 * 60 * 24 * 7

REQUEST_TIMEOUT = 20


os.makedirs(
    CACHE_DIR,
    exist_ok=True
)


# ============================================================
# PLANT SUGGESTIONS
# ============================================================

COMMON_PLANTS = [

    "Moringa oleifera",
    "Amaranthus",
    "Amaranthus spinosus",
    "Amaranthus viridis",
    "Amaranthus caudatus",
    "Amaranthus tricolor",
    "Azadirachta indica",
    "Aloe vera",
    "Ocimum sanctum",
    "Ocimum tenuiflorum",
    "Camellia sinensis",
    "Azadirachta indica",
    "Mentha piperita",
    "Mentha spicata",
    "Curcuma longa",
    "Zingiber officinale",
    "Allium cepa",
    "Allium sativum",
    "Citrus limon",
    "Citrus sinensis",
    "Punica granatum",
    "Psidium guajava",
    "Carica papaya",
    "Mangifera indica",
    "Musa paradisiaca",
    "Eucalyptus globulus",
    "Lawsonia inermis",
    "Hibiscus rosa-sinensis",
    "Nerium oleander",
    "Calotropis gigantea",
    "Calotropis procera",
    "Withania somnifera",
    "Syzygium aromaticum",
    "Trifolium pratense",
    "Brassica oleracea",
    "Brassica juncea",
    "Coriandrum sativum",
    "Azadirachta indica",
    "Terminalia chebula",
    "Terminalia arjuna",
    "Ficus religiosa",
    "Ficus benghalensis",
    "Tinospora cordifolia",
    "Catharanthus roseus",
    "Rosa indica",
    "Punica granatum",
    "Vitis vinifera",
    "Camellia sinensis",
    "Coffea arabica",
    "Theobroma cacao"

]


# ============================================================
# CACHE
# ============================================================

def cache_key(query):

    return hashlib.md5(
        query.encode("utf-8")
    ).hexdigest()


def get_cached(query):

    filename = os.path.join(
        CACHE_DIR,
        f"{cache_key(query)}.json"
    )

    if not os.path.exists(filename):
        return None

    try:

        modified = os.path.getmtime(
            filename
        )

        age = (
            datetime.now().timestamp()
            - modified
        )

        if age > CACHE_DURATION:
            return None

        with open(
            filename,
            "r",
            encoding="utf-8"
        ) as f:

            return json.load(f)

    except Exception:

        return None


def save_cache(
    query,
    data
):

    filename = os.path.join(
        CACHE_DIR,
        f"{cache_key(query)}.json"
    )

    try:

        with open(
            filename,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                data,
                f,
                ensure_ascii=False,
                indent=2
            )

    except Exception as error:

        print(
            "Cache error:",
            error
        )


# ============================================================
# TEXT HELPERS
# ============================================================

def clean_text(text):

    if not text:
        return ""

    text = re.sub(
        r"\s+",
        " ",
        str(text)
    )

    return text.strip()


def normalize_title(title):

    if not title:
        return ""

    title = title.lower()

    title = re.sub(
        r"[^a-z0-9\s]",
        " ",
        title
    )

    title = re.sub(
        r"\s+",
        " ",
        title
    )

    return title.strip()


def matches_requested_plant(
    title,
    abstract,
    requested_plant
):

    normalized_plant = normalize_title(
        requested_plant
    )

    if not normalized_plant:
        return True

    normalized_text = normalize_title(
        f"{title or ''} {abstract or ''}"
    )

    return (
        f" {normalized_plant} "
        in
        f" {normalized_text} "
    )


def normalize_doi(doi):

    if not doi:
        return ""

    doi = str(doi).lower().strip()

    for prefix in [
        "https://doi.org/",
        "http://doi.org/",
        "doi:"
    ]:

        doi = doi.replace(
            prefix,
            ""
        )

    return doi.strip()


# ============================================================
# OPENALEX ABSTRACT
# ============================================================

def reconstruct_openalex_abstract(
    inverted_index
):

    if not inverted_index:
        return ""

    try:

        words = []

        for word, positions in inverted_index.items():

            for position in positions:

                words.append(
                    (
                        position,
                        word
                    )
                )

        words.sort(
            key=lambda x: x[0]
        )

        return " ".join(
            word
            for _, word in words
        )

    except Exception:

        return ""


# ============================================================
# SEARCH QUERIES
# ============================================================

def build_search_queries(
    plant=""
):

    queries = []

    if not plant.strip():

        queries.extend([

            "magnesium oxide nanoparticles",

            "MgO nanoparticles",

            "MgO NPs",

            "magnesium oxide nanoparticle",

            "MgO nanoparticle",

            "magnesium oxide nanoparticles green synthesis",

            "MgO nanoparticles green synthesis",

            "MgO nanoparticles plant extract",

            "magnesium oxide nanoparticles biosynthesis",

            "magnesium oxide nanoparticles plant mediated",

            "MgO nanoparticles biological synthesis",

            "MgO nanoparticles phytosynthesis"

        ])


    if plant.strip():

        plant = plant.strip()

        queries.extend([

            plant,

            f'{plant} magnesium oxide nanoparticles',

            f'{plant} MgO nanoparticles',

            f'"{plant}" MgO nanoparticles',

            f'"{plant}" magnesium oxide nanoparticles',

            f'"{plant}" MgO NPs',

            f'"{plant}" green synthesis MgO',

            f'"{plant}" plant extract MgO',

            f'"{plant}" MgO synthesis',

            f'"{plant}" MgO nanoparticles synthesis'

        ])


    return list(
        dict.fromkeys(
            queries
        )
    )


# ============================================================
# REVIEW FILTER
# ============================================================

def is_review(
    title,
    abstract="",
    publication_types=None
):

    text = (
        f"{title} {abstract}"
    ).lower()


    review_terms = [

        "review",

        "systematic review",

        "literature review",

        "meta-analysis",

        "meta analysis",

        "bibliometric analysis",

        "review article",

        "mini review",

        "scoping review",

        "critical review"

    ]


    for term in review_terms:

        if term in text:

            return True


    if publication_types:

        for publication_type in publication_types:

            if str(
                publication_type
            ).lower() in {

                "review",

                "reviewarticle",

                "metaanalysis"

            }:

                return True


    return False


# ============================================================
# MgO FILTER
# ============================================================

def is_mgo_paper(
    title,
    abstract=""
):

    text = (
        f"{title} {abstract}"
    ).lower()


    patterns = [

        r"\bmgo\b",

        r"\bmg\s*o\b",

        r"magnesium oxide",

        r"magnesium-oxide",

        r"magnesium oxide nanoparticles",

        r"mgo nanoparticles",

        r"mgo nps"

    ]


    return any(

        re.search(
            pattern,
            text
        )

        for pattern in patterns

    )


# ============================================================
# SYNTHESIS CLASSIFICATION
# ============================================================

def classify_synthesis(
    title,
    abstract
):

    text = (
        f"{title} {abstract}"
    ).lower()


    natural_terms = [

        "plant extract",

        "plant-mediated",

        "plant mediated",

        "plant based",

        "plant-based",

        "leaf extract",

        "leaves extract",

        "root extract",

        "seed extract",

        "fruit extract",

        "flower extract",

        "bark extract",

        "herbal extract",

        "biogenic synthesis",

        "biosynthesis",

        "biological synthesis",

        "phytosynthesis",

        "phyto-mediated",

        "phyto mediated",

        "plant-assisted",

        "plant assisted"

    ]


    green_terms = [

        "green synthesis",

        "green-synthesized",

        "green synthesized",

        "eco-friendly synthesis",

        "eco friendly synthesis",

        "environmentally friendly synthesis"

    ]


    chemical_terms = [

        "chemical synthesis",

        "chemical precipitation",

        "sol-gel",

        "sol gel",

        "co-precipitation",

        "coprecipitation",

        "precipitation method",

        "hydrothermal",

        "solvothermal",

        "combustion synthesis"

    ]


    if any(
        term in text
        for term in natural_terms
    ):

        return "Natural / Plant-mediated"


    if any(
        term in text
        for term in green_terms
    ):

        return "Green"


    if any(
        term in text
        for term in chemical_terms
    ):

        return "Chemical"


    return "Unknown"


def is_green_synthesis(
    title,
    abstract
):

    text = (
        f"{title} {abstract}"
    ).lower()

    green_terms = [

        "green synthesis",

        "green-synthes",

        "green synthesized",

        "green route",

        "green method",

        "eco-friendly",

        "eco friendly",

        "environmentally friendly",

        "sustainable synthesis"

    ]

    return any(
        term in text
        for term in green_terms
    )


# ============================================================
# PLANT DETECTION
# ============================================================

def detect_plant_source(
    title,
    abstract
):

    text = (
        f"{title} {abstract}"
    )


    patterns = [

        r"using\s+([A-Z][A-Za-z]+"
        r"(?:\s+[a-z][A-Za-z-]+){1,3})"
        r"\s+(?:leaf|leaves|root|bark|seed|"
        r"seeds|fruit|flower|extract)",

        r"from\s+([A-Z][A-Za-z]+"
        r"(?:\s+[a-z][A-Za-z-]+){1,3})"
        r"\s+(?:extract|leaves|leaf|root|"
        r"bark|seed|seeds|fruit|flower)",

        r"([A-Z][a-z]+\s+[a-z-]+)"
        r"\s+(?:leaf extract|leaf|leaves|"
        r"plant extract|root extract|"
        r"seed extract|fruit extract|"
        r"flower extract)"

    ]


    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:

            candidate = (
                match.group(1)
                .strip()
            )


            if candidate.lower() not in {

                "magnesium oxide",

                "zinc oxide",

                "metal oxide"

            }:

                return candidate


    return None


# ============================================================
# PLANT PART
# ============================================================

def detect_plant_part(
    title,
    abstract
):

    text = (
        f"{title} {abstract}"
    ).lower()


    parts = [

        "leaf",

        "leaves",

        "root",

        "bark",

        "seed",

        "seeds",

        "fruit",

        "flower",

        "stem",

        "peel",

        "rhizome",

        "whole plant"

    ]


    found = []


    for part in parts:

        if re.search(
            rf"\b{re.escape(part)}\b",
            text
        ):

            found.append(
                part
            )


    return list(
        dict.fromkeys(found)
    )


# ============================================================
# MORPHOLOGY
# ============================================================

def detect_morphology(
    title,
    abstract
):

    text = (
        f"{title} {abstract}"
    ).lower()


    morphology_terms = {

        "spherical": [

            "spherical",
            "sphere-shaped",
            "sphere shaped"

        ],

        "rod": [

            "rod-shaped",
            "rod shaped",
            "nanorod"

        ],

        "cubic": [

            "cubic",
            "cube-shaped",
            "cube shaped"

        ],

        "hexagonal": [

            "hexagonal",
            "hexagon-shaped"

        ],

        "irregular": [

            "irregular-shaped",
            "irregular shaped",
            "irregular morphology"

        ],

        "flower-like": [

            "flower-like",
            "flower like"

        ],

        "sheet-like": [

            "sheet-like",
            "sheet like"

        ],

        "wire-like": [

            "wire-like",
            "wire like",
            "nanowire"

        ],

        "plate-like": [

            "plate-like",
            "plate like"

        ],

        "agglomerated": [

            "agglomerated",
            "agglomeration"

        ]

    }


    found = []


    for morphology, terms in morphology_terms.items():

        for term in terms:

            if term in text:

                found.append(
                    morphology
                )

                break


    return list(
        dict.fromkeys(
            found
        )
    )


# ============================================================
# PARTICLE SIZE
# ============================================================

def detect_particle_size(
    title,
    abstract
):

    text = (
        f"{title} {abstract}"
    )


    patterns = [

        r"\b\d+(?:\.\d+)?\s*"
        r"(?:nm|nanometers?|µm|μm|micrometers?)\b",

        r"\b\d+(?:\.\d+)?\s*"
        r"(?:[-–]|to)\s*"
        r"\d+(?:\.\d+)?\s*"
        r"(?:nm|nanometers?|µm|μm)\b"

    ]


    found = []


    for pattern in patterns:

        matches = re.findall(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        found.extend(
            matches
        )


    cleaned = []


    for item in found:

        item = re.sub(
            r"\s+",
            " ",
            item
        ).strip()


        if item not in cleaned:

            cleaned.append(
                item
            )


    return "; ".join(
        cleaned[:10]
    )


# ============================================================
# CONFIDENCE
# ============================================================

def calculate_confidence(
    paper
):

    score = 0


    text = (
        f"{paper.get('title', '')} "
        f"{paper.get('abstract', '')}"
    ).lower()


    if (
        "mgo" in text
        or
        "magnesium oxide" in text
    ):

        score += 20


    if paper.get(
        "synthesis_type"
    ) != "Unknown":

        score += 20


    if paper.get(
        "plant_source"
    ):

        score += 20


    if paper.get(
        "morphology"
    ):

        score += 20


    if paper.get(
        "particle_size"
    ):

        score += 20


    return min(
        score,
        100
    )


# ============================================================
# OPENALEX SEARCH
# ============================================================

def search_openalex(
    query,
    year_from=None,
    max_pages=2
):

    cache_query = (
        f"openalex::{query}::{year_from}"
    )


    cached = get_cached(
        cache_query
    )


    if cached is not None:

        return cached


    papers = []

    cursor = "*"


    for _ in range(
        max_pages
    ):

        params = {

            "search":
                query,

            "per-page":
                100,

            "cursor":
                cursor

        }


        # Year filter only when provided

        if year_from:

            params["filter"] = (

                f"from_publication_date:"
                f"{year_from}-01-01,"

                f"to_publication_date:"
                f"{datetime.now().year}-12-31"

            )


        try:

            response = requests.get(

                OPENALEX_URL,

                params=params,

                timeout=REQUEST_TIMEOUT

            )


            response.raise_for_status()

            data = response.json()


        except Exception as error:

            print(
                "OpenAlex error:",
                error
            )

            break


        for item in data.get(
            "results",
            []
        ):

            title = (
                item.get(
                    "title"
                )
                or ""
            )


            abstract = (
                reconstruct_openalex_abstract(
                    item.get(
                        "abstract_inverted_index"
                    )
                )
            )


            if is_review(
                title,
                abstract
            ):

                continue


            if not is_mgo_paper(
                title,
                abstract
            ):

                continue


            authors = []


            for author_data in item.get(
                "authorships",
                []
            ):

                author = (
                    author_data.get(
                        "author"
                    )
                    or {}
                )


                name = author.get(
                    "display_name"
                )


                if name:

                    authors.append(
                        name
                    )


            primary_location = (
                item.get(
                    "primary_location"
                )
                or {}
            )


            source = (
                primary_location.get(
                    "source"
                )
                or {}
            )


            locations = (
                item.get(
                    "locations"
                )
                or []
            )


            open_access_url = None


            for location in locations:

                if not location:
                    continue


                if location.get(
                    "pdf_url"
                ):

                    open_access_url = (
                        location[
                            "pdf_url"
                        ]
                    )

                    break


                if location.get(
                    "landing_page_url"
                ):

                    open_access_url = (
                        location[
                            "landing_page_url"
                        ]
                    )


            papers.append({

                "title":
                    title,

                "year":
                    item.get(
                        "publication_year"
                    ),

                "authors":
                    authors,

                "journal":
                    source.get(
                        "display_name"
                    ),

                "doi":
                    item.get(
                        "doi"
                    ),

                "url":
                    primary_location.get(
                        "landing_page_url"
                    ),

                "open_access_url":
                    open_access_url,

                "abstract":
                    abstract,

                "source":
                    "OpenAlex"

            })


        cursor = (
            data.get(
                "meta",
                {}
            ).get(
                "next_cursor"
            )
        )


        if not cursor:

            break


    save_cache(
        cache_query,
        papers
    )


    return papers


# ============================================================
# CROSSREF SEARCH
# ============================================================

def search_crossref(
    query,
    year_from=None,
    max_pages=2
):

    cache_query = (
        f"crossref::{query}::{year_from}"
    )


    cached = get_cached(
        cache_query
    )


    if cached is not None:

        return cached


    papers = []


    for page in range(
        max_pages
    ):

        params = {

            "query":
                query,

            "rows":
                100,

            "offset":
                page * 100,

            "select":
                (
                    "DOI,title,author,"
                    "published,"
                    "published-print,"
                    "published-online,"
                    "container-title,"
                    "abstract,"
                    "URL,"
                    "type"
                )

        }


        if year_from:

            params["filter"] = (

                f"from-pub-date:"
                f"{year_from}-01-01"

            )


        headers = {

            "User-Agent":
                "MagBoy Research Tool "
                "(mailto:research@example.com)"

        }


        try:

            response = requests.get(

                CROSSREF_URL,

                params=params,

                headers=headers,

                timeout=REQUEST_TIMEOUT

            )


            response.raise_for_status()

            data = response.json()


        except Exception as error:

            print(
                "Crossref error:",
                error
            )

            break


        items = (
            data.get(
                "message",
                {}
            ).get(
                "items",
                []
            )
        )


        if not items:

            break


        for item in items:

            title_list = (
                item.get(
                    "title"
                )
                or []
            )


            title = (

                title_list[0]

                if title_list

                else ""

            )


            abstract = clean_text(

                item.get(
                    "abstract",
                    ""
                )

            )


            # Crossref abstracts can contain
            # JATS/XML markup.

            abstract = re.sub(
                r"<[^>]+>",
                " ",
                abstract
            )


            abstract = clean_text(
                abstract
            )


            if is_review(
                title,
                abstract
            ):

                continue


            if not is_mgo_paper(
                title,
                abstract
            ):

                continue


            authors = []


            for author in (
                item.get(
                    "author"
                )
                or []
            ):

                given = (
                    author.get(
                        "given"
                    )
                    or ""
                )


                family = (
                    author.get(
                        "family"
                    )
                    or ""
                )


                name = clean_text(

                    f"{given} {family}"

                )


                if name:

                    authors.append(
                        name
                    )


            container = (
                item.get(
                    "container-title"
                )
                or []
            )


            journal = (

                container[0]

                if container

                else ""

            )


            year = None


            published = (
                item.get(
                    "published"
                )
                or {}
            )


            date_parts = (
                published.get(
                    "date-parts"
                )
                or []
            )


            if date_parts:

                if date_parts[0]:

                    year = (
                        date_parts[0][0]
                    )


            papers.append({

                "title":
                    title,

                "year":
                    year,

                "authors":
                    authors,

                "journal":
                    journal,

                "doi":
                    item.get(
                        "DOI"
                    ),

                "url":
                    item.get(
                        "URL"
                    ),

                "open_access_url":
                    None,

                "abstract":
                    abstract,

                "source":
                    "Crossref"

            })


    save_cache(
        cache_query,
        papers
    )


    return papers


# ============================================================
# PARALLEL SEARCH
# ============================================================

def parallel_search(
    search_function,
    queries,
    year_from,
    pages
):

    all_results = []


    with ThreadPoolExecutor(
        max_workers=6
    ) as executor:

        futures = [

            executor.submit(

                search_function,

                query,

                year_from,

                pages

            )

            for query in queries

        ]


        for future in as_completed(
            futures
        ):

            try:

                results = future.result()

                all_results.extend(
                    results
                )

            except Exception as error:

                print(
                    "Parallel search error:",
                    error
                )


    return all_results


# ============================================================
# DEDUPLICATION
# ============================================================

def deduplicate(
    papers
):

    unique = {}


    for paper in papers:

        doi = normalize_doi(
            paper.get(
                "doi"
            )
        )


        title = normalize_title(
            paper.get(
                "title"
            )
        )


        if doi:

            key = (
                f"doi:{doi}"
            )

        else:

            key = (
                f"title:{title}"
            )


        if not key:

            continue


        if key not in unique:

            unique[key] = paper

            continue


        existing = unique[key]


        # Merge sources

        sources = []


        for source in [

            existing.get(
                "source"
            ),

            paper.get(
                "source"
            )

        ]:

            if source:

                for item in source.split(
                    ","
                ):

                    item = item.strip()


                    if (
                        item
                        and item not in sources
                    ):

                        sources.append(
                            item
                        )


        existing[
            "source"
        ] = ", ".join(
            sources
        )


        # Fill missing metadata

        for field in [

            "abstract",

            "doi",

            "url",

            "open_access_url",

            "journal",

            "year"

        ]:

            if not existing.get(
                field
            ) and paper.get(
                field
            ):

                existing[field] = (
                    paper[field]
                )


    return list(
        unique.values()
    )


# ============================================================
# ENRICHMENT
# ============================================================

def enrich_paper(
    paper,
    requested_plant=""
):

    title = (
        paper.get(
            "title"
        )
        or ""
    )


    abstract = (
        paper.get(
            "abstract"
        )
        or ""
    )


    synthesis = (
        classify_synthesis(
            title,
            abstract
        )
    )


    plant_source = (
        detect_plant_source(
            title,
            abstract
        )
    )


    plant_parts = (
        detect_plant_part(
            title,
            abstract
        )
    )


    morphology = (
        detect_morphology(
            title,
            abstract
        )
    )


    particle_size = (
        detect_particle_size(
            title,
            abstract
        )
    )


    plant_match = False


    if requested_plant:

        plant_match = matches_requested_plant(
            title,
            abstract,
            requested_plant
        )


    paper.update({

        "synthesis_type":
            synthesis,

        "plant_source":
            (
                requested_plant
                if plant_match
                else plant_source
            ),

        "plant_parts":
            plant_parts,

        "morphology":
            morphology,

        "particle_size":
            particle_size,

        "plant_search_match":
            plant_match

    })


    paper[
        "confidence"
    ] = calculate_confidence(
        paper
    )


    return paper


# ============================================================
# STATISTICS
# ============================================================

def calculate_statistics(
    papers
):

    return {

        "total":
            len(papers),

        "natural":
            sum(

                p.get(
                    "synthesis_type"
                )
                ==
                "Natural / Plant-mediated"

                for p in papers

            ),

        "green":
            sum(

                is_green_synthesis(
                    p.get("title", ""),
                    p.get("abstract", "")
                )

                for p in papers

            ),

        "chemical":
            sum(

                p.get(
                    "synthesis_type"
                )
                ==
                "Chemical"

                for p in papers

            ),

        "unknown":
            sum(

                p.get(
                    "synthesis_type"
                )
                ==
                "Unknown"

                for p in papers

            ),

        "plants_detected":
            sum(

                bool(
                    p.get(
                        "plant_source"
                    )
                )

                for p in papers

            ),

        "morphology_detected":
            sum(

                bool(
                    p.get(
                        "morphology"
                    )
                )

                for p in papers

            ),

        "particle_size_detected":
            sum(

                bool(
                    p.get(
                        "particle_size"
                    )
                )

                for p in papers

            )

    }


# ============================================================
# AUTOCOMPLETE API
# ============================================================

@app.get(
    "/api/suggestions"
)
def suggestions(
    q: str = ""
):

    q = q.strip().lower()


    if not q:

        return {
            "suggestions": []
        }


    matches = [

        plant

        for plant in COMMON_PLANTS

        if q in plant.lower()

    ]


    return {

        "suggestions":
            matches[:10]

    }


# ============================================================
# HEALTH
# ============================================================

@app.get(
    "/api/health"
)
def health():

    return {

        "status":
            "MagBoy is running",

        "version":
            "0.4.0",

        "sources": [

            "OpenAlex",

            "Crossref"

        ]

    }


# ============================================================
# MAIN SEARCH
# ============================================================

@app.get(
    "/api/search"
)
def search(

    plant: str = "",

    query: str = (
        "magnesium oxide nanoparticles"
    ),

    year_from: int | None = Query(
        default=None,
        ge=1900,
        le=2100
    ),

    pages: int = Query(
        default=2,
        ge=1,
        le=5
    )

):

    start_time = (
        datetime.now()
    )


    print(
        "\n=============================="
    )

    print(
        "        MAGBOY SEARCH"
    )

    print(
        "=============================="
    )


    print(
        "Plant:",
        plant or "ALL"
    )


    print(
        "Year:",
        year_from or "ALL YEARS"
    )


    # ========================================================
    # BUILD QUERIES
    # ========================================================

    queries = build_search_queries(
        plant
    )


    if query.strip() and not plant.strip():

        queries.insert(
            0,
            query.strip()
        )


    queries = list(
        dict.fromkeys(
            queries
        )
    )


    # ========================================================
    # PARALLEL OPENALEX
    # ========================================================

    openalex_results = (
        parallel_search(

            search_openalex,

            queries,

            year_from,

            pages

        )
    )


    # ========================================================
    # PARALLEL CROSSREF
    # ========================================================

    crossref_results = (
        parallel_search(

            search_crossref,

            queries,

            year_from,

            pages

        )
    )


    # ========================================================
    # COMBINE
    # ========================================================

    combined = (

        openalex_results

        +

        crossref_results

    )


    print(
        "Raw results:",
        len(combined)
    )


    # ========================================================
    # DEDUPLICATE
    # ========================================================

    papers = deduplicate(
        combined
    )


    print(
        "Unique papers:",
        len(papers)
    )


    # ========================================================
    # ENRICH
    # ========================================================

    enriched = []


    for paper in papers:

        enriched.append(

            enrich_paper(

                paper,

                plant

            )

        )

    if plant.strip():

        enriched = [
            paper
            for paper in enriched
            if paper.get("plant_search_match")
        ]


    # ========================================================
    # SORT
    # ========================================================

    enriched.sort(

        key=lambda p: (

            p.get(
                "year"
            )
            or 0,

            p.get(
                "confidence"
            )
            or 0

        ),

        reverse=True

    )


    # ========================================================
    # STATISTICS
    # ========================================================

    statistics = (
        calculate_statistics(
            enriched
        )
    )


    elapsed = (

        datetime.now()
        - start_time

    ).total_seconds()


    # ========================================================
    # RESPONSE
    # ========================================================

    return {

        "status":
            "success",

        "version":
            "0.4.0",

        "plant":
            plant,

        "year_from":
            year_from,

        "year_mode":
            (
                "all years"
                if year_from is None
                else
                f"{year_from}-present"
            ),

        "queries_used":
            queries,

        "retrieval_time_seconds":
            round(
                elapsed,
                2
            ),

        "sources": {

            "OpenAlex":
                len(openalex_results),

            "Crossref":
                len(crossref_results)

        },

        "statistics":
            statistics,

        "total":
            len(enriched),

        "results":
            enriched

    }

# ============================================================
# RUN
# ============================================================

@app.post("/api/analyze")
def analyze_single_paper(
    title: str,
    abstract: str
):

    return analyze_paper(
        title,
        abstract
    )
@app.post("/api/analyze-bulk")
def analyze_bulk(
    papers: list
):

    if not papers:

        return {
            "status": "error",
            "message": "No papers supplied."
        }


    # Limit to 100 for MVP

    papers = papers[:100]


    analyzed = analyze_papers(
        papers,
        max_workers=2
    )


    relevant = filter_relevant_papers(
        analyzed
    )


    plant_results = filter_plant_synthesis(
        relevant
    )


    return {

        "status": "success",

        "total_received": len(papers),

        "total_analyzed": len(analyzed),

        "relevant_mgo_papers": len(
            relevant
        ),

        "plant_synthesis_papers": len(
            plant_results
        ),

        "papers": relevant

    }


FRONTEND_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend"
)

app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)


if __name__ == "__main__":

    import uvicorn

    uvicorn.run(

        app,

        host="127.0.0.1",

        port=8000

    )