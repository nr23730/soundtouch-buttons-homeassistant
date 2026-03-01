from stream_server import app, start_gabbo_thread

if __name__ == "__main__":

    start_gabbo_thread()

    print("MP3 Stream Server startet...")
    print("Streams verfügbar unter:")
    for i in range(1, 7):
        print(f"  http://localhost:5000/stream/{i}")
    print("Status-Übersicht: http://localhost:5000/status")
    print()

    app.run(host="0.0.0.0", port=5000, threaded=True)
