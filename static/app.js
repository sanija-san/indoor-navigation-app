"use strict";

// Role and allowed nodes are set by the server in the page (window.NAV_ROLE, window.ALLOWED_NODE_IDS).
// Session is managed server-side; /route uses session role. Direct URL access without role redirects to home.

const form = document.getElementById("route-form");
const errorEl = document.getElementById("error");
const summaryEl = document.getElementById("summary");
const stepsListEl = document.getElementById("steps-list");
const speakBtn = document.getElementById("speak-btn");
const stopSpeakBtn = document.getElementById("stop-speak-btn");
const mapNodeSelector = "[data-node-id]";

let lastSteps = [];
let lastTotalDistance = 0;
let lastPathNodes = [];
let currentRole = null;
let allowedNodeIds = [];

/** If no role in page, redirect to home (prevents unauthorized direct URL access). */
function requireRole() {
    currentRole = typeof window.NAV_ROLE !== "undefined" ? window.NAV_ROLE : null;
    if (!currentRole) {
        window.location.href = "/";
        return false;
    }
    allowedNodeIds = Array.isArray(window.ALLOWED_NODE_IDS) ? window.ALLOWED_NODE_IDS : [];
    return true;
}

/** Filter dropdowns to only show allowed nodes (optional; server may already render only allowed options). */
function applyRoleFilter() {
    const startSelect = document.getElementById("start");
    const endSelect = document.getElementById("end");
    if (!startSelect || !endSelect || allowedNodeIds.length === 0) return;
    const allowedSet = new Set(allowedNodeIds);
    [startSelect, endSelect].forEach(function (select) {
        for (let i = 0; i < select.options.length; i++) {
            const opt = select.options[i];
            if (opt.value === "") continue;
            opt.disabled = !allowedSet.has(opt.value);
            opt.hidden = !allowedSet.has(opt.value);
        }
        select.value = "";
    });
}

/** Initialize: enforce role from server, apply filter. */
function initRole() {
    if (!requireRole()) return;
    applyRoleFilter();
}

document.addEventListener("DOMContentLoaded", initRole);

function clearMapHighlight() {
    document.querySelectorAll(mapNodeSelector).forEach(function (el) {
        el.classList.remove("node-active");
    });
}

function highlightPathOnMap(nodesInPath) {
    clearMapHighlight();
    if (!Array.isArray(nodesInPath)) return;
    nodesInPath.forEach(function (nodeId) {
        const el = document.querySelector(mapNodeSelector + '[data-node-id="' + nodeId + '"]');
        if (el) el.classList.add("node-active");
    });
}

function clearOutput() {
    if (errorEl) errorEl.textContent = "";
    if (summaryEl) summaryEl.textContent = "";
    if (stepsListEl) stepsListEl.innerHTML = "";
    lastSteps = [];
    lastTotalDistance = 0;
    lastPathNodes = [];
    if (speakBtn) speakBtn.disabled = true;
    if (stopSpeakBtn) stopSpeakBtn.disabled = true;
    clearMapHighlight();
}

form.addEventListener("submit", async function (e) {
    e.preventDefault();
    clearOutput();

    const start = document.getElementById("start").value;
    const end = document.getElementById("end").value;

    if (!start || !end) {
        errorEl.textContent = "Please select both a start and a destination.";
        return;
    }

    try {
        const response = await fetch("/route", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ start: start, end: end }),
        });

        const data = await response.json();
        if (!response.ok) {
            errorEl.textContent = data.error || "Failed to get a route.";
            return;
        }

        lastSteps = data.steps || [];
        lastTotalDistance = data.total_distance || 0;
        lastPathNodes = data.nodes || [];

        if (!lastSteps.length) {
            errorEl.textContent = "No steps returned for this route.";
            return;
        }

        summaryEl.textContent =
            "Total distance: " + lastTotalDistance.toFixed(1) + " meters (" +
            lastSteps.length + " step" + (lastSteps.length > 1 ? "s" : "") + ").";

        lastSteps.forEach(function (step) {
            const li = document.createElement("li");
            const textSpan = document.createElement("span");
            textSpan.textContent = step.instruction;
            const distSpan = document.createElement("span");
            distSpan.className = "distance";
            distSpan.textContent = " (" + step.distance + " m)";
            li.appendChild(textSpan);
            li.appendChild(distSpan);
            stepsListEl.appendChild(li);
        });

        speakBtn.disabled = false;
        stopSpeakBtn.disabled = false;
        highlightPathOnMap(lastPathNodes);
    } catch (err) {
        console.error(err);
        errorEl.textContent = "An unexpected error occurred while getting the route.";
    }
});

function buildSpeechText() {
    if (!lastSteps.length) return "";
    var intro = "Starting indoor navigation. Your path is " + lastTotalDistance.toFixed(0) +
        " meters with " + lastSteps.length + " step" + (lastSteps.length > 1 ? "s" : "") + ". ";
    var instructions = lastSteps.map(function (s, idx) {
        return "Step " + (idx + 1) + ". " + s.instruction;
    }).join(" ");
    return intro + instructions;
}

function stopSpeaking() {
    if (window.speechSynthesis) window.speechSynthesis.cancel();
}

function speakRoute() {
    if (!window.speechSynthesis) {
        alert("Text-to-speech is not supported in this browser.");
        return;
    }
    if (!lastSteps.length) {
        alert("There is no route to speak yet.");
        return;
    }
    stopSpeaking();
    var text = buildSpeechText();
    if (!text) return;
    var utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";
    utterance.rate = 1;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
}

if (speakBtn) speakBtn.addEventListener("click", speakRoute);
if (stopSpeakBtn) stopSpeakBtn.addEventListener("click", stopSpeaking);
