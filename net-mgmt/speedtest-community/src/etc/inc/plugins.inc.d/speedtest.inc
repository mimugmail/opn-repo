<?php

/*
 * Copyright (C) 2026
 * SPDX-License-Identifier: BSD-2-Clause
 */

function speedtest_syslog()
{
    return [
        'speedtest' => [
            'facility' => ['speedtest']
        ]
    ];
}

function speedtest_configure()
{
    return [
        'newwanip' => ['speedtest_configure_newwanip:2'],
    ];
}

function speedtest_configure_newwanip($verbose = false, $interfaces = null)
{
    global $config;

    if (!plugins_argument_map($interfaces)) {
        return;
    }

    $shaper = $config['OPNsense']['speedtest']['shaper'] ?? [];
    if (empty($shaper['address'])) {
        return;
    }
    if (is_array($interfaces) && !in_array($shaper['interface'] ?? 'wan', $interfaces)) {
        return;
    }

    service_log('Updating Speedtest shaper exclusion...', $verbose);
    (new \OPNsense\Core\Backend())->configdRun('speedtest syncshaper');
    service_log("done.\n", $verbose);
}
