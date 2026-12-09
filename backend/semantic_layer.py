import json
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:7b"

DATABASE = "magboy_semantic.db"


# ============================================================
# DATABASE / CACHE
# ============================================================

def init_database():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS semantic_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id TEXT UNIQUE,
            title TEXT,
            result TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


init_database()


def get_cached_result(paper_id):

    conn = sqlite3.connect(DATABASE)

    row = conn.execute(
        """
        SELECT result
        FROM semantic_results
        WHERE paper_id = ?
        """,
        (paper_id,)
    ).fetchone()

    conn.close()

    if row:
        try:
            return json.loads(row[0])
        except:
            return None

    return None


def save_result(paper_id, title, result):

    conn = sqlite3.connect(DATABASE)

    conn.execute(
        """
        INSERT OR REPLACE INTO semantic_results
        (paper_id, title, result)
        VALUES (?, ?, ?)
        """,
        (
            paper_id,
            title,
            json.dumps(result, ensure_ascii=False)
        )
    )

    conn.commit()
    conn.close()


# ============================================================
# CLEAN AI JSON
# ============================================================

def clean_json(text):

    text = text.strip()

    # Remove markdown code fences
    text = re.sub(
        r"```json\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"```\s*",
        "",
        text
    )

    # Find JSON object
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("No JSON object found")

    text = text[start:end + 1]

    return json.loads(text)


# ============================================================
# AI ANALYSIS
# ============================================================

def analyze_paper(
    title,
    abstract,
    paper_id=None
):

    if not abstract:

        return {
            "status": "no_abstract",
            "analysis": None
        }


    # --------------------------------------------------------
    # CACHE
    # --------------------------------------------------------

    if paper_id:

        cached = get_cached_result(paper_id)

        if cached:

            return {
                "status": "cached",
                "analysis": cached
            }


    # --------------------------------------------------------
    # PROMPT
    # --------------------------------------------------------

    prompt = f"""
You are MagBoy, a scientific literature analysis assistant.

Your task is to analyze a scientific paper about
MAGNESIUM OXIDE (MgO) NANOPARTICLES.

TITLE:
{title}

ABSTRACT:
{abstract}

Return ONLY valid JSON.

Use EXACTLY this structure:

{{
  "is_mgo_nanoparticle_paper": true,
  "is_review_article": false,

  "synthesis_type": "plant-mediated | green | biological | chemical | other | unknown",

  "synthesis_method": null,

  "plant_source": null,

  "plant_part": [],

  "morphology": [],

  "particle_size": [],

  "evidence": [],

  "confidence": 0
}}

IMPORTANT RULES:

1. Only use information explicitly supported by the title or abstract.

2. NEVER invent information.

3. If a plant was used to synthesize MgO nanoparticles,
   identify the scientific plant name.

4. Recognize indirect descriptions of plant/green synthesis.

Examples include:

- plant extract mediated synthesis
- aqueous leaf extract
- fruit extract
- root extract
- bark extract
- herbal extract
- phytosynthesis
- biogenic synthesis
- bio-assisted synthesis
- eco-friendly plant synthesis
- plant metabolites acting as reducing/capping agents

5. If plant-mediated synthesis is identified,
   set:

"synthesis_type": "plant-mediated"

6. Extract the actual synthesis method when possible.

For example:

"aqueous leaf extract"

"co-precipitation"

"sol-gel"

"hydrothermal"

"combustion"

7. Identify the plant part:

leaf
root
fruit
seed
bark
flower
stem
whole plant

8. Extract morphology:

spherical
rod
flower-like
cubic
irregular
hexagonal
etc.

9. Extract particle size.

Preserve the actual numerical range.

10. Evidence MUST contain short phrases copied from the
abstract that support the extracted information.

11. If the paper is a review article,
set:

"is_review_article": true

12. If this is not actually an MgO nanoparticle paper,
set:

"is_mgo_nanoparticle_paper": false

13. Confidence must be an integer between 0 and 100.

14. Do not use markdown.

15. Return JSON only.
"""


    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0
        }
    }


    # --------------------------------------------------------
    # CALL OLLAMA
    # --------------------------------------------------------

    try:

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        data = response.json()

        raw = data.get("response", "")

        result = clean_json(raw)


        # ----------------------------------------------------
        # NORMALIZE
        # ----------------------------------------------------

        result.setdefault(
            "is_mgo_nanoparticle_paper",
            False
        )

        result.setdefault(
            "is_review_article",
            False
        )

        result.setdefault(
            "synthesis_type",
            "unknown"
        )

        result.setdefault(
            "synthesis_method",
            None
        )

        result.setdefault(
            "plant_source",
            None
        )

        result.setdefault(
            "plant_part",
            []
        )

        result.setdefault(
            "morphology",
            []
        )

        result.setdefault(
            "particle_size",
            []
        )

        result.setdefault(
            "evidence",
            []
        )

        result.setdefault(
            "confidence",
            0
        )


        # Make sure confidence is numeric

        try:

            result["confidence"] = int(
                result["confidence"]
            )

        except:

            result["confidence"] = 0


        # Clamp confidence

        result["confidence"] = max(
            0,
            min(
                100,
                result["confidence"]
            )
        )


        # ----------------------------------------------------
        # SAVE CACHE
        # ----------------------------------------------------

        if paper_id:

            save_result(
                paper_id,
                title,
                result
            )


        return {
            "status": "success",
            "analysis": result
        }


    except requests.exceptions.ConnectionError:

        return {
            "status": "ollama_not_running",
            "analysis": None,
            "error": "Ollama is not running."
        }


    except requests.exceptions.Timeout:

        return {
            "status": "timeout",
            "analysis": None,
            "error": "Ollama request timed out."
        }


    except json.JSONDecodeError:

        return {
            "status": "invalid_json",
            "analysis": None,
            "error": "AI returned invalid JSON."
        }


    except Exception as e:

        return {
            "status": "error",
            "analysis": None,
            "error": str(e)
        }


# ============================================================
# MULTIPLE PAPER ANALYSIS
# ============================================================

def analyze_papers(
    papers,
    max_workers=2
):

    results = []

    total = len(papers)

    if total == 0:
        return results


    print(
        f"\n🧠 MagBoy semantic analysis"
    )

    print(
        f"📄 Papers received: {total}"
    )

    print(
        f"🤖 Model: {OLLAMA_MODEL}"
    )


    # --------------------------------------------------------
    # CHECK CACHE FIRST
    # --------------------------------------------------------

    uncached = []


    for paper in papers:

        paper_id = str(
            paper.get("id")
            or paper.get("doi")
            or paper.get("url")
            or paper.get("title")
        )


        cached = get_cached_result(
            paper_id
        )


        if cached:

            results.append({

                **paper,

                "semantic_analysis": cached,

                "from_cache": True

            })

        else:

            uncached.append(
                (
                    paper_id,
                    paper
                )
            )


    print(
        f"⚡ Cached: {len(results)}"
    )

    print(
        f"🔎 To analyze: {len(uncached)}"
    )


    # --------------------------------------------------------
    # ANALYZE NEW PAPERS
    # --------------------------------------------------------

    def process(item):

        paper_id, paper = item

        title = paper.get(
            "title",
            ""
        )

        abstract = paper.get(
            "abstract",
            ""
        )


        result = analyze_paper(
            title=title,
            abstract=abstract,
            paper_id=paper_id
        )


        return paper_id, paper, result


    # --------------------------------------------------------
    # SMALL PARALLELISM
    # --------------------------------------------------------

    with ThreadPoolExecutor(
        max_workers=max_workers
    ) as executor:

        futures = [

            executor.submit(
                process,
                item
            )

            for item in uncached

        ]


        completed = 0


        for future in as_completed(
            futures
        ):

            try:

                paper_id, paper, result = (
                    future.result()
                )


                analysis = result.get(
                    "analysis"
                )


                results.append({

                    **paper,

                    "semantic_analysis": analysis,

                    "from_cache": False

                })


                completed += 1


                print(
                    f"🧠 {completed}/{len(uncached)} analyzed"
                )


            except Exception as e:

                print(
                    f"❌ Analysis error: {e}"
                )


    return results


# ============================================================
# FILTER RESULTS
# ============================================================

def filter_relevant_papers(
    papers
):

    filtered = []


    for paper in papers:

        analysis = paper.get(
            "semantic_analysis"
        )


        if not analysis:
            continue


        if not analysis.get(
            "is_mgo_nanoparticle_paper",
            False
        ):
            continue


        if analysis.get(
            "is_review_article",
            False
        ):
            continue


        filtered.append(
            paper
        )


    return filtered


# ============================================================
# PLANT-ONLY RESULTS
# ============================================================

def filter_plant_synthesis(
    papers
):

    results = []


    for paper in papers:

        analysis = paper.get(
            "semantic_analysis"
        )


        if not analysis:
            continue


        if not analysis.get(
            "is_mgo_nanoparticle_paper",
            False
        ):
            continue


        if analysis.get(
            "is_review_article",
            False
        ):
            continue


        plant = analysis.get(
            "plant_source"
        )


        if not plant:
            continue


        results.append(
            paper
        )


    return results