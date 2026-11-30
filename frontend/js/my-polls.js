
const API_URL = `http://${location.hostname}:8080`;

// =========================
// Получение элементов
// =========================

const pollsList = document.getElementById("pollsList");
const emptyMessage = document.getElementById("emptyMessage");


// =========================
// Загрузка моих опросов
// =========================

async function getMyPolls() {

    try {

        let response = await fetch(`${API_URL}/polls/my`, {
            credentials: "include"
        });

        let data = await response.json();


        // Проверяем авторизацию
        if (response.status === 401) {

            alert("Сначала войдите в аккаунт");

            window.location.href = "login.html";

            return;

        }


        if (!response.ok) {

            pollsList.innerHTML = `<p>${escapeHTML(data.detail || "Ошибка загрузки опросов")}</p>`;

            return;

        }


        // Если опросов нет
        if (data.length === 0) {

            pollsList.innerHTML = "";

            emptyMessage.style.display = "block";

            return;

        }


        showPolls(data);


    } catch (err) {

        pollsList.innerHTML = "<p>Не удалось подключиться к серверу</p>";

    }

}


// =========================
// Отображение опросов
// =========================

function showPolls(polls) {

    pollsList.innerHTML = "";

    emptyMessage.style.display = "none";


    for (let i = 0; i < polls.length; i++) {

        let poll = polls[i];

        let status = poll.is_closed ? "Закрыт" : "Активен";

        let card = document.createElement("div");

        card.className = "poll-card";


        card.innerHTML = `

            <div class="poll-card-header">

                <span>${escapeHTML(getCategoryName(poll.category))}</span>

                <span>${status}</span>

            </div>

            <h3>${escapeHTML(poll.question)}</h3>

            <p>${escapeHTML(poll.description || "")}</p>

            <div class="poll-card-footer">

                <span>${poll.total_votes || 0} голосов</span>

                <a href="poll.html?id=${encodeURIComponent(poll.id)}">
                    Открыть опрос →
                </a>

            </div>

        `;


        pollsList.appendChild(card);

    }

}


// =========================
// Названия категорий
// =========================

function getCategoryName(category) {

    let categories = {

        school: "Учёба",
        games: "Игры",
        sport: "Спорт",
        music: "Музыка",
        movies: "Фильмы",
        food: "Еда",
        other: "Другое"

    };

    return categories[category] || "Другое";

}


// =========================
// Защита HTML
// =========================

function escapeHTML(value) {

    return String(value).replace(/[&<>"']/g, function (symbol) {

        let symbols = {

            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"

        };

        return symbols[symbol];

    });

}


// =========================
// Запуск
// =========================

getMyPolls();
