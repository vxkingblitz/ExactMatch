document.addEventListener("DOMContentLoaded", function() {
    let chart = null;
    let currentCandidateId = null;
    let currentGoals = [];
    let currentWeek = 1;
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

    function formatDateRange(startDate, endDate) {
        const format = (iso) => {
            if (!iso) return "";
            const [year, month, day] = iso.split("-");
            return `${day}.${month}.${year}`;
        };
        const start = format(startDate);
        const end = format(endDate);
        if (start && end) return `${start} – ${end}`;
        return start || end || "";
    }

    function getWeekData(weekNumber) {
        return currentGoals.find((item) => item.week === weekNumber) || null;
    }

    function calcCardScore(stats, card) {
        const normalized = normalizeStats(stats);
        return card.calc(normalized) / card.divisor;
    }

    function calcFourWeekAverages() {
        if (!currentGoals.length) {
            return SUMMARY_CARDS.map((card) => ({
                key: card.key,
                title: card.title,
                value: 0,
            }));
        }
        const count = currentGoals.length;
        return SUMMARY_CARDS.map((card) => {
            const total = currentGoals.reduce(
                (sum, week) => sum + calcCardScore(week, card),
                0
            );
            return {
                key: card.key,
                title: card.title,
                value: total / count,
            };
        });
    }

    function calcCandidateStatus() {
        const averages = Object.fromEntries(
            calcFourWeekAverages().map((item) => [item.key, item.value])
        );
        const { overall, tasks, communication: comm } = averages;
        if (overall < 4) {
            return { text: "Отклонено", type: "rejected" };
        }
        if (overall > 7 && tasks > 8 && comm > 7.5) {
            return { text: "Кандидат", type: "candidate" };
        }
        return { text: "Возможный кандидат", type: "possible" };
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

    function renderCandidateStatus() {
        const container = document.getElementById("candidateStatus");
        if (!container) return;

        const status = calcCandidateStatus();
        const averages = calcFourWeekAverages();
        container.innerHTML = `
            <div class="candidate-status__header">
                <span class="candidate-status__label">Итоговый статус:</span>
                <span class="candidate-status__value candidate-status__value--${status.type}">${status.text}</span>
            </div>
            <div class="candidate-status__averages">
                ${averages.map((item) => `
                    <article class="candidate-status__avg-card">
                        <span class="candidate-status__avg-title">${item.title} (ср. за 4 нед.)</span>
                        <span class="candidate-status__avg-value">${formatSummaryScore(item.value)}</span>
                    </article>
                `).join("")}
            </div>
        `;
    }

    function updateStatsView(stats) {
        renderSummaryScores(stats);
        renderCandidateStatus();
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
                height: "200px",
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

    function syncCurrentWeekFromInputs() {
        const weekData = getWeekData(currentWeek);
        if (!weekData) return;

        document.querySelectorAll("#statsFields input[data-key]").forEach((input) => {
            weekData[input.dataset.key] = clampStat(parseInt(input.value, 10));
        });
    }

    function getStatsFromInputs() {
        const stats = {};
        document.querySelectorAll("#statsFields input[data-key]").forEach((input) => {
            stats[input.dataset.key] = clampStat(parseInt(input.value, 10));
        });
        return stats;
    }

    function renderWeekTabs() {
        const container = document.getElementById("statsWeeks");
        if (!container) return;

        container.innerHTML = currentGoals.map((week) => {
            const range = formatDateRange(week.StartDate, week.EndDate);
            const label = range
                ? `Неделя ${week.week} (${range})`
                : `Неделя ${week.week}`;
            const activeClass = week.week === currentWeek ? " stats-week-tab--active" : "";
            return `
                <button
                    type="button"
                    class="stats-week-tab${activeClass}"
                    data-week="${week.week}"
                >${label}</button>
            `;
        }).join("");

        container.querySelectorAll(".stats-week-tab").forEach((button) => {
            button.addEventListener("click", onWeekTabClick);
        });
    }

    function onWeekTabClick() {
        syncCurrentWeekFromInputs();
        currentWeek = parseInt(this.dataset.week, 10);
        renderWeekTabs();
        renderStatInputs(getWeekData(currentWeek));
        updateStatsView(getStatsFromInputs());
    }

    function renderStatInputs(weekData) {
        const container = document.getElementById("statsFields");
        const section = document.getElementById("statsSection");
        const stats = weekData || {};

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
        syncCurrentWeekFromInputs();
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

        syncCurrentWeekFromInputs();
        try {
            const res = await fetch(`/api/candidates/${currentCandidateId}/statistics/`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ goals: currentGoals }),
            });
            if (!res.ok) throw new Error("Ошибка сохранения статистики");
        } catch (e) {
            console.error(e);
        }
    }

    async function loadCandidateStats(candidateId) {
        const res = await fetch(`/api/candidates/${candidateId}/statistics/`);
        if (!res.ok) throw new Error("Ошибка получения статистики кандидата");
        const data = await res.json();
        currentCandidateId = candidateId;
        currentGoals = Array.isArray(data.goals) ? data.goals : [];
        currentWeek = currentGoals[0]?.week || 1;
        renderWeekTabs();
        renderStatInputs(getWeekData(currentWeek));
        updateStatsView(getStatsFromInputs());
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
                    currentGoals = [];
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
