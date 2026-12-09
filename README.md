# Italian Sando — Remote Operator Station

This repository branch contains the Remote Operator Station for the Italian Sando mission. The
station runs in a browser and uses Flask routes to receive keyboard input and return robot state
and Field Observer messages. It publishes MQTT commands to the selected robot and publishes a
retained heartbeat/status for safety.

The station does not capture or process robot video. Camera teammates provide browser-accessible
HTTP stream URLs separately. The station displays those streams in an `<img>` element; it does
not use OpenCV or WebSockets for video.

## Main station files

- `CORE/app/config.py` — MQTT topics, payload keys, timing values, and keyboard bindings
- `CORE/app/robot_state.py` — state stored for one robot
- `CORE/app/remote_observer.py` — keyboard commands, MQTT messages, heartbeat, watchdog, and shutdown
- `CORE/app/remote_operator.py` — Flask entry point and HTTP routes
- `CORE/app/templates/index.html` — station web page
- `CORE/app/static/app.js` — keyboard handling and state polling
- `CORE/app/static/style.css` — dark Italian sandwich-themed interface
- `CORE/tests/app/test_remote_observer.py` — RemoteObserver unit tests

## Python packages

The station uses these third-party Python packages:

- **Flask 3.1.3** — local web server and HTTP API
- **paho-mqtt 1.6.1** — MQTT transport and subscriptions

The Flask and MQTT code use only Python 3.9-compatible syntax. No Django, React, Node.js,
Socket.IO, WebSocket, OpenCV, or station-side video package is required.

`paho-mqtt` must remain in the 1.x API line. Use `mqtt.Client()` and the 1.x callback signatures;
do not install paho-mqtt 2.x or use `CallbackAPIVersion`.

## Create or activate the virtual environment

Run these commands from the project root:

```bash
cd /home/pi/Documents/Embedded_Project_Fall_26
python3 -m venv hiwonder_env --system-site-packages
source hiwonder_env/bin/activate
```

If `hiwonder_env` already exists, activation is all that is required:

```bash
cd /home/pi/Documents/Embedded_Project_Fall_26
source hiwonder_env/bin/activate
```

The virtual environment prompt should begin with `(hiwonder_env)`.

## Install packages in the virtual environment

Install the two station dependencies inside the active environment (`operator_env` or
`hiwonder_env`) and do not use `sudo`:

```bash
python -m pip install --upgrade pip
python -m pip install flask
python -m pip install "paho-mqtt<2"
```

To confirm the installed versions:

```bash
python -m pip show flask paho-mqtt
```

Expected station versions:

```text
Flask: 3.1.3
paho-mqtt: 1.6.1
```

## MQTT command-line tools

Broker testing may use Mosquitto tools installed outside the Python virtual environment:

```bash
sudo apt install -y mosquitto-clients
```

Useful wire-check command:

```bash
mosquitto_sub -h broker.emqx.io -t 'Italian_Sando/#' -v
```

For a split terminal, publish a test Field Observer message:

```bash
mosquitto_pub -h broker.emqx.io -t 'Italian_Sando/observer/message' \
  -m '{"sender":"Field Observer","text":"Test message","msg_id":1}'
```

## Run unit tests

The unit tests use a `FakeMqtt`; they do not need the broker or a second terminal:

```bash
cd ~/Embedded_Project_Fall_26
source operator_env/bin/activate
python -m unittest -v CORE/tests/app/test_remote_observer.py
```

If you are using `hiwonder_env` instead, substitute:

```bash
source hiwonder_env/bin/activate
```

## Set up the Remote Operator Pi

The station runs on a separate Raspberry Pi or laptop. It does not need the Hiwonder SDK,
robot camera package, or an existing `hiwonder_env`. Clone or copy this repository onto the
station, open a terminal in the project root, and create a normal Python environment:

```bash
cd ~/Embedded_Project_Fall_26
python3 -m venv operator_env
source operator_env/bin/activate
```

The prompt should begin with `(operator_env)`. If the repository is elsewhere, use that
absolute project path instead.

On this development Pi, you may instead activate the existing environment:

```bash
cd /home/pi/Documents/Embedded_Project_Fall_26
source hiwonder_env/bin/activate
```

The environment name is not important; either environment only needs Flask and paho-mqtt.

## Run the station

From the project root, activate the station environment and start the entry point:

```bash
cd ~/Embedded_Project_Fall_26
source operator_env/bin/activate
python CORE/app/remote_operator.py
```

If your browser device is a separate computer or phone, find the operator Pi's IP address:

```bash
hostname -I
```

Open the page from any device on the same network:

```text
http://<operator-pi-ip>:5000
```

The station currently uses `broker.emqx.io:1883` and listens on `0.0.0.0:5000` in
`CORE/app/config.py`. Do not change `WEB_HOST` to `localhost` because that would prevent
other devices on the network from reaching the page.

The real entry point requires `CORE/app/mqtt_client.py`. Until that teammate module is merged,
use unit tests or a temporary preview server for local UI testing. The Flask preview must not
use `debug=True`; keep the real entry point on `threaded=True` and use the clean shutdown path.
