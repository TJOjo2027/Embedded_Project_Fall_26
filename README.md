# Remote Operator Station

This branch holds the Remote Operator Station: the app the operator uses to drive the two
recovery robots from a web browser. It sends drive, claw and buzzer commands over MQTT to the
selected robot, shows both robots' camera feeds, and displays text messages from the Field
Observer (replying with a read receipt). It also publishes a heartbeat so the robots can stop
themselves if the station goes offline. The code lives in `app/`: `remote_operator.py` (the
entry point and web routes), `remote_observer.py`, `mqtt_client.py`, `robot_state.py`,
`video_feed.py` and the shared `config.py`, with test tools in `tests/app/`.