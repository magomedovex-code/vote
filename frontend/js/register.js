
const API_URL = `http://${location.hostname}:8080`;

// =========================
// Получение элементов
// =========================

const registerForm = document.getElementById("registerForm");

const name = document.getElementById("name");
const email = document.getElementById("email");
const password = document.getElementById("password");

const error = document.getElementById("error");


// =========================
// Регистрация
// =========================

registerForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    error.innerText = "";

    // Собираем данные пользователя
    let user = {
        name: name.value,
        email: email.value,
        password: password.value
    };


    // Отправляем запрос
    try {

        let response = await fetch(`${API_URL}/auth/register`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(user)

        });

        let data = await response.json();


        // Проверяем ответ
        if (!response.ok) {

            error.innerText = data.detail || "Ошибка регистрации";

            return;

        }


        // Регистрация успешна
        alert("Вы успешно зарегистрировались!");

        window.location.href = "login.html";


    } catch (err) {

        error.innerText = "Не удалось подключиться к серверу";

    }

});
