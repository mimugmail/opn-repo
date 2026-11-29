# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import syslog


def write(message: str, priority: int = syslog.LOG_INFO) -> None:
    syslog.openlog("speedtest", syslog.LOG_PID, syslog.LOG_LOCAL4)
    try:
        syslog.syslog(priority, message.replace("\n", " "))
    finally:
        syslog.closelog()
