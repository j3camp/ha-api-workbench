import os

from dotenv import load_dotenv

load_dotenv()

from ha_workbench import create_app, socketio  # noqa: E402

app = create_app()

if __name__ == "__main__":
    socketio.run(
        app,
        host=os.getenv("HA_WORKBENCH_HOST", "0.0.0.0"),
        port=int(os.getenv("HA_WORKBENCH_PORT", "8080")),
        debug=False,
        allow_unsafe_werkzeug=True,
    )
