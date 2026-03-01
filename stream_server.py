import threading
import struct
import os
import requests
from flask import Flask, Response, request

app = Flask(__name__)

active_clients: dict[int, set] = {i: set() for i in range(1, 7)}
lock = threading.Lock()

NUM_STREAMS = 6
STREAM_IDS = list(range(1, NUM_STREAMS + 1))

HA_URL = os.environ["HA_URL"]
HA_TOKEN = os.environ["HA_TOKEN"]
HA_ENTITY_PREFIX = os.environ["HA_ENTITY_PREFIX"]

HEADERS = {
    "Authorization": f"Bearer {HA_TOKEN}",
    "Content-Type": "application/json"
}

def on_stream_activated(stream_id: int, client_ip: str):
    """Wird aufgerufen, wenn ein Client einen Stream öffnet."""
    entity_id = f"{HA_ENTITY_PREFIX}{stream_id}"
    response = requests.post(
        f"{HA_URL}/api/services/scene/turn_on",
        headers=HEADERS,
        json={"entity_id": entity_id}
    )

    if response.status_code == 200:
        print(f"✔ Szene '{entity_id}' wurde ausgelöst.")
    else:
        print(f"✘ Fehler {response.status_code}: {response.text}")

def generate_silent_mp3(stream_id: int, client_id: str):
    """
    Generator: Sendet fortlaufend stille MP3-Frames.
    Ein stiller MP3-Frame (MPEG1, Layer3, 128kbps, 44100Hz) ist ~417 Bytes.
    """
    # Minimaler stiller MP3-Frame (MPEG1 Layer3, 128kbps, 44.1kHz, Stereo)
    # Header: 0xFFFB9000 = sync + MPEG1 + Layer3 + 128kbps + 44100Hz + Stereo
    mp3_header = bytes([0xFF, 0xFB, 0x90, 0x00])
    # Frame-Body mit Nullen auffüllen (Framegröße = 417 Bytes bei 128kbps/44.1kHz)
    frame_size = 417
    silent_frame = mp3_header + bytes(frame_size - len(mp3_header))

    with lock:
        active_clients[stream_id].add(client_id)
        is_first = len(active_clients[stream_id]) == 1

    if is_first and not os.environ["SETUP"] == "true":
        on_stream_activated(stream_id, client_id)

    try:
        while True:
            yield silent_frame
            # ~26ms pro Frame (1 Frame = 1152 Samples @ 44100Hz)
            import time
            time.sleep(1152 / 44100)
    except GeneratorExit:
        pass
    finally:
        with lock:
            active_clients[stream_id].discard(client_id)
            remaining = len(active_clients[stream_id])

        if remaining == 0:
            print(f"[INFO] Stream {stream_id} hat keine Zuhörer mehr.")


def make_stream_route(stream_id: int):
    def stream_route():
        client_id = request.remote_addr
        print(f"[CONNECT] Client {client_id} → Stream {stream_id}")
        return Response(
            generate_silent_mp3(stream_id, client_id),
            mimetype="audio/mpeg",
            headers={
                "Cache-Control": "no-cache",
                "X-Stream-ID": str(stream_id),
            }
        )
    stream_route.__name__ = f"stream_{stream_id}"
    return stream_route


# Alle 6 Routen dynamisch registrieren
for sid in STREAM_IDS:
    app.add_url_rule(f"/stream/{sid}", view_func=make_stream_route(sid))


@app.route("/status")
def status():
    """Zeigt an, welche Streams aktiv sind."""
    info = {
        f"stream_{sid}": {
            "active": len(active_clients[sid]) > 0,
            "client_count": len(active_clients[sid]),
            "clients": list(active_clients[sid])
        }
        for sid in STREAM_IDS
    }
    return info
