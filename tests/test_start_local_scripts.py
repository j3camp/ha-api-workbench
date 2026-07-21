from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GIT_BASH = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git" / "bin" / "bash.exe"


def _run(
    *command: str,
    cwd: Path = ROOT,
    env=None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        check=False,
        text=True,
    )


@pytest.mark.skipif(os.name == "nt" or shutil.which("bash") is None, reason="requires Bash")
@pytest.mark.parametrize("option", ["-h", "--help"])
def test_shell_help_does_not_bootstrap(option):
    result = _run("bash", "start-local.sh", option)

    assert result.returncode == 0
    assert "Usage: ./start-local.sh" in result.stdout
    assert "Creating virtual environment" not in result.stdout


@pytest.mark.skipif(os.name == "nt" or shutil.which("bash") is None, reason="requires Bash")
def test_shell_rejects_unknown_option():
    result = _run("bash", "start-local.sh", "--unknown")

    assert result.returncode == 2
    assert "Unknown option: --unknown" in result.stderr
    assert "Usage: ./start-local.sh" in result.stderr


@pytest.mark.skipif(os.name != "nt", reason="requires cmd.exe")
@pytest.mark.parametrize("option", ["-h", "--help"])
def test_batch_help_does_not_bootstrap(option):
    result = _run("cmd.exe", "/d", "/c", "start-local.bat", option)

    assert result.returncode == 0
    assert "Usage: start-local.bat" in result.stdout
    assert "Creating virtual environment" not in result.stdout


@pytest.mark.skipif(os.name != "nt", reason="requires cmd.exe")
def test_batch_rejects_unknown_option():
    result = _run("cmd.exe", "/d", "/c", "start-local.bat", "--unknown")

    assert result.returncode != 0
    assert "Unknown option: --unknown" in result.stderr
    assert "Usage: start-local.bat" in result.stderr


def test_setup_only_recreates_unusable_virtual_environment(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    shutil.copy2(ROOT / ".env.example", project / ".env.example")

    if os.name == "nt":
        shutil.copy2(ROOT / "start-local.bat", project / "start-local.bat")
        venv_python = project / ".venv" / "Scripts" / "python.exe"
        command = ("cmd.exe", "/d", "/c", "start-local.bat", "--setup-only")
    else:
        shutil.copy2(ROOT / "start-local.sh", project / "start-local.sh")
        venv_python = project / ".venv" / "bin" / "python"
        command = ("bash", "start-local.sh", "--setup-only")

    venv_python.parent.mkdir(parents=True)
    (project / ".venv" / "pyvenv.cfg").write_text("home = missing\n", encoding="utf-8")
    if os.name == "nt":
        shutil.copy2(Path(os.environ["SystemRoot"]) / "System32" / "where.exe", venv_python)
    else:
        venv_python.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        venv_python.chmod(0o755)

    fake_modules = tmp_path / "fake-modules"
    fake_modules.mkdir()
    for module in ("flask", "flask_socketio", "httpx", "dotenv", "websocket", "ha_workbench"):
        (fake_modules / f"{module}.py").write_text("", encoding="utf-8")

    env = os.environ.copy()
    env["PYTHONPATH"] = str(fake_modules)
    result = _run(*command, cwd=project, env=env)

    assert result.returncode == 0, result.stderr
    assert "Recreating unusable virtual environment" in result.stdout
    assert "Local environment is ready." in result.stdout
    assert (project / ".env").read_bytes() == (project / ".env.example").read_bytes()
    version_check = subprocess.run(
        [str(venv_python), "-c", "import sys; assert sys.version_info >= (3, 9)"],
        check=False,
    )
    assert version_check.returncode == 0


def test_setup_refuses_to_clear_unrecognized_venv_directory(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    unrecognized_venv = project / ".venv"
    unrecognized_venv.mkdir()
    sentinel = unrecognized_venv / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")

    if os.name == "nt":
        shutil.copy2(ROOT / "start-local.bat", project / "start-local.bat")
        command = ("cmd.exe", "/d", "/c", "start-local.bat", "--setup-only")
    else:
        shutil.copy2(ROOT / "start-local.sh", project / "start-local.sh")
        command = ("bash", "start-local.sh", "--setup-only")

    result = _run(*command, cwd=project)

    assert result.returncode != 0
    assert "is not a recognizable virtual environment" in result.stderr
    assert sentinel.read_text(encoding="utf-8") == "keep"


@pytest.mark.skipif(os.name != "nt" or not GIT_BASH.exists(), reason="requires Git Bash")
def test_shell_accepts_windows_virtual_environment_layout(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    shutil.copy2(ROOT / "start-local.sh", project / "start-local.sh")
    shutil.copy2(ROOT / ".env.example", project / ".env.example")

    fake_modules = tmp_path / "fake-modules"
    fake_modules.mkdir()
    for module in ("flask", "flask_socketio", "httpx", "dotenv", "websocket", "ha_workbench"):
        (fake_modules / f"{module}.py").write_text("", encoding="utf-8")

    env = os.environ.copy()
    env["PYTHONPATH"] = str(fake_modules)
    result = _run(str(GIT_BASH), "start-local.sh", "--setup-only", cwd=project, env=env)

    assert result.returncode == 0, result.stderr
    assert (project / ".venv" / "Scripts" / "python.exe").is_file()
    assert "Creating virtual environment" in result.stdout
    assert "Local environment is ready." in result.stdout
    assert "virtual environment was created but its Python is not usable" not in result.stderr
