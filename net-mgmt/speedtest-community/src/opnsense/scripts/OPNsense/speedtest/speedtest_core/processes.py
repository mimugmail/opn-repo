# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import json
import queue
import subprocess
import threading
import time
from typing import Callable, Dict, List, Optional

from .errors import ProviderUnavailableError


def stream_json_lines(
    arguments: List[str],
    timeout: int,
    engine: str,
    callback: Optional[Callable[[Dict], None]] = None,
) -> List[Dict]:
    try:
        process = subprocess.Popen(
            arguments,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
    except (FileNotFoundError, OSError) as exc:
        raise ProviderUnavailableError(f"The {engine} engine is unavailable") from exc
    assert process.stdout is not None
    assert process.stderr is not None

    output = queue.Queue()
    errors = []
    invalid = []
    events = []

    def read_stdout() -> None:
        try:
            for line in process.stdout:
                output.put(line)
        finally:
            output.put(None)

    def read_stderr() -> None:
        for line in process.stderr:
            message = line.strip()
            if message:
                errors.append(message)

    stdout_thread = threading.Thread(target=read_stdout, daemon=True)
    stderr_thread = threading.Thread(target=read_stderr, daemon=True)
    stdout_thread.start()
    stderr_thread.start()
    deadline = time.monotonic() + timeout
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(process.args, timeout)
            try:
                line = output.get(timeout=min(0.25, remaining))
            except queue.Empty:
                if process.poll() is not None:
                    continue
                continue
            if line is None:
                break
            try:
                event = json.loads(line)
            except (TypeError, json.JSONDecodeError):
                invalid.append(line.strip())
                continue
            if not isinstance(event, dict):
                continue
            events.append(event)
            if callback is not None:
                callback(event)
        remaining = max(0.1, deadline - time.monotonic())
        returncode = process.wait(timeout=remaining)
    except subprocess.TimeoutExpired as exc:
        process.kill()
        process.wait(timeout=5)
        raise ProviderUnavailableError(f"The {engine} engine timed out") from exc
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        stdout_thread.join(timeout=1)
        stderr_thread.join(timeout=1)

    if returncode != 0:
        detail = errors[-1] if errors else f"exit code {returncode}"
        raise ProviderUnavailableError(f"The {engine} engine failed: {detail}")
    if invalid:
        raise ProviderUnavailableError(
            f"The {engine} engine returned invalid JSON: {invalid[-1]}"
        )
    if not events:
        detail = errors[-1] if errors else invalid[-1] if invalid else "no JSON events"
        raise ProviderUnavailableError(f"The {engine} engine returned no usable JSON: {detail}")
    return events
