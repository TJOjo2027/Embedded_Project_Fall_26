import argparse
import logging
import threading

try:
    from .relay import StreamRelay
except ImportError:
    from relay import StreamRelay


def parse_robot(text):
    robot_id, _, address = text.partition("=")
    if not robot_id or not address:
        raise argparse.ArgumentTypeError("use ID=IP or ID=IP:PORT, e.g. 1=192.168.6.157")
    if not address.startswith("http"):
        if ":" not in address:
            address += ":5000"
        address = "http://" + address
    return robot_id, address.rstrip("/")


def main():
    parser = argparse.ArgumentParser(
        description="Relay Robot 1 and Robot 2 camera streams to the operator desktop"
    )
    parser.add_argument("--robot", action="append", type=parse_robot,
                        help="robot as ID=IP[:PORT]; repeat for each robot")
    parser.add_argument("--host", default="0.0.0.0",
                        help="relay network interface; default listens on all interfaces")
    parser.add_argument("--port", type=int, default=8000,
                        help="relay port on the operator station")
    parser.add_argument("--timeout", type=float, default=5.0,
                        help="seconds to wait for each robot camera")
    args = parser.parse_args()

    if not args.robot:
        parser.error("provide at least one --robot; examples: --robot 1=192.168.6.157 --robot 2=192.168.6.168")

    logging.basicConfig(level=logging.INFO)
    relay = StreamRelay(
        dict(args.robot),
        host_ip=args.host,
        port=args.port,
        timeout=args.timeout,
    )
    relay.start()

    print("Relay running on port", relay.port)
    print("Robot streams:")
    for robot_id, url in relay.robots.items():
        print("  Robot {} <- {}".format(robot_id, url))
        print("  Robot {} link <- http://<relay-pi-ip>:{}/robot/{}/video_feed".format(
            robot_id, relay.port, robot_id))
    print("Open http://<relay-pi-ip>:{}/ on the operator desktop".format(relay.port))

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        relay.stop()


if __name__ == "__main__":
    main()