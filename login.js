"use strict";

// Users and roles for RBAC (client-side only; no backend auth)
const USERS = {
    admin: { password: "1234", role: "admin" },
    candidate: { password: "1234", role: "exam_candidate" },
    visitor: { password: "1234", role: "visitor" },
};

const form = document.getElementById("login-form");
const usernameInput = document.getElementById("username");
const passwordInput = document.getElementById("password");
const errorEl = document.getElementById("error-message");

function showError(message) {
    errorEl.textContent = message;
    errorEl.classList.add("visible");
}

function hideError() {
    errorEl.textContent = "";
    errorEl.classList.remove("visible");
}

form.addEventListener("submit", function (e) {
    e.preventDefault();
    hideError();

    const username = usernameInput.value.trim().toLowerCase();
    const password = passwordInput.value;
    const user = USERS[username];

    if (user && user.password === password) {
        sessionStorage.setItem("role", user.role);
        sessionStorage.setItem("authenticated", "true");
        sessionStorage.setItem("username", username);
        window.location.href = "index.html";
    } else {
        showError("Invalid username or password");
    }
});
