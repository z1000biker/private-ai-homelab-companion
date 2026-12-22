# MQTT bridge from Chapter 18. pip install paho-mqtt requests
# Prerequisite: Mosquitto is running (docker-compose.yml in this folder)
# and qwen3.5:4b was pulled into the Chapter 12 Ollama container.
import os, queue, threading, time, requests
import paho.mqtt.client as mqtt

BROKER = os.environ.get("MQTT_HOST", "127.0.0.1")
USER = os.environ["MQTT_USER"]          # use ai-bridge
PASSWORD = os.environ["MQTT_PASSWORD"]
OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA = OLLAMA.rstrip("/") + "/api/chat"
MODEL = os.environ.get("OLLAMA_MODEL", "qwen3.5:4b")
INTERVAL = 900   # then summarise every 15 minutes
FIRST_DELAY = 60 # first briefing 60 s after fresh readings arrive
STALE_AFTER = 180  # 6 missed 30-second readings: value is not current
NO_SENSOR_AFTER = 300  # warn if nothing fresh arrives within 5 min
EXPECTED = ("home/classroom/temperature",
            "home/classroom/humidity")
readings = queue.Queue()
latest = {}  # topic -> (value, monotonic receipt time)

def valid(topic, value):
    if topic.endswith("temperature"): return -20 <= value <= 60
    if topic.endswith("humidity"): return 0 <= value <= 100
    return False

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        print("connect failed:", reason_code); return
    client.subscribe("home/classroom/#", qos=1)
    print("subscribed")

def on_message(client, userdata, msg):
    # Fast path only: validate and enqueue. No model call here,
    # so the MQTT loop and its keepalive are never blocked.
    if msg.topic not in EXPECTED:
        return  # status and other topics are not readings
    try:
        value = float(msg.payload.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        print("ignoring malformed payload on", msg.topic); return
    if not valid(msg.topic, value):
        print("rejecting impossible reading", msg.topic, value); return
    readings.put((msg.topic, value, time.monotonic()))

def fresh_topics(now):
    return [t for t in EXPECTED
            if t in latest and now - latest[t][1] <= STALE_AFTER]

def summarise(client, now):
    facts = []
    for topic in EXPECTED:
        if topic not in latest:
            facts.append(f"{topic}=MISSING (never received)")
            continue
        value, received = latest[topic]
        age = int(now - received)
        if age <= STALE_AFTER:
            facts.append(f"{topic}={value} ({age}s old)")
        else:
            # Never present the old number as a current reading.
            facts.append(f"{topic}=STALE (last received {age}s ago; "
                         "old value omitted)")
    if not fresh_topics(now):
        text = ("Sensor warning: no fresh classroom readings. "
                + "; ".join(facts))
        client.publish("home/briefing/classroom", text, qos=1)
        print("briefing:", text)
        return
    prompt = ("Write one sentence briefing a teacher. Use only these "
              "readings, invent nothing, and explicitly mention any "
              "MISSING or STALE topic: " + ", ".join(facts))
    try:
        # think off: a one-sentence briefing needs no reasoning tokens,
        # and latency here delays the next sensor summary.
        r = requests.post(OLLAMA, timeout=120, json={
            "model": MODEL, "stream": False, "think": False,
            "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        text = r.json()["message"]["content"].strip()
    except Exception as exc:
        print("model error:", exc); return
    # Outside home/classroom/#: the bridge never hears itself.
    client.publish("home/briefing/classroom", text, qos=1)
    print("briefing:", text)

def worker(client):
    last = None        # monotonic time of the last briefing
    ready_since = None # when fresh readings first arrived
    started = time.monotonic()
    warned_at = None   # last no-sensor warning
    while True:
        try:
            topic, value, received = readings.get(timeout=5)
            latest[topic] = (value, received)
        except queue.Empty:
            pass
        now = time.monotonic()
        if fresh_topics(now) and ready_since is None:
            ready_since = now
        if fresh_topics(now):
            warned_at = None  # sensors are back: arm the next warning
        due_first = (last is None and ready_since is not None
                     and now - ready_since >= FIRST_DELAY)
        due_next = last is not None and now - last >= INTERVAL
        # Silence must not go unnoticed: warn when readings stop, or
        # five minutes after start, then once every INTERVAL.
        due_warn = (not fresh_topics(now)
                    and now - started >= NO_SENSOR_AFTER
                    and (warned_at is None
                         or now - warned_at >= INTERVAL))
        if due_first or due_next:
            summarise(client, now)
            last = now
            if not fresh_topics(now):
                warned_at = now
        elif due_warn:
            summarise(client, now)
            warned_at = now
            if last is not None:
                last = now  # one timer: never two warnings

if __name__ == "__main__":
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id="ai-bridge-1")
    client.username_pw_set(USER, PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=60)
    # connect_async lets loop_forever retry if the broker is not up yet.
    client.connect_async(BROKER, 1883, keepalive=60)
    threading.Thread(target=worker, args=(client,),
                     daemon=True).start()
    client.loop_forever(retry_first_connection=True)
