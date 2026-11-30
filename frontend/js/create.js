
const API_URL = `http://${location.hostname}:8080`;

// =========================
// Получение элементов
// =========================

const createForm = document.getElementById("createForm");

const question = document.getElementById("question");
const description = document.getElementById("description");
const category = document.getElementById("category");

const optionsContainer = document.getElementById("optionsContainer");
const addOptionBtn = document.getElementById("addOptionBtn");

const closesInHours = document.getElementById("closesInHours");

const multipleChoice = document.getElementById("multipleChoice");
const isAnonymous = document.getElementById("isAnonymous");
const hideResults = document.getElementById("hideResults");

const error = document.getElementById("error");


// =========================
// Добавление варианта
// =========================

addOptionBtn.addEventListener("click", function () {

    let options = document.querySelectorAll(".option-input");

    if (options.length >= 10) {
        alert("Максимум 10 вариантов");
        return;
    }

    let input = document.createElement("input");

    input.type = "text";
    input.className = "option-input";
    input.placeholder = `Вариант ${options.length + 1}`;
    input.maxLength = 100;
    input.required = true;

    optionsContainer.appendChild(input);

});


// =========================
// Создание опроса
// =========================

createForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    error.innerText = "";

    // Получаем все варианты ответа
    let optionInputs = document.querySelectorAll(".option-input");

    let options = [];

    for (let i = 0; i < optionInputs.length; i++) {

        options.push(optionInputs[i].value.trim());

    }


    // Проверяем варианты
    if (options.length < 2 || options.length > 10) {

        error.innerText = "Добавьте от 2 до 10 вариантов";

        return;

    }


    // Проверяем пустые варианты
    if (options.some(option => option === "")) {

        error.innerText = "Заполните все варианты ответа";

        return;

    }


    // Проверяем повторяющиеся варианты
    let uniqueOptions = options.map(option => option.toLowerCase());

    if (new Set(uniqueOptions).size !== options.length) {

        error.innerText = "Варианты ответа не должны повторяться";

        return;

    }


    // Проверяем срок закрытия
    let hours = closesInHours.value;

    if (hours !== "" && (Number(hours) < 1 || Number(hours) > 168)) {

        error.innerText = "Укажите срок от 1 до 168 часов";

        return;

    }


    // Собираем данные опроса
    let poll = {

        question: question.value.trim(),

        description: description.value.trim() || null,

        category: category.value,

        options: options,

        multiple_choice: multipleChoice.checked,

        is_anonymous: isAnonymous.checked,

        hide_results: hideResults.checked,

        closes_in_hours: hours === "" ? null : Number(hours)

    };


    // Отправляем запрос
    try {

        let response = await fetch(`${API_URL}/polls/`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            credentials: "include",

            body: JSON.stringify(poll)

        });


        let data = await response.json();


        // Проверяем ответ
        if (!response.ok) {

            error.innerText = data.detail || "Не удалось создать опрос";

            return;

        }


        // Переходим на страницу опроса
        window.location.href = `poll.html?id=${data.id}`;


    } catch (err) {

        error.innerText = "Не удалось подключиться к серверу";

    }

});
