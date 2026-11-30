<?php

/*
 * Copyright (C) 2026
 * SPDX-License-Identifier: BSD-2-Clause
 */

namespace OPNsense\Speedtest\Migrations;

use OPNsense\Base\BaseModelMigration;

class M1_2_1 extends BaseModelMigration
{
    public function run($model)
    {
        parent::run($model);
        foreach (['ookla', 'ndt7'] as $provider) {
            if ((string)$model->getNodeByReference($provider . 'Consent') !== '1') {
                $model->setNodeByReference($provider . 'Enabled', '0');
            }
        }
    }
}
