<?php

/*
 * Copyright 2021 Miha Kralj
 * Copyright 2026
 * SPDX-License-Identifier: BSD-2-Clause
 */

namespace OPNsense\Speedtest\Api;

use OPNsense\Base\ApiControllerBase;
use OPNsense\Core\Backend;

class ServiceController extends ApiControllerBase
{
    public function versionAction()
    {
        return (new Backend())->configdRun('speedtest version');
    }

    public function providerlistAction()
    {
        return (new Backend())->configdRun('speedtest providers');
    }

    public function aboutAction()
    {
        return (new Backend())->configdRun('speedtest about', false, 30);
    }

    public function serverlistAction($provider = null)
    {
        if ($provider === null) {
            return (new Backend())->configdRun('speedtest serverlist');
        }
        $provider = strtolower(trim((string)$provider));
        if ($provider !== 'all' && !$this->isProviderToken($provider)) {
            return ['error' => sprintf(gettext('%s is not a valid provider'), $provider)];
        }
        return (new Backend())->configdpRun('speedtest serverlist-provider', [$provider]);
    }

    public function runAction($provider = null, $server = null)
    {
        if (!$this->request->isPost()) {
            return $this->postRequired();
        }
        if ($provider === null) {
            return (new Backend())->configdpRun(
                'speedtest run-provider',
                ['auto', 'auto'],
                false,
                300
            );
        }
        $provider = strtolower(trim((string)$provider));
        $server = $server === null ? 'auto' : trim((string)$server);
        if (preg_match('/^\d+$/', $provider) && $server === 'auto') {
            $server = $provider;
            $provider = 'ookla';
        }
        if ($provider !== 'auto' && !$this->isProviderToken($provider)) {
            return ['error' => sprintf(gettext('%s is not a valid provider'), $provider)];
        }
        if ($server === '') {
            $server = 'auto';
        }
        if (!preg_match('/^[0-9a-z_.:-]+$/i', $server)) {
            return ['error' => gettext('The selected server token is invalid')];
        }
        return (new Backend())->configdpRun(
            'speedtest run-provider',
            [$provider, $server],
            false,
            300
        );
    }

    private function isProviderToken(string $provider): bool
    {
        return preg_match('/^[a-z][a-z0-9_-]{0,31}$/', $provider) === 1;
    }

    private function postRequired(): array
    {
        $this->response->setStatusCode(405);
        $this->response->setHeader('Allow', 'POST');
        return ['error' => gettext('A POST request is required')];
    }

    public function showstatAction()
    {
        return (new Backend())->configdRun('speedtest showstat');
    }

    public function statAction()
    {
        return $this->showstatAction();
    }

    public function showlogAction()
    {
        return (new Backend())->configdRun('speedtest showlog');
    }

    public function resultsAction($limit = 1000)
    {
        $limit = (int)$limit;
        if ($limit < 1 || $limit > 10000) {
            return ['error' => gettext('Result limit must be between 1 and 10000')];
        }
        return (new Backend())->configdpRun('speedtest results', [$limit], false, 30);
    }

    public function progressAction()
    {
        return (new Backend())->configdRun('speedtest progress', false, 10);
    }

    public function showrecentAction()
    {
        return (new Backend())->configdRun('speedtest showrecent');
    }

    public function deletelogAction()
    {
        if (!$this->request->isPost()) {
            return $this->postRequired();
        }
        return (new Backend())->configdRun('speedtest deletelog');
    }

    public function installhttpAction()
    {
        return $this->installsocketAction();
    }

    public function installsocketAction()
    {
        if (!$this->request->isPost()) {
            return $this->postRequired();
        }
        return (new Backend())->configdRun('speedtest install-socket', false, 300);
    }

    public function installproviderAction($provider)
    {
        if (!$this->request->isPost()) {
            return $this->postRequired();
        }
        $provider = strtolower(trim((string)$provider));
        $dependency = $this->providerDependency($provider);
        if ($dependency === null || empty($dependency['installRequired'])) {
            return ['error' => gettext('Enable the provider before installing its required dependency.')];
        }
        return (new Backend())->configdpRun(
            'speedtest install-provider',
            [$dependency['installProvider']],
            false,
            300
        );
    }

    public function removeproviderAction($provider)
    {
        if (!$this->request->isPost()) {
            return $this->postRequired();
        }
        $provider = strtolower(trim((string)$provider));
        $dependency = $this->providerDependency($provider);
        if ($dependency === null || empty($dependency['removeAllowed'])) {
            return ['error' => gettext('Disable the provider before removing an unused, Speedtest-installed dependency.')];
        }
        return (new Backend())->configdpRun(
            'speedtest remove-provider',
            ['remove-' . $dependency['installProvider']],
            false,
            300
        );
    }

    private function providerDependency(string $provider): ?array
    {
        if (!$this->isProviderToken($provider)) {
            return null;
        }
        $payload = json_decode(
            trim((new Backend())->configdRun('speedtest providers')),
            true
        );
        foreach (($payload['providers'] ?? []) as $status) {
            if (
                strtolower((string)($status['id'] ?? '')) === $provider &&
                !empty($status['dependency']['installProvider'])
            ) {
                return $status['dependency'];
            }
        }
        return null;
    }

}
