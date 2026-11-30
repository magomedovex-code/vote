
const API_URL = `http://${location.hostname}:8080`;

// =========================
// Получение элементов
// =========================

const loginForm = document.getElementById("loginForm");
const email = document.getElementById("email");
const password = document.getElementById("password");
const error = document.getElementById("error");


// =========================
// Вход
// =========================

loginForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    error.innerText = "";

    let user = {
        email: email.value,
        password: password.value
    };

    // Отправляем запрос
    try {

        let response = await fetch(`${API_URL}/auth/login`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            credentials: "include",

            body: JSON.stringify(user)

        });

        let data = await response.json();

        // Проверяем ответ
        if (!response.ok) {
            error.innerText = data.detail || "Неверный Email или пароль";
            return;
        }

        // Переходим на главную
        window.location.href = "index.html";

    } catch (err) {

        error.innerText = "Не удалось подключиться к серверу";

    }

});
