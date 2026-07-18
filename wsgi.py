import os

from ha_workbench import create_app, socketio

app = create_app()

if __name__ == "__main__":
    socketio.run(
        app,
        host=os.getenv("HA_WORKBENCH_HOST", "0.0.0.0"),
        port=int(os.getenv("HA_WORKBENCH_PORT", "8080")),
        debug=False,
        allow_unsafe_werkzeug=True,
    )
