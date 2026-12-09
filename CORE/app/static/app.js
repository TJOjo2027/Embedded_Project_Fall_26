const CAMERA_URLS = {1: "", 2: ""};
let currentCameraRobot = null;
let cameraRetryTimer = null;

const MAPPED_KEYS = new Set([
    "KeyW", "KeyA", "KeyS", "KeyD", "KeyQ", "KeyE",
    "Equal", "Minus", "ArrowUp", "ArrowDown", "ArrowLeft",
    "ArrowRight", "Space", "Enter", "Digit1", "Digit2", "Escape"
]);

const heldByPage = new Set();

async function sendKey(code, type) {
    await fetch("/api/key", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({code: code, type: type})
    });
}

window.addEventListener("keydown", function (event) {
    if (event.repeat || !MAPPED_KEYS.has(event.code)) {
        return;
    }

    event.preventDefault();
    heldByPage.add(event.code);
    sendKey(event.code, "keydown");
});

window.addEventListener("keyup", function (event) {
    if (!MAPPED_KEYS.has(event.code)) {
        return;
    }

    event.preventDefault();
    heldByPage.delete(event.code);
    sendKey(event.code, "keyup");
});

window.addEventListener("blur", function () {
    heldByPage.forEach(function (code) {
        sendKey(code, "keyup");
    });
    heldByPage.clear();
});

function updateState(state) {
    const selected = state.selected_robot;
    const robot = state.robots[String(selected)];

    setCamera(selected);

    document.getElementById("connection-status").textContent =
        "Selected Robot: " + selected;
    document.getElementById("speed").textContent = robot.speed;
    document.getElementById("claw-state").textContent =
        robot.claw_open ? "Open" : "Closed";
    document.getElementById("buzzer-state").textContent =
        robot.buzzer_on ? "On" : "Off";
    document.getElementById("held-keys").textContent =
        robot.held_keys.length ? robot.held_keys.join(", ") : "None";

    const messages = document.getElementById("messages");
    messages.replaceChildren();

    state.messages.forEach(function (message) {
        const item = document.createElement("article");
        item.className = "message";

        const heading = document.createElement("strong");
        heading.textContent = message.sender || "Field Observer";

        const text = document.createElement("p");
        text.textContent = message.text;

        const time = document.createElement("small");
        time.textContent = message.time;

        item.appendChild(heading);
        item.appendChild(text);
        item.appendChild(time);
        messages.appendChild(item);
    });
}

async function pollState() {
    try {
        const response = await fetch("/api/state");
        if (!response.ok) {
            return;
        }
        const state = await response.json();
        updateState(state);
    } catch (error) {
        console.error("Unable to read operator state", error);
    }
}

setInterval(pollState, 200);
pollState();

function showNoSignal() {
    const camera = document.getElementById("cam");
    const noSignal = document.getElementById("no-signal");
    camera.hidden = true;
    noSignal.hidden = false;
}

function setCamera(selectedRobot) {
    if (selectedRobot === currentCameraRobot) {
        return;
    }

    currentCameraRobot = selectedRobot;
    clearTimeout(cameraRetryTimer);

    const camera = document.getElementById("cam");
    const noSignal = document.getElementById("no-signal");
    const cameraUrl = CAMERA_URLS[selectedRobot];

    if (!cameraUrl) {
        showNoSignal();
        return;
    }

    noSignal.hidden = true;
    camera.hidden = false;
    camera.onerror = function () {
        showNoSignal();
        cameraRetryTimer = setTimeout(function () {
            setCameraUrlAfterRetry(selectedRobot);
        }, 2000);
    };
    camera.src = cameraUrl;
}

function setCameraUrlAfterRetry(selectedRobot) {
    const camera = document.getElementById("cam");
    if (CAMERA_URLS[selectedRobot]) {
        camera.hidden = false;
        camera.src = CAMERA_URLS[selectedRobot];
    }
}
}
