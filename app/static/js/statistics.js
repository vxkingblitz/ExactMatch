document.addEventListener("DOMContentLoaded", function() {
    let chart = null;
    let currentCandidateId = null;
    let saveTimer = null;

    const STAT_FIELDS = [
        { key: "lateness", label: "Опоздания" },
        { key: "deadline_misses", label: "Просроченные дедлайны" },
        { key: "work_quality", label: "Качество работы" },
        { key: "task_speed", label: "Скорость выполнения задач" },
        { key: "communication", label: "Коммуникация и обратная связь" },
        { key: "adaptability", label: "Адаптивность к обратной связи" },
    ];

    function clampStat(value) {
        const num = Number.isFinite(value) ? value : 0;
        return Math.min(10, Math.max(0, Math.round(num)));
    }

    function statsToArray(stats) {
        return STAT_FIELDS.map((field) => clampStat(stats[field.key]));
    }

    const SUMMARY_CARDS = [
        {
            key: "overall",
            title: "Общая оценка",
            divisor: 6,
            calc: (s) =>
                (10 - s.lateness) + (10 - s.deadline_misses) + s.work_quality +
                s.task_speed + s.communication + s.adaptability,
        },
        {
            key: "violations",
            title: "Нарушения",
            divisor: 2,
            calc: (s) => s.lateness + s.deadline_misses,
        },
        {
            key: "tasks",
            title: "Выполнение задач",
            divisor: 2,
            calc: (s) => s.work_quality + s.task_speed,
        },
        {
            key: "communication",
            title: "Коммуникативность и адаптивность",
            divisor: 2,
            calc: (s) => s.communication + s.adaptability,
        },
    ];

    function normalizeStats(stats) {
        return {
            lateness: clampStat(stats.lateness),
            deadline_misses: clampStat(stats.deadline_misses),
            work_quality: clampStat(stats.work_quality),
            task_speed: clampStat(stats.task_speed),
            communication: clampStat(stats.communication),
            adaptability: clampStat(stats.adaptability),
        };
    }

    function formatSummaryScore(value) {
        return (Math.round(value * 100) / 100).toFixed(2);
    }

    function renderSummaryScores(stats) {
        const container = document.getElementById("statsSummary");
        if (!container) return;

        const normalized = normalizeStats(stats);
        container.innerHTML = SUMMARY_CARDS.map((card) => {
            const value = card.calc(normalized) / card.divisor;
            return `
                <article class="stats-summary-card">
                    <span class="stats-summary-card__title">${card.title}</span>
                    <span class="stats-summary-card__value">${formatSummaryScore(value)}</span>
                </article>
            `;
        }).join("");
    }

    function updateStatsView(stats) {
        renderSummaryScores(stats);
        renderCandidateChart(stats);
    }

    function renderCandidateChart(stats) {
        const chartContainer = document.getElementById("chart");
        const dataArray = statsToArray(stats);

        const options = {
            series: [{ data: dataArray }],
            chart: {
                type: "radar",
                toolbar: { show: false },
                foreColor: "#232323",
                background: "#fff",
                fontFamily: "Montserrat, sans-serif",
            },
            stroke: {
                width: 3,
                colors: ["#00a651"],
                dashArray: 0,
            },
            fill: {
                opacity: 0.35,
                colors: ["#00a651"],
                type: "solid",
            },
            markers: {
                size: 5,
                colors: ["#fff"],
                strokeColors: "#00a651",
                strokeWidth: 3,
                hover: { size: 7 },
            },
            dataLabels: {
                style: {
                    fontSize: "16px",
                    fontFamily: "Montserrat, sans-serif",
                    colors: ["#232323"],
                    fontWeight: 500,
                },
                background: {
                    enabled: true,
                    borderRadius: 6,
                    borderWidth: 2,
                    borderColor: "#00a651",
                },
            },
            yaxis: {
                stepSize: 1,
                show: false,
                min: 0,
                max: 10,
            },
            xaxis: {
                categories: STAT_FIELDS.map((field) => field.label),
                labels: {
                    show: true,
                    style: {
                        colors: Array(STAT_FIELDS.length).fill("#232323"),
                        fontSize: "14px",
                        fontFamily: "Montserrat, sans-serif",
                        fontWeight: 500,
                    },
                },
            },
            plotOptions: {
                radar: {
                    polygons: {
                        strokeColors: "#d4d8e1",
                        connectorColors: "#e9ecef",
                        fill: {
                            colors: ["#f9f9fb", "#fff"],
                        },
                    },
                },
            },
            grid: {
                show: true,
                borderColor: "#e9ecef",
                xaxis: { lines: { show: false } },
                yaxis: { lines: { show: false } },
            },
            legend: { show: false },
            tooltip: {
                theme: "light",
                style: {
                    fontSize: "14px",
                    fontFamily: "Montserrat, sans-serif",
                },
            },
        };

        if (chart) {
            chart.updateSeries([{ data: dataArray }]);
        } else {
            chart = new ApexCharts(chartContainer, options);
            chart.render();
        }
    }

    function getStatsFromInputs() {
        const stats = {};
        document.querySelectorAll("#statsFields input[data-key]").forEach((input) => {
            stats[input.dataset.key] = clampStat(parseInt(input.value, 10));
        });
        return stats;
    }

    function renderStatInputs(stats) {
        const container = document.getElementById("statsFields");
        const section = document.getElementById("statsSection");

        container.innerHTML = STAT_FIELDS.map((field) => `
            <label class="stat-field">
                <span class="stat-field__label">${field.label}</span>
                <input
                    type="number"
                    class="stat-field__input"
                    data-key="${field.key}"
                    min="0"
                    max="10"
                    step="1"
                    value="${clampStat(stats[field.key])}"
                >
            </label>
        `).join("");

        section.hidden = false;

        container.querySelectorAll(".stat-field__input").forEach((input) => {
            input.addEventListener("input", onStatInputChange);
        });
    }

    function onStatInputChange() {
        const clamped = clampStat(parseInt(this.value, 10));
        if (this.value !== "" && String(clamped) !== this.value) {
            this.value = clamped;
        }
        const stats = getStatsFromInputs();
        updateStatsView(stats);
        scheduleSaveStats();
    }

    function scheduleSaveStats() {
        if (!currentCandidateId) return;
        clearTimeout(saveTimer);
        saveTimer = setTimeout(saveStats, 400);
    }

    async function saveStats() {
        if (!currentCandidateId) return;

        const stats = getStatsFromInputs();
        try {
            const res = await fetch(`/api/candidates/${currentCandidateId}/statistics/`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(stats),
            });
            if (!res.ok) throw new Error("Ошибка сохранения статистики");
        } catch (e) {
            console.error(e);
        }
    }

    async function loadCandidateStats(candidateId) {
        const res = await fetch(`/api/candidates/${candidateId}/statistics/`);
        if (!res.ok) throw new Error("Ошибка получения статистики кандидата");
        const stats = await res.json();
        currentCandidateId = candidateId;
        renderStatInputs(stats);
        updateStatsView(stats);
    }

    async function loadCandidates() {
        try {
            const response = await fetch("/api/candidates/");
            const candidates = await response.json();
            const candidateSelect = document.getElementById("candidateSelect");

            candidateSelect.innerHTML = "";

            const placeholderOption = document.createElement("option");
            placeholderOption.textContent = "Выберите кандидата";
            placeholderOption.value = "";
            placeholderOption.disabled = true;
            placeholderOption.selected = true;
            candidateSelect.appendChild(placeholderOption);

            candidates.forEach(candidate => {
                const option = document.createElement("option");
                option.value = candidate.id;
                option.textContent = candidate.name;
                candidateSelect.appendChild(option);
            });

            candidateSelect.addEventListener("change", async function() {
                const candidateId = this.value;
                if (!candidateId) {
                    currentCandidateId = null;
                    document.getElementById("statsSection").hidden = true;
                    return;
                }

                try {
                    await loadCandidateStats(candidateId);
                } catch (e) {
                    console.error(e);
                }
            });
        } catch (err) {
            console.error("Ошибка загрузки кандидатов:", err);
        }
    }
    loadCandidates();
});