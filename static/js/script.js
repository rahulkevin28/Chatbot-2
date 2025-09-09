document.addEventListener("DOMContentLoaded", function () {
    const darkModeToggle = document.querySelector(".dark-mode-toggle");
    const body = document.body;
    const chatBox = document.getElementById("chat-box");
    const userInput = document.getElementById("user-input");
    const sendBtn = document.getElementById("send-btn");
    const chatHistoryContainer = document.querySelector(".history");

    // ✅ Clear chat history on page reload (Only once)
    if (!sessionStorage.getItem("chatCleared")) {
        sessionStorage.removeItem("chatHistory");
        sessionStorage.setItem("chatCleared", true);
    }

    // ✅ Load chat history from sessionStorage
    let chatHistory = JSON.parse(sessionStorage.getItem("chatHistory")) || [];
    let currentChatIndex = null;
    let isFetching = false; // Prevent multiple API calls

    // ✅ Update chat UI
    function updateChatUI() {
        chatBox.innerHTML = ""; 
        chatHistory.forEach((msg, index) => {
            if (currentChatIndex === null || index <= currentChatIndex) {
                const messageElement = `<div class='chat-message ${msg.sender}'>${msg.text}</div>`;
                chatBox.insertAdjacentHTML("beforeend", messageElement);
            }
        });
        chatBox.scrollTop = chatBox.scrollHeight; 
    }

    // ✅ Update chat history in the sidebar
    function updateChatHistorySidebar() {
        chatHistoryContainer.innerHTML = "";
        chatHistory.forEach((msg, index) => {
            if (msg.sender === "user") {
                const historyItem = `<p data-index="${index}">${msg.text}</p>`;
                chatHistoryContainer.insertAdjacentHTML("beforeend", historyItem);
            }
        });
    }

    // ✅ Send message to Flask API
    function sendMessage() {
        const message = userInput.value.trim();
        if (!message || isFetching) return;

        isFetching = true; // Prevent multiple API calls
        sendBtn.disabled = true;

        // ✅ Add user message to chat
        chatHistory.push({ sender: "user", text: message });
        updateChatUI();
        updateChatHistorySidebar();
        userInput.value = "";

        // ✅ Remove old "Thinking..." message if it exists
        chatHistory = chatHistory.filter(msg => msg.text !== "Thinking...");

        // ✅ Add "Thinking..." response
        chatHistory.push({ sender: "bot", text: "Thinking..." });
        updateChatUI();

        // ✅ Send to Flask backend API
        fetch("http://127.0.0.1:5002/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ message })
        })
        .then(response => response.json())
        .then(data => {
            // ✅ Remove "Thinking..." message
            chatHistory.pop();

            // ✅ Add actual bot response
            chatHistory.push({ sender: "bot", text: data.response });
            updateChatUI();

            // ✅ Save chat history
            sessionStorage.setItem("chatHistory", JSON.stringify(chatHistory));
        })
        .catch(() => {
            chatHistory.pop(); // Remove "Thinking..."
            chatHistory.push({ sender: "bot", text: "⚠️ Error: Unable to connect to the server." });
            updateChatUI();
        })
        .finally(() => {
            isFetching = false;
            sendBtn.disabled = false;
        });
    }

    // ✅ Show chat when clicking sidebar message
    chatHistoryContainer.addEventListener("click", (e) => {
        const index = e.target.dataset.index;
        if (index !== undefined) {
            currentChatIndex = parseInt(index);
            updateChatUI();
        }
    });

    // ✅ Send message on button click
    sendBtn.addEventListener("click", sendMessage);

    // ✅ Send message on Enter key press
    userInput.addEventListener("keypress", function (event) {
        if (event.key === "Enter" && !isFetching) sendMessage();
    });

    // ✅ Handle Dark Mode
    if (localStorage.getItem("darkMode") === "enabled") {
        body.classList.add("dark-mode");
    }

    darkModeToggle.addEventListener("click", function () {
        body.classList.toggle("dark-mode");
        localStorage.setItem("darkMode", body.classList.contains("dark-mode") ? "enabled" : "disabled");
    });

    // ✅ Load full chat history on page load
    currentChatIndex = null; 
    updateChatUI();
    updateChatHistorySidebar();
});
