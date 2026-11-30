// Copyright (C) 2026
// SPDX-License-Identifier: BSD-2-Clause

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const template = fs.readFileSync(path.join(
    __dirname, '../src/opnsense/mvc/app/views/OPNsense/Speedtest/index.volt'
), 'utf8');
const script = template.match(/<script>([\s\S]+)<\/script>/)[1];

function openView(reducedMotion = false) {
    const nodes = new Map();
    const requests = new Map();
    const frames = new Map();
    let frameId = 0;
    const $ = (selector) => {
        if (!nodes.has(selector)) {
            const node = {
                value: '',
                text(value) {
                    if (value === undefined) {
                        return this.value;
                    }
                    this.value = String(value);
                    return this;
                },
                hasClass: () => false
            };
            for (const method of [
                'hide', 'show', 'toggle', 'attr', 'prop', 'css', 'removeClass', 'toggleClass',
                'empty', 'each', 'ready'
            ]) {
                node[method] = () => node;
            }
            nodes.set(selector, node);
        }
        return nodes.get(selector);
    };
    const context = vm.createContext({
        $,
        document: {},
        window: {matchMedia: () => ({matches: reducedMotion})},
        performance: {now: () => 0},
        setInterval: () => 1,
        clearInterval() {},
        requestAnimationFrame(callback) {
            frames.set(++frameId, callback);
            return frameId;
        },
        cancelAnimationFrame: (id) => frames.delete(id),
        ajaxCall: (url, _data, callback) => requests.set(url, callback)
    });
    vm.runInContext(script, context);
    return {
        run: (source) => vm.runInContext(source, context),
        text: (selector) => $(selector).text(),
        respond: (url, payload) => requests.get('/api/speedtest/service/' + url)(payload, 'success'),
        frame(time) {
            const scheduled = [...frames.values()];
            frames.clear();
            scheduled.forEach((callback) => callback(time));
        },
        frames
    };
}

test('waiting and invalid samples do not move a meter or show a zero reading', () => {
    const view = openView();
    view.run(`speedtestResetGauges('Waiting');
        speedtestRenderProgress({
            active: true, phase: 'measuring-download', latency: null,
            samples: [{direction: 'download', mbps: null}]
        });`);
    assert.equal(view.text('#dlspeed'), '\u2014');
    assert.equal(view.text('#latency'), '\u2014');
    assert.equal(view.frames.size, 0);
});

test('streamed readings animate, but the run response owns the final totals', () => {
    const view = openView();
    view.run(`speedtestProviders = [{enabled: true, available: true}];
        speedtestRun('auto', 'auto');
        speedtestRenderProgress({
            active: true, phase: 'measuring-download',
            samples: [{direction: 'download', mbps: 100}]
        });
        speedtestPollProgress();`);
    const data = {
        active: true,
        phase: 'measuring-download',
        samples: [{direction: 'download', mbps: 250}]
    };
    view.respond('progress', data);
    view.frame(200);
    assert.ok(Number(view.text('#dlspeed')) > 100 && Number(view.text('#dlspeed')) < 250);
    view.run('speedtestPollProgress();');

    view.respond('run/auto/auto', {
        provider: 'cloudflare', download: 215.32, upload: 48.21, latency: 8.9, samples: data.samples
    });
    view.respond('progress', data);
    view.frame(450);
    assert.equal(view.text('#dlspeed'), '215.32');
    assert.equal(view.text('#ulspeed'), '48.21');
    assert.equal(view.text('#latency'), '8.90');
    assert.equal(view.frames.size, 0);
});

test('reduced motion presents the latest reading without scheduling an animation', () => {
    const view = openView(true);
    view.run(`speedtestSetGauge('latency', 8, true);
        speedtestSetGauge('latency', 16, true);`);
    assert.equal(view.text('#latency'), '16.00');
    assert.equal(view.frames.size, 0);
});
