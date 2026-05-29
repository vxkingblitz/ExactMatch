document.getElementById("registerForm").addEventListener("submit", function (e) {
    e.preventDefault();

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value.trim();
    const first_name = document.getElementById("firstName").value.trim();
    const last_name = document.getElementById("lastName").value.trim();

    function showNotification(message, isError = false) {
        const notif = document.getElementById("notification");
        notif.textContent = message;
        notif.className = "notification show" + (isError ? " error" : "");

        setTimeout(() => {
            notif.classList.remove("show");
        }, 3000);
    }

    fetch("/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, first_name, last_name })
    })
        .then(res => res.json().then(data => ({ ok: res.ok, data })))
        .then(({ ok, data }) => {
            if (ok && data.success) {
                showNotification("Регистрация выполнена успешно");
                window.location.href = "/home";
            } else {
                showNotification("Ошибка регистрации: " + data.message, true);
            }
        })
        .catch(err => {
            console.error(err);
            showNotification("Ошибка соединения с сервером", true);
        });
});
