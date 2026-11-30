
const API_URL = `http://${location.hostname}:8080`;

// =========================
// Получение элементов
// =========================

const pollContainer = document.getElementById("pollContainer");

// Получаем ID опроса из URL
const params = new URLSearchParams(window.location.search);
const pollId = params.get("id");

let poll = null;


// =========================
// Загрузка опроса
// =========================

async function getPoll() {

    if (!pollId) {
        pollContainer.innerHTML = "<p>Опрос не найден</p>";
        return;
    }

    try {

        let response = await fetch(`${API_URL}/polls/${pollId}`, {
            credentials: "include"
        });

        let data = await response.json();

        if (!response.ok) {
            pollContainer.innerHTML = `<p>${data.detail || "Опрос не найден"}</p>`;
            return;
        }

        poll = data;

        showPoll();

    } catch (err) {

        pollContainer.innerHTML = "<p>Не удалось подключиться к серверу</p>";

    }

}


// =========================
// Отображение опроса
// =========================

function showPoll() {

    let optionsHTML = "";

    for (let i = 0; i < poll.options.length; i++) {

        optionsHTML += `
            <label class="poll-option">
                <input
                    type="${poll.multiple_choice ? "checkbox" : "radio"}"
                    name="vote"
                    value="${poll.options[i].id}"
                >

                <span>${escapeHTML(poll.options[i].text)}</span>
            </label>
        `;

    }


    pollContainer.innerHTML = `

        <h1>${escapeHTML(poll.question)}</h1>

        <p>${escapeHTML(poll.description || "")}</p>

        <p>Категория: ${escapeHTML(getCategoryName(poll.category))}</p>

        <p>Всего голосов: ${poll.total_votes || 0}</p>

        <div class="poll-options">
            ${optionsHTML}
        </div>

        <p id="error" class="error"></p>

        <button class="auth-button" id="voteBtn">
            Голосовать
        </button>

        <button class="auth-button" id="resultsBtn">
            Результаты
        </button>

        <div id="resultsContainer"></div>

    `;


    // Получение кнопок
    const voteBtn = document.getElementById("voteBtn");
    const resultsBtn = document.getElementById("resultsBtn");


    // Если опрос закрыт
    if (poll.is_closed) {
        voteBtn.disabled = true;
        voteBtn.innerText = "Опрос закрыт";
    }


    // Если пользователь уже голосовал
    if (poll.my_votes && poll.my_votes.length > 0) {
        voteBtn.innerText = "Изменить голос";
    }


    voteBtn.addEventListener("click", vote);
    resultsBtn.addEventListener("click", getResults);


    // Если результаты скрыты, сервер всё равно проверит доступ
}


// =========================
// Голосование
// =========================

async function vote() {

    const error = document.getElementById("error");

    error.innerText = "";

    let selectedOptions = document.querySelectorAll("input[name='vote']:checked");

    let optionIds = [];

    for (let i = 0; i < selectedOptions.length; i++) {
        optionIds.push(Number(selectedOptions[i].value));
    }


    if (optionIds.length === 0) {
        error.innerText = "Выберите вариант ответа";
        return;
    }


    try {

        let response = await fetch(`${API_URL}/polls/${pollId}/vote`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            credentials: "include",

            body: JSON.stringify({
                option_ids: optionIds
            })

        });


        let data = await response.json();


        if (!response.ok) {
            error.innerText = data.detail || "Не удалось проголосовать";
            return;
        }


        alert("Ваш голос принят!");

        await getPoll();

        await getResults();

    } catch (err) {

        error.innerText = "Не удалось подключиться к серверу";

    }

}


// =========================
// Получение результатов
// =========================

async function getResults() {

    const resultsContainer = document.getElementById("resultsContainer");

    resultsContainer.innerHTML = "<p>Загрузка результатов...</p>";


    try {

        let response = await fetch(`${API_URL}/polls/${pollId}/results`, {
            credentials: "include"
        });

        let data = await response.json();


        if (!response.ok) {
            resultsContainer.innerHTML = `<p>${escapeHTML(data.detail || "Результаты недоступны")}</p>`;
            return;
        }


        let resultsHTML = "";

        for (let i = 0; i < data.results.length; i++) {

            let result = data.results[i];

            resultsHTML += `

                <div class="result-item">

                    <p>${escapeHTML(result.option_text)}</p>

                    <div class="result-bar">
                        <div
                            class="result-progress"
                            style="width: ${Number(result.percent) || 0}%"
                        ></div>
                    </div>

                    <p>${result.votes} голосов (${result.percent}%)</p>

                </div>

            `;

        }


        resultsContainer.innerHTML = `

            <h2>Результаты голосования</h2>

            ${resultsHTML}

            <p>Всего голосов: ${data.total_votes}</p>

        `;


    } catch (err) {

        resultsContainer.innerHTML = "<p>Не удалось загрузить результаты</p>";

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

getPoll();
