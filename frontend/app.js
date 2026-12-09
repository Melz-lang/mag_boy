const API = "http://127.0.0.1:8000";

const plantInput =
    document.getElementById("plantInput");

const yearInput =
    document.getElementById("yearInput");

const suggestions =
    document.getElementById("suggestions");

const results =
    document.getElementById("results");

const loading =
    document.getElementById("loading");

const statistics =
    document.getElementById("statistics");


/* =====================================================
   SCROLL
===================================================== */

function scrollToSearch() {

    document
        .getElementById("search")
        .scrollIntoView({
            behavior: "smooth"
        });

}


/* =====================================================
   AUTOCOMPLETE
===================================================== */

let suggestionTimer;


plantInput.addEventListener(
    "input",
    function () {

        const value =
            this.value.trim();

        clearTimeout(
            suggestionTimer
        );


        if (!value) {

            suggestions.innerHTML = "";

            return;

        }


        suggestionTimer =
            setTimeout(
                async () => {

                    try {

                        const response =
                            await fetch(
                                `${API}/api/suggestions?q=${encodeURIComponent(value)}`
                            );


                        if (!response.ok)
                            return;


                        const data =
                            await response.json();


                        showSuggestions(
                            data.suggestions || []
                        );

                    }

                    catch (error) {

                        console.error(
                            "Suggestion error:",
                            error
                        );

                    }

                },

                200
            );

    }
);


/* =====================================================
   DISPLAY SUGGESTIONS
===================================================== */

function showSuggestions(
    items
) {

    suggestions.innerHTML = "";


    items.forEach(
        plant => {

            const div =
                document.createElement(
                    "div"
                );


            div.className =
                "suggestion";


            div.textContent =
                plant;


            div.addEventListener(
                "click",
                () => {

                    plantInput.value =
                        plant;

                    suggestions.innerHTML =
                        "";

                }
            );


            suggestions.appendChild(
                div
            );

        }
    );

}


/* =====================================================
   CLOSE SUGGESTIONS
===================================================== */

document.addEventListener(
    "click",
    event => {

        if (
            !event.target.closest(
                ".autocomplete-wrapper"
            )
        ) {

            suggestions.innerHTML =
                "";

        }

    }
);


/* =====================================================
   SEARCH
===================================================== */

async function searchPapers() {

    const plant =
        plantInput.value.trim();

    const year =
        yearInput.value.trim();


    loading.classList.remove(
        "hidden"
    );

    results.innerHTML = "";

    statistics.classList.add(
        "hidden"
    );


    let url =
        `${API}/api/search?`;


    const params =
        new URLSearchParams();


    if (plant) {

        params.append(
            "plant",
            plant
        );

    }


    if (year) {

        params.append(
            "year_from",
            year
        );

    }


    url += params.toString();


    try {

        const response =
            await fetch(url);


        if (!response.ok) {

            throw new Error(
                `Server error: ${response.status}`
            );

        }


        const data =
            await response.json();


        displayStatistics(
            data
        );


        displayResults(
            data.results || []
        );

    }

    catch (error) {

        console.error(
            error
        );


        results.innerHTML = `

            <div class="paper">

                <div class="paper-title">
                    Something went wrong
                </div>

                <p class="paper-abstract">
                    ${escapeHTML(error.message)}
                </p>

            </div>

        `;

    }

    finally {

        loading.classList.add(
            "hidden"
        );

    }

}


/* =====================================================
   ENTER KEY
===================================================== */

plantInput.addEventListener(
    "keydown",
    event => {

        if (
            event.key === "Enter"
        ) {

            searchPapers();

        }

    }
);


yearInput.addEventListener(
    "keydown",
    event => {

        if (
            event.key === "Enter"
        ) {

            searchPapers();

        }

    }
);


/* =====================================================
   STATISTICS
===================================================== */

