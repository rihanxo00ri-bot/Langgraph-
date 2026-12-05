
const chatForm = document.getElementById("chatForm");
const promptInput = document.getElementById("promptInput");
const messages = document.getElementById("messages");
const sendButton = document.getElementById("sendButton");
const welcome = document.getElementById("welcome");
const newChat = document.getElementById("newChat");

function addMessage(text, sender) {
    const row = document.createElement("div");
    row.className = `message-row ${sender}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";

    // textContent prevents HTML injection from message text.
    bubble.textContent = text;

    row.appendChild(bubble);
    messages.appendChild(row);

    messages.scrollTop = messages.scrollHeight;
}

async function sendMessage(prompt) {
    if (!prompt.trim()) return;

    welcome?.remove();

    addMessage(prompt, "user");

    promptInput.value = "";
    sendButton.disabled = true;
    sendButton.querySelector("span:first-child").textContent = "Working";

    const loading = document.createElement("div");
    loading.className = "typing";
    loading.textContent = "Assistant is thinking...";
    messages.appendChild(loading);

    try {
        const response = await fetch("/execute", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                prompt: prompt
            })
        });

        if (!response.ok) {
            throw new Error(`Server returned ${response.status}`);
        }

        const data = await response.json();

        if (typeof data.response !== "string") {
            throw new Error("Unexpected response from backend");
        }

        addMessage(data.response, "bot");

    } catch (error) {
        addMessage(`Error: ${error.message}`, "bot");
    } finally {
        loading.remove();
        sendButton.disabled = false;
        sendButton.querySelector("span:first-child").textContent = "Send";
        promptInput.focus();
    }
}

chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage(promptInput.value.trim());
});

document.querySelectorAll(".suggestion").forEach((button) => {
    button.addEventListener("click", () => {
        sendMessage(button.textContent);
    });
});

newChat.addEventListener("click", () => {
    messages.innerHTML = "";
    messages.appendChild(welcome.cloneNode(true));
    promptInput.focus();
});
