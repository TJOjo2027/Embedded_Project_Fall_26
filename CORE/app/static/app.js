let cameraRetryTimer = null;

const MAPPED_KEYS = new Set([
    "KeyW", "KeyA", "KeyS", "KeyD", "KeyQ", "KeyE",
    "Equal", "Minus", "ArrowUp", "ArrowDown", "ArrowLeft",
    "ArrowRight", "Space", "Enter", "Digit1", "Digit2", "Escape"
]);

const heldByPage = new Set();

const ROBOT_NAMES = {
    1: "BRONNY",
    2: "LEBRON"
};

const cameraRetryTimers = {};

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
        "Selected Robot: " + (ROBOT_NAMES[selected] || selected);
    document.getElementById("speed").textContent = robot.speed;
    document.getElementById("claw-state").textContent =
        robot.claw_open ? "Open" : "Closed";
    document.getElementById("claw-angle").textContent =
        formatAngle(robot.claw_rotation_angle);
    document.getElementById("bronny-angle").textContent =
        formatAngle(state.robots["1"].claw_rotation_angle);
    document.getElementById("lebron-angle").textContent =
        formatAngle(state.robots["2"].claw_rotation_angle);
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
        text.textContent = formatRobotMessage(message.text);

        const time = document.createElement("small");
        time.textContent = message.time;

        item.appendChild(heading);
        item.appendChild(text);
        item.appendChild(time);
        messages.appendChild(item);
    });
}

function formatRobotMessage(text) {
    if (typeof text !== "string") {
        return text;
    }

    const match = text.match(/^ROBOT[_ ](\d+)\s*:\s*(.*)$/i);
    if (!match) {
        return text;
    }

    return (ROBOT_NAMES[match[1]] || "ROBOT " + match[1]) + ": " + match[2].trim();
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

function showNoSignal(robotId) {
    const camera = document.getElementById("cam-" + robotId);
    const noSignal = document.getElementById("no-signal-" + robotId);
    const name = ROBOT_NAMES[robotId] || "Robot " + robotId;

    if (camera) {
        camera.hidden = true;
    }
    if (noSignal) {
        noSignal.hidden = false;
        noSignal.querySelector("span").textContent = name + " camera feed unavailable";
    }
}

function setCamera(robotId) {
    const camera = document.getElementById("cam-" + robotId);
    const noSignal = document.getElementById("no-signal-" + robotId);

    if (!camera || !noSignal) {
        return;
    }

    camera.onload = function () {
        noSignal.hidden = true;
        camera.hidden = false;
    };
    camera.onerror = function () {
        showNoSignal(robotId);
        clearTimeout(cameraRetryTimers[robotId]);
        cameraRetryTimers[robotId] = setTimeout(function () {
            camera.src = "/camera/" + robotId + "/video_feed";
        }, 2000);
    };

    camera.src = "/camera/" + robotId + "/video_feed";
}

let camerasStarted = false;

function setCameras() {
    if (camerasStarted) {
        return;
    }

    camerasStarted = true;
    setCamera(1);
    setCamera(2);
}

function formatAngle(angle) {
    const value = typeof angle === "number" ? angle : 0;
    const rounded = Math.round(value);
    if (rounded > 0) {
        return "+" + rounded + "°";
    }
    return rounded + "°";
}
