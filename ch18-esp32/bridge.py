# MQTT bridge from Chapter 18. pip install paho-mqtt requests
import os, queue, threading, time, requests
import paho.mqtt.client as mqtt

BROKER = os.environ.get("MQTT_HOST", "127.0.0.1")
USER = os.environ["MQTT_USER"]
PASSWORD = os.environ["MQTT_PASSWORD"]
OLLAMA = "http://127.0.0.1:11434/api/chat"
INTERVAL = 900  # then summarise every 15 minutes
FIRST_DELAY = 60  # first briefing 60 s after enough readings arrive
readings = queue.Queue()
latest = {}

def valid(topic, value):
    if topic.endswith("temperature"): return -20 <= value <= 60
    if topic.endswith("humidity"): return 0 <= value <= 100
    return True

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        print("connect failed:", reason_code); return
    client.subscribe("home/classroom/#", qos=1)
    print("subscribed")

def on_message(client, userdata, msg):
    # Fast path only: validate and enqueue. No model call here,
    # so the MQTT loop and its keepalive are never blocked.
    try:
        value = float(msg.payload.decode())
    except (ValueError, UnicodeDecodeError):
        print("ignoring malformed payload on", msg.topic); return
    if not valid(msg.topic, value):
        print("rejecting impossible reading", msg.topic, value); return
    readings.put((msg.topic, value))

def summarise(client):
    if len(latest) < 2:
        return
    facts = ", ".join(f"{k}={v}" for k, v in sorted(latest.items()))
    prompt = ("Write one sentence briefing a teacher. "
              "Use only these readings, invent nothing: " + facts)
    try:
        # think off: a one-sentence briefing needs no reasoning tokens,
        # and latency here delays the next sensor summary.
        r = requests.post(OLLAMA, timeout=120, json={
            "model": "qwen3.5:4b", "stream": False, "think": False,
            "messages": [{"role": "user", "content": prompt}]})
        text = r.json()["message"]["content"].strip()
    except Exception as exc:
        print("model error:", exc); return
    # Outside home/classroom/#: the bridge never hears itself.
    client.publish("home/briefing/classroom", text, qos=1)
    print("briefing:", text)

def worker(client):
    last = None        # monotonic time of the last briefing
    ready_since = None # when enough readings first arrived
    while True:
        try:
            topic, value = readings.get(timeout=5)
            latest[topic] = value  # deduplicate: newest wins
        except queue.Empty:
            pass
        now = time.monotonic()
        if len(latest) >= 2 and ready_since is None:
            ready_since = now
        due_first = (last is None and ready_since is not None
                     and now - ready_since >= FIRST_DELAY)
        due_next = last is not None and now - last >= INTERVAL
        if due_first or due_next:
            summarise(client)
            last = now

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                     client_id="ai-bridge-1")
client.username_pw_set(USER, PASSWORD)
client.on_connect = on_connect
client.on_message = on_message
client.reconnect_delay_set(min_delay=1, max_delay=60)
client.connect(BROKER, 1883, keepalive=60)
threading.Thread(target=worker, args=(client,),
                 daemon=True).start()
client.loop_forever(retry_first_connection=True)
