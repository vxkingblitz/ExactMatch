document.addEventListener("DOMContentLoaded", async () => {
  const viewBtn = document.querySelector(".btn.btn-green");
  const resultsSection = document.getElementById("db-results");
  const cardsWrapper = resultsSection.querySelector(".cards-wrapper");
  const searchSelect = document.createElement("select");
  const specializationInput = document.querySelector(".db-field input[placeholder='Введите специальность']");
  const keywordsInput = document.querySelector(".db-field input[placeholder='Введите ключевые слова']");
  const dateInput = document.getElementById("dateFilter");

  searchSelect.className = "form-control mb-3";
  searchSelect.id = "searchSelect";
  document.querySelector(".db-actions").insertBefore(searchSelect, viewBtn);

  let allSearches = [];
  
  async function loadSearches() {
    try {
      const response = await fetch("/api/db/searches");
      allSearches = await response.json();
      renderSearches(allSearches);
    } catch (err) {
      console.error("Ошибка загрузки поисков:", err);
    }
  }

  function showNotification(message, isError = false) {
    const notif = document.getElementById("notification");
    notif.textContent = message;
    notif.className = "notification show" + (isError ? " error" : "");

    setTimeout(() => {
      notif.classList.remove("show");
    }, 3000);
  }
  
  function renderSearches(searches) {
    searchSelect.innerHTML = "";

    if (!searches.length) {
      const opt = document.createElement("option");
      opt.textContent = "Нет сохранённых поисков";
      opt.disabled = true;
      searchSelect.appendChild(opt);
      return;
    }

    searches.forEach(s => {
      let source = "Другой поиск";
      if (s.source === "responses") source = "Разбор откликов";
      else if (s.source === "ai_search") source = "Поиск резюме";
      else if (s.source === "smart_search") source = "Умный поиск";
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = `${s.specialization || "—"} | ${s.keywords || "—"} (${new Date(s.created_at).toLocaleDateString()}) - C вкладки ${source}`;
      searchSelect.appendChild(opt);
    });
  }

  function applyFilters() {
    const specFilter = specializationInput.value.trim().toLowerCase();
    const keywordsFilter = keywordsInput.value.trim().toLowerCase();
    const dateFilter = dateInput.value;

    const filtered = allSearches.filter(s => {
      const specMatch = !specFilter || (s.specialization && s.specialization.toLowerCase().includes(specFilter));
      const keywordMatch = !keywordsFilter || (s.keywords && s.keywords.toLowerCase().includes(keywordsFilter));

      let dateMatch = true;
      if (dateFilter) {
        const searchDate = new Date(s.created_at).toISOString().split("T")[0];
        dateMatch = (searchDate === dateFilter);
      }

      return specMatch && keywordMatch && dateMatch;
    });

    renderSearches(filtered);
  }

  specializationInput.addEventListener("input", applyFilters);
  keywordsInput.addEventListener("input", applyFilters);
  dateInput.addEventListener("input", applyFilters);

  viewBtn.addEventListener("click", () => {
    const searchId = searchSelect.value;
    if (searchId) loadResumes(searchId);
  });

  async function loadResumes(searchId) {
    cardsWrapper.innerHTML = "<p>Загрузка...</p>";
    try {
      const response = await fetch(`/api/db/search/${searchId}/resumes`);
      const resumes = await response.json();

      if (!resumes.length) {
        cardsWrapper.innerHTML = "<p class='text-muted'>Кандидаты не найдены</p>";
        resultsSection.style.display = "block";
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
                    <button type="button" class="btn btn-green" onclick='hireCandidate(${resume.id})'>Нанять кандидата</button>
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
      resultsSection.style.display = "block";

    } catch (err) {
      console.error("Ошибка загрузки кандидатов:", err);
      cardsWrapper.innerHTML = "<p class='text-danger'>Ошибка загрузки данных</p>";
      resultsSection.style.display = "block";
    }
  }

  window.toggleDetails = function (el) {
    const details = el.nextElementSibling;
    const isVisible = window.getComputedStyle(details).display !== "none";
    details.style.display = isVisible ? "none" : "block";
  };

  loadSearches();
});
