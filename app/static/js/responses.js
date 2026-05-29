document.addEventListener("DOMContentLoaded", async() => {
    const evaluateBtn = document.getElementById("evaluateBtn");
    const saveBtn = document.getElementById("saveBtn");
    const resultsSection = document.getElementById("results");
    const cardsWrapper = resultsSection.querySelector(".cards-wrapper");
    const vacancySelect = document.getElementById("vacancySelect");
    const applyBtn = document.getElementById("applyFilters");
    const resetBtn = document.getElementById("resetFilters");

    let allResumes = [];
    let filteredResumes = [];

    initFilterControls();

    if (applyBtn) {
        applyBtn.addEventListener("click", applyFilters);
    }

    if (resetBtn) {
        resetBtn.addEventListener("click", resetFilters);
    }

    function initFilterControls() {
        document.querySelectorAll(".sort-toggle").forEach((btn) => {
            btn.addEventListener("click", () => setSortDirection(btn.dataset.value));
        });

        document.querySelectorAll(".score-chip").forEach((btn) => {
            btn.addEventListener("click", () => {
                const active = btn.classList.toggle("active");
                btn.setAttribute("aria-pressed", String(active));
            });
        });
    }

    function getSortDirection() {
        return document.querySelector(".sort-toggle.active")?.dataset.value || "desc";
    }

    function setSortDirection(value) {
        document.querySelectorAll(".sort-toggle").forEach((btn) => {
            const isActive = btn.dataset.value === value;
            btn.classList.toggle("active", isActive);
            btn.setAttribute("aria-pressed", String(isActive));
        });
    }

    function getSelectedScores() {
        return Array.from(document.querySelectorAll(".score-chip.active"))
            .map((btn) => parseInt(btn.dataset.value, 10));
    }

    function clearScoreChips() {
        document.querySelectorAll(".score-chip").forEach((btn) => {
            btn.classList.remove("active");
            btn.setAttribute("aria-pressed", "false");
        });
    }

    try {
        const resp = await fetch("/api/responses/vacancies")
        if (!resp.ok) throw new Error("Ошибка загрузки вакансий");

        const vacancies = await resp.json();
        vacancySelect.innerHTML = vacancies.map(v =>
            `<option value="${v.vacancy_id}">${v.vacancy_name}</option>`
        ).join("");
    } catch (err) {
        console.error("Не удалось загрузить вакансии:", err);
        vacancySelect.innerHTML = `<option disabled>Ошибка загрузки</option>`;
    }

    function showNotification(message, isError = false) {
        const notif = document.getElementById("notification");
        notif.textContent = message;
        notif.className = "notification show" + (isError ? " error" : "");

        setTimeout(() => {
            notif.classList.remove("show");
        }, 3000);
    }

    function applyFilters() {
        const selectedScores = getSelectedScores();

        let filtered = allResumes;
        if (selectedScores.length > 0) {
            filtered = allResumes.filter((resume) => {
                const score = resume.score ?? 0;
                return selectedScores.includes(Math.floor(score));
            });
        }

        const sortDirection = getSortDirection();
        filtered.sort((a, b) => {
            const scoreA = a.score ?? 0;
            const scoreB = b.score ?? 0;
            return sortDirection === "desc" ? scoreB - scoreA : scoreA - scoreB;
        });

        filteredResumes = filtered;
        renderResumes(filteredResumes);
    }

    function resetFilters() {
        setSortDirection("desc");
        clearScoreChips();

        filteredResumes = [...allResumes].sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
        renderResumes(filteredResumes);
    }

    evaluateBtn.addEventListener("click", async () => {
        const vacancyId = vacancySelect.value;
        const vacancyName = vacancySelect.options[vacancySelect.selectedIndex].text;
        const jobDescription = document.querySelector("textarea")?.value || "";

        if (!vacancyId) {
            showNotification("Выберите номер вакансии!");
            return;
        }

        resultsSection.style.display = "block";
        cardsWrapper.innerHTML = "<p>Загрузка...</p>";

        try {
            const response = await fetch("/api/responses/rate-responses", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    vacancy_id: vacancyId,
                    name: vacancyName,
                    description: jobDescription
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            allResumes = await response.json();

            if (!Array.isArray(allResumes) || allResumes.length === 0) {
                if (allResumes.length === 0) {
                    cardsWrapper.innerHTML = "<p>Кандидаты не найдены</p>";
                    return;
                }
                
                showNotification("Используются тестовые данные (бэкенд недоступен)", true);
            }

            renderResumes(allResumes);
            
        } catch (err) {
            console.error("Ошибка загрузки:", err);
            cardsWrapper.innerHTML = "<p>Ошибка при получении данных</p>";
            showNotification("Не удалось загрузить данные", true);
        }
    });



    saveBtn.addEventListener("click", async () => {
        if (!allResumes.length) {
            showNotification("Нет данных для сохранения!", true);
            return;
        }

        const vacancyId = vacancySelect.value
        const vacancyName = vacancySelect.options[vacancySelect.selectedIndex].text;
        const jobDescription = document.querySelector("textarea")?.value || "";

        const payload = {
            specialization: vacancyName,
            vacancy_id: vacancyId,
            keywords: "",
            job_description: jobDescription,
            resumes: allResumes,
            source: "responses"
        };

        try {
            const response = await fetch("/api/save/save_results", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok) {
                showNotification("Результаты сохранены в базу!");
            } else {
                showNotification("Ошибка при сохранении: " + (data.error || "Неизвестная ошибка"), true);
            }
        } catch (err) {
            console.error("Ошибка запроса:", err);
            showNotification("Не удалось сохранить результаты", true);
        }
    });

    function renderResumes(resumes) {
        cardsWrapper.innerHTML = resumes.map(resume => {
            const salary = resume.salary?.amount ? `${resume.salary.amount} ${resume.salary.currency}` : "Не указана";
            const score = resume.score ?? "—";
            const comment = resume.comment ?? "";

            let expSummary = "Нет опыта";
            let expDetails = "";
            if (Array.isArray(resume.experience) && resume.experience.length > 0) {
                expSummary = `${resume.experience.length} мест работы`;

                expDetails = `
                    <ul>
                        ${resume.experience.map(exp => `
                            <li>
                                <strong>${exp.position || "Не указана должность"}</strong> в <em>${exp.company || "Компания не указана"}</em> 
                                (${exp.start || "?"} – ${exp.end || "по н.в."})
                                <br>
                                Отрасль: ${exp.industry?.name || "—"}, Локация: ${exp.area?.name || "—"}
                            </li>
                        `).join("")}
                    </ul>
                `;
            }

            let eduSummary = resume.education?.level?.name || "Не указано";
            let eduDetails = "";
            if (resume.education?.primary?.length) {
                eduDetails = `
                    <ul>
                        ${resume.education.primary.map(edu => `
                            <li>
                                ${edu.organization || "Учебное заведение"} — ${edu.result || ""} (${edu.year || "год не указан"})
                            </li>
                        `).join("")}
                    </ul>
                `;
            }

            return `
                <div class="candidate-card">
                    <div class="card-header">
                        <div>
                            <h3>${resume.name || "Имя скрыто"}</h3>
                            <p class="specialty">${resume.position || ""}</p>
                        </div>
                        <div class="score">${score} баллов</div>
                    </div>

                    <p class="location"><img src="./static/icons/location.svg" alt="Иконка местоположения"> ${resume.area || ""}</p>

                    <div class="toggle-block">
                        <p class="toggle-btn" onclick="toggleDetails(this)">
                            <img src="./static/icons/case.svg" alt="Иконка кейса"> ${expSummary}
                        </p>
                        <div class="toggle-content">${expDetails}</div>
                    </div>

                    <div class="toggle-block">
                        <p class="toggle-btn" onclick="toggleDetails(this)">
                            <img src="./static/icons/education.svg" alt="Иконка обучения"> ${eduSummary}
                        </p>
                        <div class="toggle-content">${eduDetails}</div>
                    </div>

                    <p class="salary"><img src="./static/icons/money-bag.svg" alt="Иконка зарплаты"> ${salary}</p>

                    <hr>
                    <div class="comment">
                        <h3>Комментарий модели</h3>
                        <p>${comment}</p>
                    </div>               
                    <div class="card-footer">
                        <a href="${resume.resume_url || "#"}" target="_blank" class="btn btn-outline">Просмотреть профиль</a>
                        <button class="btn btn-green" onclick="hireCandidate(${resume.id})">Нанять кандидата</button>
                    </div>
                </div>
            `;
        }).join("");

        const resultsCount = document.createElement("p");
        resultsCount.className = "results-count";
        resultsCount.textContent = `Показано: ${resumes.length} из ${allResumes.length} кандидатов`;
        resultsCount.style.margin = "20px 0";
        resultsCount.style.textAlign = "center";
        resultsCount.style.fontWeight = "bold";

        cardsWrapper.appendChild(resultsCount);
    }

    window.toggleDetails = function (element) {
        const content = element.nextElementSibling;
        content.classList.toggle("active");
    }

});