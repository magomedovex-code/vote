
const API_URL = `http://${location.hostname}:8080`;

// =========================
// Получение элементов
// =========================

const pollsList = document.getElementById("pollsList");
const searchInput = document.getElementById("search");
const searchBtn = document.getElementById("searchBtn");
const sortSelect = document.getElementById("sort");
const categories = document.querySelectorAll(".category");
const emptyMessage = document.getElementById("emptyMessage");

let currentCategory = "";


// =========================
// Получение опросов
// =========================

async function getPolls() {

    pollsList.innerHTML = "<div class='loading'>Загружаем опросы...</div>";
    emptyMessage.style.display = "none";

    let search = searchInput.value;
    let sort = sortSelect.value;

    try {

        let response = await fetch(
            `${API_URL}/polls/?q=${encodeURIComponent(search)}&category=${currentCategory}&sort=${sort}`,
            {
                credentials: "include"
            }
        );

        let data = await response.json();

        if (!response.ok) {
            alert(data.detail || "Ошибка загрузки опросов");
            return;
        }

        showPolls(data);

    } catch (error) {

        pollsList.innerHTML = "";
        alert("Не удалось подключиться к серверу");

    }

}


// =========================
// Вывод опросов
// =========================

function showPolls(polls) {

    pollsList.innerHTML = "";

    if (polls.length === 0) {
        emptyMessage.style.display = "block";
        return;
    }

    emptyMessage.style.display = "none";

    for (let poll of polls) {

        let categoryName = getCategoryName(poll.category);

        let status = poll.is_closed ? "Закрыт" : "Открыт";

        let description = poll.description || "Описание отсутствует";

        pollsList.innerHTML += `
            <div class="poll-card">

                <span class="poll-category">
                    ${categoryName}
                </span>

                <h3>${escapeHTML(poll.question)}</h3>

                <p class="poll-description">
                    ${escapeHTML(description)}
                </p>

                <div class="poll-info">
                    <span>👤 ${escapeHTML(poll.owner_name)}</span>
                    <span>🗳 ${poll.total_votes} голосов</span>
                    <span>${status}</span>
                </div>

                <a href="poll.html?id=${poll.id}" class="poll-link">
                    Открыть опрос →
                </a>

            </div>
        `;

    }

}


// =========================
// Названия категорий
// =========================

function getCategoryName(category) {

    let names = {
        school: "🎓 Образование",
        games: "🎮 Игры",
        sport: "⚽ Спорт",
        music: "🎵 Музыка",
        movies: "🎬 Кино",
        food: "🍕 Еда",
        other: "✨ Другое"
    };

    return names[category] || "✨ Другое";

}


// =========================
// Защита HTML
// =========================

function escapeHTML(text) {

    return String(text).replace(/[&<>"']/g, function (symbol) {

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
// Поиск
// =========================

searchBtn.addEventListener("click", function () {
    getPolls();
});

searchInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter") {
        getPolls();
    }

});


// =========================
// Сортировка
// =========================

sortSelect.addEventListener("change", function () {
    getPolls();
});


// =========================
// Категории
// =========================

categories.forEach(function (button) {

    button.addEventListener("click", function () {

        categories.forEach(function (item) {
            item.classList.remove("active");
        });

        button.classList.add("active");

        currentCategory = button.dataset.category;

        getPolls();

    });

});


// =========================
// Запуск
// =========================

getPolls();