function displayStatistics(
    data
) {

    const stats =
        data.statistics || {};


    statistics.innerHTML = `

        <div class="stat">

            <div class="stat-number">
                ${stats.total || 0}
            </div>

            <div class="stat-label">
                Papers found
            </div>

        </div>


        <div class="stat">

            <div class="stat-number">
                ${stats.natural || 0}
            </div>

            <div class="stat-label">
                Plant mediated
            </div>

        </div>


        <div class="stat">

            <div class="stat-number">
                ${stats.green || 0}
            </div>

            <div class="stat-label">
                Green synthesis
            </div>

        </div>


        <div class="stat">

            <div class="stat-number">
                ${stats.morphology_detected || 0}
            </div>

            <div class="stat-label">
                Morphology detected
            </div>

        </div>


        <div class="stat">

            <div class="stat-number">
                ${stats.particle_size_detected || 0}
            </div>

            <div class="stat-label">
                Size detected
            </div>

        </div>

    `;


    statistics.classList.remove(
        "hidden"
    );

}


/* =====================================================
   RESULTS
===================================================== */

function displayResults(
    papers
) {

    if (!papers.length) {

        results.innerHTML = `

            <div class="paper">

                <div class="paper-title">
                    No papers found
                </div>

                <p class="paper-abstract">
                    Try another plant name or leave
                    the year empty.
                </p>

            </div>

        `;

        return;

    }


    results.innerHTML =
        papers.map(
            createPaperCard
        ).join("");

}


/* =====================================================
   PAPER CARD
===================================================== */

function createPaperCard(
    paper,
    index
) {

    const title =
        escapeHTML(
            paper.title ||
            "Untitled paper"
        );


    const authors =
        escapeHTML(
            (paper.authors || [])
                .slice(0, 5)
                .join(", ")
        );


    const journal =
        escapeHTML(
            paper.journal ||
            "Journal not available"
        );


    const abstract =
        escapeHTML(
            paper.abstract ||
            "Abstract not available."
        );


    const synthesis =
        escapeHTML(
            paper.synthesis_type ||
            "Unknown"
        );


    const plant =
        escapeHTML(
            paper.plant_source ||
            "Not detected"
        );


    const morphology =
        escapeHTML(
            (paper.morphology || [])
                .join(", ")
                ||
                "Not detected"
        );


    const size =
        escapeHTML(
            paper.particle_size ||
            "Not detected"
        );


    const year =
        paper.year ||
        "Year unavailable";


    return `

        <article class="paper">

            <div class="paper-title">

                ${title}

            </div>


            <div class="paper-meta">

                ${year}
                ·
                ${journal}
                ${authors
                    ? ` · ${authors}`
                    : ""
                }

            </div>


            <div class="tags">

                <span class="tag green">

                    🌱 ${synthesis}

                </span>


                <span class="tag">

                    🌿 Plant:
                    ${plant}

                </span>


                <span class="tag purple">

                    🔬 ${morphology}

                </span>


                <span class="tag">

                    📏 ${size}

                </span>

            </div>


            <p class="paper-abstract">

                ${truncate(
                    abstract,
                    600
                )}

            </p>


            <div class="paper-actions">

                ${
                    paper.url

                    ?

                    `
                    <a
                        class="paper-link"
                        href="${escapeAttribute(paper.url)}"
                        target="_blank"
                        rel="noopener"
                    >
                        View paper →
                    </a>
                    `

                    :

                    ""
                }


                ${
                    paper.doi

                    ?

                    `
                    <a
                        class="paper-link"
                        href="https://doi.org/${encodeURIComponent(paper.doi)}"
                        target="_blank"
                        rel="noopener"
                    >
                        DOI
                    </a>
                    `

                    :

                    ""
                }

            </div>

        </article>

    `;

}


/* =====================================================
   HELPERS
===================================================== */

function truncate(
    text,
    length
) {

    if (
        text.length <= length
    ) {

        return text;

    }


    return (
        text.substring(
            0,
            length
        ) + "..."
    );

}


function escapeHTML(
    value
) {

    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");

}


function escapeAttribute(
    value
) {

    return escapeHTML(
        value
    );

}