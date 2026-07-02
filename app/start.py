"""Launch Streamlit using the Databricks Apps runtime port."""

from __future__ import annotations

import os
import subprocess
import sys

port = os.environ.get("DATABRICKS_APP_PORT", "8501")

subprocess.run(
    [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "app.py",
        "--server.port",
        port,
        "--server.address",
        "0.0.0.0",
        "--server.headless",
        "true",
    ],
    check=True,
)
