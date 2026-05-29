document.addEventListener("DOMContentLoaded", () => {
    const toggleBtn = document.getElementById("toggle-filters");
    const extraFilters = document.getElementById("extra-filters");
    const searchBtn = document.getElementById("searchBtn");
    const resultsSection = document.getElementById("llm-results");
    const cardsWrapper = resultsSection.querySelector(".cards-wrapper");
    const loadMoreBtn = document.getElementById("loadMoreBtn");
    const saveBtn = document.getElementById("saveBtn");
    const areaSelect = document.getElementById("area-select");
    const selectedAreasContainer = document.getElementById("selected-areas");
    const professionalRoleSelect = document.getElementById("professional-role-select");
    const selectedRolesContainer = document.getElementById("selected-roles");
    const addKeywordBtn = document.getElementById("addKeywordBtn");

    let currentPage = 0;
    let currentParams = null;
    let allResumes = [];
    let allProfessionalRoles = [];
    let itemsPerPage = 20;
    let selectedAreas = [];
    let selectedRoles = [];
    let selectedJobStatuses = [];
    let selectedEducationLevels = [];

    loadAreas();
    loadProfessionalRoles();

    initMultiSelects();

    function initMultiSelects() {
        const jobSearchStatusContainer = document.querySelector('.llm-field select[name="job_search_status"]').closest('.llm-field');
        const jobSearchStatusSelect = jobSearchStatusContainer.querySelector('select');

        const jobCheckboxContainer = document.createElement('div');
        jobCheckboxContainer.className = 'multi-select-container';

        Array.from(jobSearchStatusSelect.options).forEach(option => {
            if (option.value) {
                const checkboxWrapper = document.createElement('div');
                checkboxWrapper.className = 'checkbox-wrapper';

                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.id = `job_status_${option.value}`;
                checkbox.value = option.value;
                checkbox.dataset.name = option.textContent;

                const label = document.createElement('label');
                label.htmlFor = `job_status_${option.value}`;
                label.textContent = option.textContent;

                checkboxWrapper.appendChild(checkbox);
                checkboxWrapper.appendChild(label);
                jobCheckboxContainer.appendChild(checkboxWrapper);

                checkbox.addEventListener('change', function () {
                    if (this.checked) {
                        selectedJobStatuses.push({
                            value: this.value,
                            name: this.dataset.name
                        });
                    } else {
                        selectedJobStatuses = selectedJobStatuses.filter(status => status.value !== this.value);
                    }
                    
                });
            }
        });

        jobSearchStatusSelect.style.display = 'none';
        jobSearchStatusContainer.appendChild(jobCheckboxContainer);

        const educationContainer = document.querySelector('.llm-field select[name="education_levels"]').closest('.llm-field');
        const educationSelect = educationContainer.querySelector('select');

        const educationCheckboxContainer = document.createElement('div');
        educationCheckboxContainer.className = 'multi-select-container';

        Array.from(educationSelect.options).forEach(option => {
            if (option.value) {
                const checkboxWrapper = document.createElement('div');
                checkboxWrapper.className = 'checkbox-wrapper';

                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.id = `education_${option.value}`;
                checkbox.value = option.value;
                checkbox.dataset.name = option.textContent;

                const label = document.createElement('label');
                label.htmlFor = `education_${option.value}`;
                label.textContent = option.textContent;

                checkboxWrapper.appendChild(checkbox);
                checkboxWrapper.appendChild(label);
                educationCheckboxContainer.appendChild(checkboxWrapper);

                checkbox.addEventListener('change', function () {
                    if (this.checked) {
                        selectedEducationLevels.push({
                            value: this.value,
                            name: this.dataset.name
                        });
                    } else {
                        selectedEducationLevels = selectedEducationLevels.filter(edu => edu.value !== this.value);
                    }
                });
            }
        });

        educationSelect.style.display = 'none';
        educationContainer.appendChild(educationCheckboxContainer);
    }

    async function loadProfessionalRoles() {
        if (!professionalRoleSelect) return;

        try {
            const response = await fetch('/api/manual_search/professional-roles');

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const roles = await response.json();

            if (Array.isArray(roles)) {
                allProfessionalRoles = roles;
                populateProfessionalRoleSelect(roles);
            } else {
                console.error("Некорректный формат данных ролей");
                useFallbackRoles();
            }
        } catch (error) {
            console.error('Ошибка загрузки ролей:', error);
            useFallbackRoles();
        }
    }

    function populateProfessionalRoleSelect(roles) {
        if (!professionalRoleSelect) return;

        professionalRoleSelect.innerHTML = '<option value="">Выберите роль...</option>';

        const categories = {};
        roles.forEach(role => {
            if (!categories[role.category]) {
                categories[role.category] = [];
            }
            categories[role.category].push(role);
        });

        Object.keys(categories).sort().forEach(category => {
            const optgroup = document.createElement('optgroup');
            optgroup.label = category;

            categories[category].forEach(role => {
                const option = document.createElement('option');
                option.value = role.id;
                option.textContent = role.name;
                option.setAttribute('data-name', role.name);
                optgroup.appendChild(option);
            });

            professionalRoleSelect.appendChild(optgroup);
        });
    }

    function useFallbackRoles() {
        const fallbackRoles = [
            { id: "96", name: "Инженер", category: "Производство" },
            { id: "1", name: "Программист", category: "IT" },
            { id: "2", name: "Дизайнер", category: "Творчество" },
            { id: "3", name: "Менеджер", category: "Управление" },
            { id: "4", name: "Аналитик", category: "Аналитика" },
            { id: "5", name: "Тестировщик", category: "IT" },
            { id: "6", name: "Маркетолог", category: "Маркетинг" },
            { id: "7", name: "Бухгалтер", category: "Финансы" },
            { id: "8", name: "Юрист", category: "Юриспруденция" }
        ];

        allProfessionalRoles = fallbackRoles;
        populateProfessionalRoleSelect(fallbackRoles);
    }

    professionalRoleSelect.addEventListener('change', function () {
        const selectedOption = this.options[this.selectedIndex];
        if (selectedOption && selectedOption.value) {
            const roleId = selectedOption.value;
            const roleName = selectedOption.getAttribute('data-name') || selectedOption.textContent;

            if (!selectedRoles.find(r => r.id === roleId)) {
                selectedRoles.push({ id: roleId, name: roleName });
                updateSelectedRolesDisplay();
            }

            this.selectedIndex = 0;
        }
    });

    function updateSelectedRolesDisplay() {
        if (!selectedRolesContainer) return;

        if (selectedRoles.length === 0) {
            selectedRolesContainer.style.display = 'none';
            selectedRolesContainer.innerHTML = '';
            return;
        }

        selectedRolesContainer.style.display = 'block';
        selectedRolesContainer.innerHTML = selectedRoles.map(role => `
            <span class="selected-role-tag">
                ${role.name}
                <button type="button" onclick="removeRole('${role.id}')" class="remove-role-btn">×</button>
            </span>
        `).join(' ');
    }

    window.removeRole = function (roleId) {
        selectedRoles = selectedRoles.filter(r => r.id !== roleId);
        updateSelectedRolesDisplay();
    };

    async function loadAreas() {
        try {
            const response = await fetch('/api/manual_search/areas');
            if (response.ok) {
                const areas = await response.json();
                allAreas = areas;
                populateAreaSelect(areas);
            }
        } catch (error) {
            console.error('Ошибка загрузки регионов:', error);
        }
    }

    function populateAreaSelect(areas) {
        areaSelect.innerHTML = '<option value="">Выберите регион...</option>';

        const cities = areas.filter(a => a.type === 'city');
        const regions = areas.filter(a => a.type === 'region');
        const countries = areas.filter(a => a.type === 'country');

        if (countries.length > 0) {
            const optgroup = document.createElement('optgroup');
            optgroup.label = 'Страны';
            countries.forEach(area => {
                const option = createAreaOption(area);
                optgroup.appendChild(option);
            });
            areaSelect.appendChild(optgroup);
        }

        if (regions.length > 0) {
            const optgroup = document.createElement('optgroup');
            optgroup.label = 'Регионы';
            regions.forEach(area => {
                const option = createAreaOption(area);
                optgroup.appendChild(option);
            });
            areaSelect.appendChild(optgroup);
        }

        if (cities.length > 0) {
            const optgroup = document.createElement('optgroup');
            optgroup.label = 'Города';
            cities.forEach(area => {
                const option = createAreaOption(area);
                optgroup.appendChild(option);
            });
            areaSelect.appendChild(optgroup);
        }
    }

    function createAreaOption(area) {
        const option = document.createElement('option');
        option.value = area.id;
        option.textContent = area.name;
        if (area.region) {
            option.textContent += ` (${area.region})`;
        }
        option.setAttribute('data-name', area.name);
        return option;
    }

    areaSelect.addEventListener('change', function () {
        const selectedOption = this.options[this.selectedIndex];
        if (selectedOption.value && selectedOption) {
            const areaId = selectedOption.value;
            const areaName = selectedOption.getAttribute('data-name');

            if (!selectedAreas.find(a => a.id === areaId)) {
                selectedAreas.push({ id: areaId, name: areaName });
                updateSelectedAreasDisplay();
            }

            this.selectedIndex = 0;
        }
    });

    function updateSelectedAreasDisplay() {
        if (selectedAreas.length === 0) {
            selectedAreasContainer.style.display = 'none';
            selectedAreasContainer.innerHTML = '';
            return;
        }

        selectedAreasContainer.style.display = 'block';
        selectedAreasContainer.innerHTML = selectedAreas.map(area => `
            <span class="selected-area-tag">
                ${area.name}
                <button type="button" onclick="removeArea('${area.id}')" class="remove-area-btn">×</button>
            </span>
        `).join(' ');
    }

    window.removeArea = function (areaId) {
        selectedAreas = selectedAreas.filter(a => a.id !== areaId);
        updateSelectedAreasDisplay();
    };

    toggleBtn.addEventListener("click", () => {
        extraFilters.style.display = extraFilters.style.display === "none" ? "block" : "none";
    });

    if (addKeywordBtn) {
        addKeywordBtn.addEventListener("click", () => {
            const container = document.querySelector(".keyword-block");
            const newRow = document.createElement("div");
            newRow.classList.add("keyword-row");
            newRow.innerHTML = `
            <input type="text" name="text" placeholder="Введите ключевое слово">
            <select name="text.logic">
                <option value="all">Все слова встречаются</option>
                <option value="any">Любое из слов встречается</option>
                <option value="phrase">Точная фраза встречается</option>
                <option value="except">Не встречаются</option>
            </select>
            <select name="text.field">
                <option value="everywhere"> Везде</option>
                <option value="title"> В название резюме</option>
                <option value="experience">В опыте работы</option>
                <option value="education">В образованиии</option>
                <option value="experience_position">В должностях</option>
                <option value="skills">В ключевых навыках</option>
                <option value="experience_company">В компаниях и отраслях</option>
                <option value="experience_description">В обязанностях</option>
            </select>
            <button type="button" class="removeKeywordBtn">×</button>
        `;
            container.insertBefore(newRow, addKeywordBtn);
        });

        document.addEventListener("click", (e) => {
            if (e.target.classList.contains("removeKeywordBtn")) {
                e.target.parentElement.remove();
            }
        });
    }

    searchBtn.addEventListener("click", async () => {
        const requiredFields = document.querySelectorAll('.required-field');
        let isValid = true;

        requiredFields.forEach(field => {
            if (!field.value.trim()) {
                field.style.borderColor = 'red';
                isValid = false;
            } else {
                field.style.borderColor = 'green';
            }
        });

        if (!isValid) {
            showNotification('Пожалуйста, заполните обязательные поля', true);
            return;
        }

        const formData = new FormData(document.querySelector("form"));
        const params = new URLSearchParams();
        currentPage = 0;
        allResumes = [];

        for (let [key, value] of formData.entries()) {
            if (!value || value.trim() === "" || key === "area" || key === "professional_role" ||
                key === "job_search_status" || key === "education_levels") continue;

            if (key === "text" && value.trim() === document.querySelector("input[placeholder='Обязательное поле']").value.trim()) {
                params.append("text", value.trim());
                params.append("text.logic", "all");
                params.append("text.field", "everywhere");
                params.append("text.period", "");
            }
            else {
                params.append(key, value.trim());
            }
        }

        if (selectedJobStatuses.length > 0) {
            selectedJobStatuses.forEach(status => {
                params.append('job_search_status', status.value);
            });
        }

        if (selectedEducationLevels.length > 0) {
            selectedEducationLevels.forEach(edu => {
                params.append('education_levels', edu.value);
            });
        }

        if (selectedAreas.length > 0) {
            selectedAreas.forEach(area => {
                params.append('area', area.id);
            });
        }

        if (selectedRoles.length > 0) {
            selectedRoles.forEach(role => {
                params.append('professional_role', role.id);
            });
        }

        itemsPerPage = parseInt(params.get("per_page")) || 5;
        currentParams = params;

        resultsSection.style.display = "block";
        cardsWrapper.innerHTML = "<p>Загрузка...</p>";
        loadMoreBtn.style.display = "none";

        await loadResults(currentPage, params, true);
    });

    loadMoreBtn.addEventListener("click", async () => {
        currentPage++;
        loadMoreBtn.disabled = true;
        loadMoreBtn.textContent = "Загрузка...";

        await loadResults(currentPage, currentParams, false);

        loadMoreBtn.disabled = false;
        loadMoreBtn.innerHTML = 'Показать ещё';
    });

    saveBtn.addEventListener("click", async () => {
        if (!allResumes.length) {
            showNotification("Нет данных для сохранения!", true);
            return;
        }

        const vacancyName = document.querySelector("input[placeholder='Обязательное поле']").value.trim();
        const jobDescription = document.querySelector("textarea")?.value || "";
        const keywords = document.querySelector("input[placeholder='Введите ключевые слова']")?.value || "";

        const payload = {
            specialization: vacancyName,
            vacancy_id: null,
            keywords: keywords,
            job_description: jobDescription,
            resumes: allResumes,
            source: "ai_search"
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

    function showNotification(message, isError = false) {
        const notif = document.getElementById("notification");
        notif.textContent = message;
        notif.className = "notification show" + (isError ? " error" : "");

        setTimeout(() => {
            notif.classList.remove("show");
        }, 3000);
    }

    async function loadResults(page, params, isNewSearch) {
        try {
            const requestParams = new URLSearchParams(params);
            const specialization = document.querySelector("input[placeholder='Обязательное поле']").value.trim();
            const order_by = "relevance"
            requestParams.set("order_by", order_by)
            requestParams.set("specialization", specialization);
            requestParams.set("page", page);
            requestParams.set("per_page", itemsPerPage);

            const response = await fetch(`/api/manual_search/search-resumes?${requestParams.toString()}`)

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            const resumesArray = Array.isArray(data) ? data : data.resumes || [];

            if (!resumesArray || resumesArray.length === 0) {
                if (isNewSearch) {
                    cardsWrapper.innerHTML = "<p>Кандидаты не найдены. Попробуйте поменять формулировку или фильтры</p>";
                } else {
                    loadMoreBtn.style.display = "none";
                    if (allResumes.length > 0) {
                        cardsWrapper.innerHTML += "<p class='no-more-results'>Больше результатов нет</p>";
                    }
                }
                return;
            }

            if (isNewSearch) {
                allResumes = resumesArray;
            } else {
                allResumes = [...allResumes, ...resumesArray];
            }

            renderResumes(allResumes);

            loadMoreBtn.style.display = resumesArray.length === itemsPerPage ? "block" : "none";

        } catch (err) {
            console.error("Ошибка загрузки:", err);
            if (isNewSearch) {
                cardsWrapper.innerHTML = "<p>Ошибка при получении данных</p>";
            }
            loadMoreBtn.style.display = "none";
        }
    }

    function renderResumes(resumes) {
        if (resumes.length === 0) {
            cardsWrapper.innerHTML = "<p>Кандидаты не найдены</p>";
            return;
        }

        cardsWrapper.innerHTML = resumes.map((resume) => {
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
                    <button type="button" class="btn btn-green" onclick="hireCandidate(${resume.id})">Нанять кандидата</button>
                </div>
            </div>
        `;
        }).join("");

        const resultsCount = document.createElement('p');
        resultsCount.className = 'results-count';
        resultsCount.textContent = `Найдено кандидатов: ${resumes.length}`;
        resultsCount.style.margin = '20px 0';
        resultsCount.style.textAlign = 'center';
        resultsCount.style.fontWeight = 'bold';

        cardsWrapper.appendChild(resultsCount);
    }

    window.toggleDetails = function (element) {
        const content = element.nextElementSibling;
        content.classList.toggle("active");
    }
});