window.hireCandidate = async function (resumeRef) {
    let body;
    if (typeof resumeRef === "object" && resumeRef !== null) {
        body = resumeRef;
    } else {
        body = { resume_id: resumeRef };
    }

    try {
        const response = await fetch("/api/candidates/hire", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        const result = await response.json();
        const notif = document.getElementById("notification");
        if (!notif) return;

        if (response.ok) {
            notif.textContent = "Кандидат успешно нанят!";
            notif.className = "notification show";
        } else {
            notif.textContent = "Ошибка найма кандидата: " + (result.error || "Неизвестная ошибка");
            notif.className = "notification show error";
        }
        setTimeout(() => notif.classList.remove("show"), 3000);
    } catch (err) {
        const notif = document.getElementById("notification");
        if (notif) {
            notif.textContent = "Ошибка найма кандидата: " + err.message;
            notif.className = "notification show error";
            setTimeout(() => notif.classList.remove("show"), 3000);
        }
    }
};
