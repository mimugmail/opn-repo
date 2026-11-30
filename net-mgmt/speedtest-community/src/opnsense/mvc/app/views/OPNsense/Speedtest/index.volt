{#
 * Copyright 2021 Miha Kralj
 * Copyright 2026
 * SPDX-License-Identifier: BSD-2-Clause
#}

<style>
    .opn-speedtest {
        --opn-speedtest-orange: #C03E14;
        --opn-speedtest-green: #5cb85c;
        --opn-speedtest-rule: rgba(110, 110, 110, 0.28);
    }
    .opn-speedtest details > summary {
        display: list-item;
        list-style: disclosure-closed inside;
    }
    .opn-speedtest details[open] > summary {
        list-style-type: disclosure-open;
    }
    .opn-speedtest-header {
        display: flex;
        align-items: center;
        gap: 1.25rem;
        padding: 0.5rem 0 1.25rem;
    }
    .opn-speedtest-mark {
        flex: 0 0 4.75rem;
        width: 4.75rem;
        color: var(--opn-speedtest-orange);
        font-size: 4rem;
        line-height: 1;
        text-align: center;
    }
    .opn-speedtest-heading h2 {
        margin: 0 0 0.25rem;
    }
    .opn-speedtest-heading p {
        max-width: 70ch;
        margin: 0;
        color: inherit;
        opacity: 0.78;
    }
    .opn-speedtest-stats {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        margin-bottom: 1.25rem;
        border-top: 1px solid var(--opn-speedtest-rule);
        border-bottom: 1px solid var(--opn-speedtest-rule);
    }
    .opn-speedtest-stat {
        min-width: 0;
        padding: 1rem 1.25rem;
        border-right: 1px solid var(--opn-speedtest-rule);
    }
    .opn-speedtest-stat:last-child {
        border-right: 0;
    }
    .opn-speedtest-stat strong {
        display: block;
        overflow-wrap: anywhere;
        font-size: 1.35rem;
        font-variant-numeric: tabular-nums;
    }
    .opn-speedtest-stat span,
    .opn-speedtest-stat small {
        display: block;
        opacity: 0.72;
    }
    .opn-speedtest-stat span {
        margin-top: 0.2rem;
        font-weight: 600;
    }
    .opn-speedtest-controls {
        padding: 1rem;
    }
    .opn-provider-table {
        margin-bottom: 0.55rem;
    }
    .opn-provider-table td {
        vertical-align: middle;
        overflow-wrap: anywhere;
    }
    .opn-provider-table .provider-name {
        min-width: 10rem;
    }
    .opn-provider-table .provider-name strong,
    .opn-provider-table .provider-name small {
        display: block;
    }
    .opn-provider-table .provider-name small {
        margin-top: 0.15rem;
        opacity: 0.7;
    }
    .opn-provider-capability {
        display: inline-block;
        margin: 0 0.35rem 0.25rem 0;
        padding: 0.1rem 0.35rem;
        border: 1px solid var(--opn-speedtest-rule);
        border-radius: 3px;
        font-size: 0.85rem;
    }
    .opn-provider-switch {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        margin: 0;
        white-space: nowrap;
    }
    .opn-provider-switch input {
        margin: 0;
    }
    .opn-provider-facts {
        max-width: 36rem;
    }
    .opn-provider-facts summary {
        cursor: pointer;
        color: inherit;
        opacity: 0.78;
    }
    .opn-provider-facts dl {
        display: grid;
        grid-template-columns: 7rem minmax(0, 1fr);
        gap: 0.25rem 0.65rem;
        margin: 0.55rem 0 0;
    }
    .opn-provider-facts dt,
    .opn-provider-facts dd {
        margin: 0;
    }
    .opn-provider-facts dt {
        opacity: 0.68;
    }
    .opn-provider-facts dd {
        overflow-wrap: anywhere;
    }
    .opn-phase-track {
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 0.25rem;
        margin: 0.75rem 0 0;
        padding: 0;
        list-style: none;
    }
    .opn-phase-track li {
        display: flex;
        align-items: center;
        gap: 0.45rem;
        min-width: 0;
        padding: 0.35rem 0.45rem;
        border-bottom: 2px solid var(--opn-speedtest-rule);
        opacity: 0.55;
    }
    .opn-phase-track i {
        width: 0.7rem;
        height: 0.7rem;
        flex: 0 0 auto;
        border: 2px solid currentColor;
        border-radius: 50%;
    }
    .opn-phase-track li.is-active {
        border-bottom-color: var(--opn-speedtest-orange);
        opacity: 1;
        font-weight: 600;
    }
    .opn-phase-track li.is-active i {
        background: var(--opn-speedtest-orange);
        border-color: var(--opn-speedtest-orange);
        animation: opn-speedtest-pulse 700ms ease-in-out infinite alternate;
    }
    .opn-phase-track li.is-complete {
        border-bottom-color: var(--opn-speedtest-green);
        opacity: 0.88;
    }
    .opn-phase-track li.is-complete i {
        background: var(--opn-speedtest-green);
        border-color: var(--opn-speedtest-green);
    }
    .opn-provider-settings {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        border-top: 1px solid var(--opn-speedtest-rule);
    }
    .opn-provider-settings section {
        min-width: 0;
        padding: 1rem 1.25rem;
        border-bottom: 1px solid var(--opn-speedtest-rule);
    }
    .opn-provider-settings section:nth-child(odd) {
        border-right: 1px solid var(--opn-speedtest-rule);
    }
    .opn-provider-settings h3 {
        margin: 0 0 0.25rem;
        font-size: 1.2rem;
    }
    .opn-provider-settings .provider-subtitle {
        min-height: 2.6rem;
        margin-bottom: 0.75rem;
        opacity: 0.72;
    }
    .opn-provider-links {
        min-height: 2rem;
        margin-bottom: 0.5rem;
    }
    .opn-provider-links a {
        margin-right: 0.75rem;
    }
    .opn-provider-save {
        margin-top: 0.75rem;
    }
    .opn-provider-feedback {
        margin-top: 0.75rem;
    }
    .opn-settings-surface {
        padding: 0 1rem 1rem;
    }
    .opn-catalog-actions {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        margin: 0.75rem 0;
    }
    .opn-catalog-policy {
        max-width: 72ch;
        margin: 0;
    }
    .opn-schedule-strip {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        margin: 0.75rem 0;
        padding: 0.75rem 1rem;
        border-top: 1px solid var(--opn-speedtest-rule);
        border-bottom: 1px solid var(--opn-speedtest-rule);
    }
    .opn-schedule-strip code {
        display: inline-block;
        margin-top: 0.2rem;
    }
    .opn-overview-primary {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1.75rem;
        padding: 0.75rem 0 1.25rem;
    }
    .opn-overview-primary h3 {
        margin: 0 0 0.25rem;
        font-size: 1.6rem;
    }
    .opn-overview-primary p {
        max-width: 58ch;
        margin: 0;
    }
    #reportAct {
        min-height: 44px;
        padding: 0.65em 1.2em;
        font-weight: 700;
        white-space: normal;
    }
    .opn-run-options-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr)) auto;
        align-items: end;
        gap: 0.75rem;
        padding-bottom: 0.85rem;
    }
    .opn-run-status {
        margin-top: 1.25rem;
    }
    .opn-run-status-head {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 1rem;
    }
    .opn-run-status .progress {
        height: 0.45rem;
        margin: 0.65rem 0 0.25rem;
    }
    #speedtest-live-chart,
    .opn-result-timeline svg {
        display: block;
        width: 100%;
        height: 7.5rem;
    }
    .opn-live-chart-grid,
    .opn-result-chart-grid {
        stroke: var(--opn-speedtest-rule);
        stroke-width: 1;
    }
    .opn-live-chart-line {
        fill: none;
        stroke-width: 3;
        stroke-linecap: round;
        stroke-linejoin: round;
    }
    #opn-live-download,
    #opn-result-download {
        stroke: var(--opn-speedtest-orange);
    }
    #opn-live-upload,
    #opn-result-upload {
        stroke: var(--opn-speedtest-green);
    }
    .opn-gauge-panel {
        padding: 1.5rem 0 1.25rem;
        border-top: 1px solid var(--opn-speedtest-rule);
        border-bottom: 1px solid var(--opn-speedtest-rule);
    }
    .opn-gauge-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }
    .opn-gauge {
        --opn-gauge-accent: #c94b22;
        min-width: 0;
        padding: 0 1.1rem;
        text-align: center;
        border-right: 1px solid var(--opn-speedtest-rule);
    }
    .opn-gauge[data-gauge="upload"] {
        --opn-gauge-accent: #408450;
    }
    .opn-gauge[data-gauge="latency"] {
        --opn-gauge-accent: #447a9f;
    }
    .opn-gauge:last-child {
        border-right: 0;
    }
    .opn-gauge svg {
        display: block;
        width: 100%;
        max-width: 22rem;
        height: auto;
        margin: 0 auto;
    }
    .opn-gauge-track,
    .opn-gauge-arc {
        fill: none;
        stroke-width: 8;
        stroke-linecap: round;
    }
    .opn-gauge-track {
        stroke: currentColor;
        opacity: 0.2;
    }
    .opn-gauge-arc {
        stroke: var(--opn-gauge-accent);
        stroke-dasharray: 0 200;
        transition: stroke-dasharray 400ms cubic-bezier(0.16, 1, 0.3, 1);
    }
    .opn-gauge-ticks {
        fill: none;
        stroke: currentColor;
        stroke-width: 2;
        stroke-linecap: round;
        opacity: 0.4;
    }
    .opn-gauge-marker {
        fill: var(--opn-gauge-accent);
        transform-origin: 110px 104px;
        transition: transform 400ms cubic-bezier(0.16, 1, 0.3, 1);
    }
    .opn-gauge-value {
        fill: currentColor;
        font-size: 32px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
    }
    .opn-gauge-unit,
    .opn-gauge-scale {
        fill: currentColor;
        font-size: 13px;
    }
    .opn-gauge:not(.has-reading) .opn-gauge-arc,
    .opn-gauge:not(.has-reading) .opn-gauge-marker,
    .opn-gauge:not(.has-reading) .opn-gauge-scale {
        visibility: hidden;
    }
    .opn-gauge-name {
        margin: 0.35rem 0 0.15rem;
        font-size: 1.4rem;
        font-weight: 600;
    }
    .opn-gauge-detail {
        min-height: 1.5em;
        font-size: 0.95em;
    }
    .opn-gauge.is-measuring .opn-gauge-track {
        stroke: var(--opn-gauge-accent);
        animation: opn-speedtest-pulse 800ms ease-in-out infinite alternate;
    }
    @keyframes opn-speedtest-pulse {
        from { opacity: 0.24; }
        to { opacity: 0.55; }
    }
    @media (prefers-reduced-motion: reduce) {
        .opn-gauge.is-measuring .opn-gauge-track,
        .opn-phase-track li.is-active i,
        .opn-speedtest-controls .progress-bar,
        #reportAct i {
            animation: none;
        }
        .opn-gauge-arc,
        .opn-gauge-marker,
        .opn-speedtest-controls .progress-bar {
            transition: none;
        }
    }
    .opn-run-summary {
        margin: 1rem 0 0;
        overflow-wrap: anywhere;
    }
    .opn-result-details-panel {
        margin-top: 0.75rem;
        border-top: 1px solid var(--opn-speedtest-rule);
    }
    .opn-result-details-panel > summary {
        padding: 0.7rem 0;
        cursor: pointer;
        font-weight: 600;
    }
    .opn-result-details {
        display: grid;
        grid-template-columns: minmax(9rem, 24%) minmax(0, 1fr);
        gap: 0.45rem 1rem;
        margin: 0;
        padding-bottom: 0.75rem;
    }
    .opn-result-details dt,
    .opn-result-details dd {
        margin: 0;
        overflow-wrap: anywhere;
    }
    .opn-selection-evidence {
        margin-top: 1rem;
        padding: 1rem 0;
        border-top: 1px solid var(--opn-speedtest-rule);
    }
    .opn-selection-evidence h4 {
        margin: 0 0 0.6rem;
    }
    .opn-selection-evidence p {
        max-width: 70ch;
    }
    .opn-selection-evidence summary {
        cursor: pointer;
        font-weight: 600;
    }
    .opn-probe-plot {
        margin: 1rem 0;
    }
    .opn-probe-plot svg {
        display: block;
        width: 100%;
        max-width: 36rem;
    }
    .opn-probe-plot text {
        fill: currentColor;
        font-size: 13px;
    }
    .opn-probe-plot figcaption {
        font-weight: 600;
    }
    .opn-probe-line {
        fill: none;
        stroke: var(--opn-speedtest-orange);
        stroke-width: 2.5;
    }
    .opn-probe-line.is-comparison {
        stroke: currentColor;
        stroke-dasharray: 4 3;
    }
    .opn-probe-legend {
        margin: 0.4rem 0 0;
        padding: 0;
        list-style: none;
    }
    .opn-probe-legend li {
        overflow-wrap: anywhere;
    }
    .opn-probe-legend li::before {
        display: inline-block;
        width: 1.4rem;
        margin-right: 0.5rem;
        border-top: 2px solid var(--opn-speedtest-orange);
        vertical-align: middle;
        content: "";
    }
    .opn-probe-legend li + li::before {
        border-top: 2px dashed currentColor;
    }
    .opn-selection-evidence a,
    #speedtest-result-fields a {
        color: inherit;
        text-decoration: underline;
        overflow-wrap: anywhere;
    }
    .opn-probe-group {
        max-width: 76rem;
        margin-top: 1rem;
    }
    .opn-probe-group h5 {
        margin: 0 0 0.5rem;
        font-size: 1.4rem;
        font-weight: 600;
    }
    .opn-probe-group ul {
        padding-inline-start: 1.9rem;
        margin-bottom: 0;
        list-style: disc;
    }
    .opn-probe-group li + li {
        margin-top: 0.65rem;
    }
    .opn-probe-meta {
        overflow-wrap: anywhere;
        font-variant-numeric: tabular-nums;
    }
    .opn-result-client-meta {
        display: block;
        margin-top: 0.2rem;
        opacity: 0.72;
    }
    .opn-history {
        padding: 1rem 1.25rem 0.5rem;
    }
    .opn-history-heading {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 0.35rem;
    }
    .opn-history svg {
        display: block;
        width: 100%;
        height: 11rem;
    }
    .opn-history-grid {
        stroke: var(--opn-speedtest-rule);
        stroke-width: 1;
    }
    .opn-history-line {
        fill: none;
        stroke-width: 3;
        stroke-linecap: round;
        stroke-linejoin: round;
    }
    #opn-history-download {
        stroke: var(--opn-speedtest-orange);
    }
    #opn-history-upload {
        stroke: var(--opn-speedtest-green);
    }
    .opn-history-label {
        fill: currentColor;
        font-size: 12px;
        opacity: 0.64;
    }
    .opn-history-legend span {
        display: inline-flex;
        align-items: center;
        margin-right: 1rem;
    }
    .opn-history-legend i {
        width: 1.5rem;
        height: 0.22rem;
        margin-right: 0.4rem;
        background: var(--opn-speedtest-orange);
    }
    .opn-history-legend .upload {
        background: var(--opn-speedtest-green);
    }
    .opn-results-toolbar {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 0.75rem;
    }
    .opn-results-toolbar .form-control {
        min-width: 18rem;
    }
    .opn-results-table tbody tr {
        cursor: pointer;
    }
    .opn-results-table tbody tr.is-selected,
    .opn-results-table tbody tr:hover {
        background: rgba(192, 62, 20, 0.08);
    }
    .opn-result-inspector {
        margin-top: 1rem;
        padding-top: 1rem;
        border-top: 1px solid var(--opn-speedtest-rule);
    }
    .opn-result-inspector-grid {
        display: grid;
        grid-template-columns: minmax(0, 1.1fr) minmax(18rem, 1fr);
        gap: 1.5rem;
    }
    .opn-result-field {
        display: grid;
        grid-template-columns: 10rem minmax(0, 1fr);
        gap: 0.35rem 0.75rem;
        margin-bottom: 0.25rem;
    }
    .opn-result-field dt {
        margin: 0;
        opacity: 0.7;
    }
    .opn-result-field dd {
        margin: 0;
        overflow-wrap: anywhere;
    }
    .opn-about-summary {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0;
        margin-bottom: 1rem;
        border-top: 1px solid var(--opn-speedtest-rule);
        border-bottom: 1px solid var(--opn-speedtest-rule);
    }
    .opn-about-summary > div {
        padding: 0.8rem 1rem;
        border-right: 1px solid var(--opn-speedtest-rule);
    }
    .opn-about-summary > div:last-child {
        border-right: 0;
    }
    .opn-about-summary strong,
    .opn-about-summary span {
        display: block;
    }
    .opn-about-dependencies td {
        vertical-align: middle;
        overflow-wrap: anywhere;
    }
    @media (max-width: 767px) {
        .opn-speedtest-header {
            align-items: flex-start;
        }
        .opn-speedtest-mark {
            flex-basis: 3.8rem;
            width: 3.8rem;
            height: 3.8rem;
        }
        .opn-speedtest-stats {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .opn-speedtest-stat:nth-child(2) {
            border-right: 0;
        }
        .opn-speedtest-stat:nth-child(-n+2) {
            border-bottom: 1px solid var(--opn-speedtest-rule);
        }
        .opn-gauge-grid {
            grid-template-columns: 1fr;
        }
        .opn-overview-primary {
            align-items: stretch;
            flex-direction: column;
        }
        #reportAct {
            width: 100%;
        }
        .opn-run-options-grid {
            grid-template-columns: 1fr;
        }
        .opn-gauge {
            padding: 0.5rem 0;
            border-right: 0;
            border-bottom: 1px solid var(--opn-speedtest-rule);
        }
        .opn-gauge:last-child {
            border-bottom: 0;
        }
        .opn-history-heading {
            align-items: flex-start;
            flex-direction: column;
        }
        .opn-results-toolbar,
        .opn-run-status-head,
        .opn-result-inspector-grid {
            display: block;
        }
        .opn-results-toolbar .form-control {
            min-width: 0;
            margin-bottom: 0.5rem;
        }
        .opn-result-field {
            grid-template-columns: 8rem minmax(0, 1fr);
        }
        .opn-about-summary {
            grid-template-columns: 1fr;
        }
        .opn-about-summary > div {
            border-right: 0;
            border-bottom: 1px solid var(--opn-speedtest-rule);
        }
        .opn-about-summary > div:last-child {
            border-bottom: 0;
        }
        .opn-phase-track {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .opn-provider-settings {
            grid-template-columns: 1fr;
        }
        .opn-provider-settings section:nth-child(odd) {
            border-right: 0;
        }
        .opn-catalog-actions {
            align-items: flex-start;
            flex-direction: column;
        }
        .opn-schedule-strip {
            align-items: flex-start;
            flex-direction: column;
        }
    }
    .opn-shaper-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.75rem;
        margin-top: 1rem;
    }
    .opn-shaper-status {
        margin-top: 1rem;
    }
    .opn-shaper-summary {
        display: grid;
        grid-template-columns: minmax(12rem, 1fr) minmax(12rem, 2fr);
        gap: 1rem;
        margin: 1rem 0;
    }
    .opn-shaper-summary > div {
        padding: 0.75rem 1rem;
        border: 1px solid var(--opn-speedtest-rule);
        border-radius: 6px;
    }
    .opn-shaper-summary span,
    .opn-shaper-summary small {
        display: block;
    }
    .opn-shaper-history th,
    .opn-shaper-history td {
        vertical-align: top;
    }
    .opn-settings-tabs {
        margin-bottom: 1.5rem;
    }
    .opn-settings-content > .tab-pane {
        padding-top: 0.25rem;
    }
</style>

<div class="opn-speedtest">
    <div class="opn-speedtest-header">
        <i class="fa fa-tachometer-alt fa-fw opn-speedtest-mark" aria-hidden="true"></i>
        <div class="opn-speedtest-heading">
            <h2>{{ lang._('Speedtest') }}</h2>
            <p>
                {{ lang._('Measure WAN throughput, latency, and target health using the enabled measurement networks and your own custom targets.') }}
            </p>
        </div>
    </div>

    <ul class="nav nav-tabs" data-tabs="tabs" id="speedtest-tabs">
        <li class="active"><a data-toggle="tab" href="#speedtest-run">{{ lang._('Overview') }}</a></li>
        <li><a data-toggle="tab" href="#speedtest-results-history">{{ lang._('Results') }}</a></li>
        <li><a data-toggle="tab" href="#speedtest-settings">{{ lang._('Settings') }}</a></li>
    </ul>

    <div class="tab-content content-box">
        <div class="tab-pane fade in active" id="speedtest-run">
            <section class="opn-speedtest-controls" aria-labelledby="speedtest-run-heading">
                <div class="opn-overview-primary">
                    <div>
                        <h3 id="speedtest-run-heading">{{ lang._('Measure your connection') }}</h3>
                        <p>{{ lang._('Run an automatic test from this firewall. The test can briefly use your full connection.') }}</p>
                    </div>
                    <button class="btn btn-primary" id="reportAct" type="button" disabled>
                        <i class="fa fa-play" id="reportAct_icon" aria-hidden="true"></i>
                        <span id="reportAct_label">{{ lang._('Start speed test') }}</span>
                    </button>
                </div>
                <div class="alert alert-info" id="speedtest-provider-loading" role="status">
                    {{ lang._('Loading enabled measurement sources...') }}
                </div>
                <div class="alert alert-danger" id="speedtest-error" role="alert" style="display:none"></div>
                <div class="opn-gauge-panel">
                    <div class="opn-gauge-grid">
                        {% for meter in [
                            ['kind':'download', 'valueId':'dlspeed', 'label':lang._('Download'), 'unit':'Mbps'],
                            ['kind':'upload', 'valueId':'ulspeed', 'label':lang._('Upload'), 'unit':'Mbps'],
                            ['kind':'latency', 'valueId':'latency', 'label':lang._('Latency'), 'unit':'ms']
                        ] %}
                            <div class="opn-gauge" data-gauge="{{ meter['kind'] }}" role="group"
                                 aria-labelledby="{{ meter['kind'] }}-gauge-name">
                                <svg viewBox="0 0 220 132" aria-hidden="true">
                                    <path class="opn-gauge-track" d="M28 104A82 82 0 0 1 192 104"/>
                                    <path class="opn-gauge-arc" id="{{ meter['kind'] }}-gauge-arc"
                                          pathLength="100" d="M28 104A82 82 0 0 1 192 104"/>
                                    <path class="opn-gauge-ticks"
                                          d="M40 104h7M61 51l5 5M110 35v7M159 51l-5 5M180 104h-7"/>
                                    <circle class="opn-gauge-marker" id="{{ meter['kind'] }}-gauge-marker"
                                            cx="28" cy="104" r="6"/>
                                    <text x="110" y="82" text-anchor="middle" class="opn-gauge-value"
                                          id="{{ meter['valueId'] }}">&#8212;</text>
                                    <text x="110" y="104" text-anchor="middle"
                                          class="opn-gauge-unit">{{ meter['unit'] }}</text>
                                    <text x="22" y="126" class="opn-gauge-scale">0</text>
                                    <text x="198" y="126" text-anchor="end" class="opn-gauge-scale"
                                          id="{{ meter['kind'] }}-gauge-maximum"></text>
                                </svg>
                                <h4 class="opn-gauge-name" id="{{ meter['kind'] }}-gauge-name">{{ meter['label'] }}</h4>
                                <span class="sr-only" id="{{ meter['kind'] }}-gauge-reading"></span>
                                <div class="opn-gauge-detail" id="{{ meter['kind'] }}-gauge-detail">
                                    {{ lang._('Not measured yet') }}
                                </div>
                            </div>
                        {% endfor %}
                    </div>
                </div>
                <div id="speedtest-live-status" class="opn-run-status" style="display:none">
                    <div class="opn-run-status-head">
                        <strong id="speedtest-live-title" role="status" aria-live="polite"></strong>
                        <small id="speedtest-live-time">0 s</small>
                    </div>
                    <div id="speedtest-live-message"></div>
                    <div class="progress">
                        <div id="speedtest-live-progress" class="progress-bar progress-bar-warning"
                             role="progressbar" aria-label="{{ lang._('Measurement progress') }}"
                             aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" style="width:0%">
                        </div>
                    </div>
                    <ol class="opn-phase-track" aria-label="{{ lang._('Measurement progress phases') }}">
                        <li data-phase="selecting-target"><i></i><span>{{ lang._('Select target') }}</span></li>
                        <li data-phase="measuring-latency"><i></i><span>{{ lang._('Latency') }}</span></li>
                        <li data-phase="measuring-download"><i></i><span>{{ lang._('Download') }}</span></li>
                        <li data-phase="measuring-upload"><i></i><span>{{ lang._('Upload') }}</span></li>
                        <li data-phase="complete"><i></i><span>{{ lang._('Complete') }}</span></li>
                    </ol>
                </div>
                <p class="opn-run-summary" id="speedtest-run-summary" style="display:none"></p>
                <details class="opn-result-details-panel" id="speedtest-run-details" style="display:none">
                    <summary>{{ lang._('Measurement details') }}</summary>
                    <svg id="speedtest-live-chart" viewBox="0 0 720 110"
                         role="img" aria-label="{{ lang._('Download and upload activity for this run') }}"
                         style="display:none">
                        <line class="opn-live-chart-grid" x1="12" x2="708" y1="22" y2="22"/>
                        <line class="opn-live-chart-grid" x1="12" x2="708" y1="88" y2="88"/>
                        <polyline class="opn-live-chart-line" id="opn-live-download" points=""/>
                        <polyline class="opn-live-chart-line" id="opn-live-upload" points=""/>
                    </svg>
                    <dl class="opn-result-details" id="speedtest-run-details-fields" style="display:none">
                        <dt>{{ lang._('Measurement source') }}</dt>
                        <dd id="result_provider"></dd>
                        <dt>{{ lang._('Selected target') }}</dt>
                        <dd id="result_server"></dd>
                        <dt>{{ lang._('Packet loss') }}</dt>
                        <dd id="result_packet_loss"></dd>
                        <dt>{{ lang._('Selection') }}</dt>
                        <dd id="result_selection"></dd>
                        <dt id="result_warnings_row" style="display:none">{{ lang._('Warnings') }}</dt>
                        <dd id="result_warnings" class="text-warning" style="display:none"></dd>
                        <dt>{{ lang._('Measurement route') }}</dt>
                        <dd id="result_route"></dd>
                        <dt>{{ lang._('External IP') }}</dt>
                        <dd>
                            <span id="client"></span>
                            <small id="client_geo" class="opn-result-client-meta"></small>
                        </dd>
                        <dt>{{ lang._('Shareable result') }}</dt>
                        <dd id="result"></dd>
                    </dl>
                    <section class="opn-selection-evidence" id="speedtest-run-evidence" style="display:none"></section>
                </details>
            </section>
        </div>

        <div class="tab-pane fade" id="speedtest-results-history">
            <h2>{{ lang._('Results') }}</h2>
            <p class="help-block">
                {{ lang._('The latest 5,000 results are shown here. Export CSV to retrieve the complete local history.') }}
            </p>
            <div class="opn-speedtest-stats" role="list"
                 aria-label="{{ lang._('Speedtest history') }}">
                <div class="opn-speedtest-stat" role="listitem">
                    <strong id="stat_samples">0</strong>
                    <span>{{ lang._('Measurements') }}</span>
                    <small>{{ lang._('saved in local history') }}</small>
                </div>
                <div class="opn-speedtest-stat" role="listitem">
                    <strong id="stat_download">0 Mbps</strong>
                    <span>{{ lang._('Average download') }}</span>
                    <small id="stat_download_range">min 0 / max 0 Mbps</small>
                </div>
                <div class="opn-speedtest-stat" role="listitem">
                    <strong id="stat_upload">0 Mbps</strong>
                    <span>{{ lang._('Average upload') }}</span>
                    <small id="stat_upload_range">min 0 / max 0 Mbps</small>
                </div>
                <div class="opn-speedtest-stat" role="listitem">
                    <strong id="stat_latency">0 ms</strong>
                    <span>{{ lang._('Average latency') }}</span>
                    <small id="stat_latency_range">min 0 / max 0 ms</small>
                </div>
            </div>

            <div class="content-box">
                <div class="opn-history">
                    <div class="opn-history-heading">
                        <div>
                            <strong>{{ lang._('Recent throughput') }}</strong>
                            <div class="help-block">{{ lang._('Last 20 completed measurements, newest at right') }}</div>
                        </div>
                        <div class="opn-history-legend">
                            <span><i></i>{{ lang._('Download') }}</span>
                            <span><i class="upload"></i>{{ lang._('Upload') }}</span>
                        </div>
                    </div>
                    <div id="speedtest-history-empty" class="help-block">
                        {{ lang._('No measurements have been recorded yet.') }}
                    </div>
                    <svg id="speedtest-history-chart" viewBox="0 0 720 150"
                         role="img" aria-label="{{ lang._('Recent download and upload throughput chart') }}"
                         style="display:none">
                        <line class="opn-history-grid" x1="46" x2="706" y1="24" y2="24"/>
                        <line class="opn-history-grid" x1="46" x2="706" y1="69" y2="69"/>
                        <line class="opn-history-grid" x1="46" x2="706" y1="114" y2="114"/>
                        <text class="opn-history-label" x="8" y="28" id="opn-history-max">0</text>
                        <text class="opn-history-label" x="8" y="73" id="opn-history-mid">0</text>
                        <text class="opn-history-label" x="8" y="118">0</text>
                        <polyline class="opn-history-line" id="opn-history-download" points=""/>
                        <polyline class="opn-history-line" id="opn-history-upload" points=""/>
                    </svg>
                </div>
            </div>
            <div class="opn-results-toolbar">
                <input id="speedtest-results-search" class="form-control" type="search"
                       placeholder="{{ lang._('Filter by date, network, target, or location') }}">
                <div>
                    <a href="/api/speedtest/download/csv" class="btn btn-default">
                        {{ lang._('Export CSV') }}
                    </a>
                    <button class="btn btn-default" id="deletelogAct" type="button">
                        {{ lang._('Clear history') }} <i id="deletelogAct_progress"></i>
                    </button>
                </div>
            </div>
            <div class="content-box table-responsive">
                <table class="table table-condensed opn-results-table">
                    <thead>
                        <tr>
                            <th>{{ lang._('Date') }}</th>
                            <th>{{ lang._('Network') }}</th>
                            <th>{{ lang._('Target') }}</th>
                            <th>{{ lang._('External IP / location') }}</th>
                            <th>{{ lang._('Download') }}</th>
                            <th>{{ lang._('Upload') }}</th>
                            <th>{{ lang._('Latency') }}</th>
                            <th>{{ lang._('Packet loss') }}</th>
                            <th>{{ lang._('Details') }}</th>
                        </tr>
                    </thead>
                    <tbody id="speedtest-results-body"></tbody>
                </table>
                <div id="speedtest-results-empty" class="help-block" style="padding:1rem">
                    {{ lang._('No completed measurements are available.') }}
                </div>
            </div>
            <div id="speedtest-result-inspector" class="opn-result-inspector" style="display:none">
                <h3 id="speedtest-result-title">{{ lang._('Measurement details') }}</h3>
                <h4>{{ lang._('Measured result') }}</h4>
                <div class="opn-result-inspector-grid">
                    <dl id="speedtest-result-fields" class="opn-result-field"></dl>
                    <div class="opn-result-timeline">
                        <strong>{{ lang._('Run timeline') }}</strong>
                        <div id="speedtest-result-timeline-note" class="help-block"></div>
                        <svg id="speedtest-result-timeline-chart" viewBox="0 0 720 140"
                             role="img" aria-label="{{ lang._('Selected measurement throughput timeline') }}">
                            <line class="opn-result-chart-grid" x1="10" x2="710" y1="22" y2="22"/>
                            <line class="opn-result-chart-grid" x1="10" x2="710" y1="110" y2="110"/>
                            <polyline class="opn-live-chart-line" id="opn-result-download" points=""/>
                            <polyline class="opn-live-chart-line" id="opn-result-upload" points=""/>
                        </svg>
                    </div>
                </div>
                <section class="opn-selection-evidence" id="speedtest-history-evidence" style="display:none"></section>
            </div>
        </div>

        <div class="tab-pane fade" id="speedtest-settings">
            <ul class="nav nav-pills opn-settings-tabs" data-tabs="tabs" id="speedtest-settings-tabs">
                <li class="active"><a data-toggle="tab" href="#speedtest-settings-general">{{ lang._('General') }}</a></li>
                <li><a data-toggle="tab" href="#speedtest-settings-providers">{{ lang._('Providers') }}</a></li>
                <li><a data-toggle="tab" href="#speedtest-settings-targets">{{ lang._('Targets') }}</a></li>
                <li><a data-toggle="tab" href="#speedtest-settings-automation">{{ lang._('Automation') }}</a></li>
                <li><a data-toggle="tab" href="#speedtest-settings-about">{{ lang._('About') }}</a></li>
            </ul>
            <div class="tab-content opn-settings-content">
        <div class="tab-pane fade" id="speedtest-settings-automation">
            <div class="alert alert-warning">
                {{ lang._('Scheduled measurements and automatic shaping are disabled independently and are both off by default. Enable shaping only after reviewing the selected WAN interface and existing traffic-shaper rules. Speedtest traffic itself is excluded from rules created here.') }}
            </div>
            <div class="alert opn-shaper-status" id="speedtest-shaper-status"
                 role="status" aria-live="polite" style="display:none"></div>

            <div class="content-box opn-settings-surface">
                <h3>{{ lang._('Scheduled measurements') }}</h3>
                <p class="help-block">
                    {{ lang._('Measurements run overnight through the same automatic provider selection used on the Overview tab. Results feed the shaper calculation only after they have completed successfully.') }}
                </p>
                {{ partial("layout_partials/base_form", ['fields':scheduleForm, 'id':'frm_speedtest_schedule']) }}
                <div class="opn-shaper-actions">
                    <button class="btn btn-primary" id="saveScheduleAct" type="button">
                        {{ lang._('Save schedule settings') }}
                        <i id="saveScheduleAct_progress"></i>
                    </button>
                    <button class="btn btn-default" id="applyScheduleAct" type="button">
                        {{ lang._('Save and apply schedule') }}
                        <i id="applyScheduleAct_progress"></i>
                    </button>
                </div>
            </div>

            <div class="content-box opn-settings-surface">
                <h3>{{ lang._('Automatic pipe updates') }}</h3>
                <p class="help-block">
                    {{ lang._('The updater uses the best valid hourly result from recent days, lowers immediately when the configured safety margin requires it, and raises only after repeated healthy days. Existing pipes on the selected interface are detected and updated; ambiguous or missing pipes are reported without changing anything.') }}
                </p>
                {{ partial("layout_partials/base_form", ['fields':shaperForm, 'id':'frm_speedtest_shaper']) }}
                <div class="opn-shaper-summary">
                    <div>
                        <strong>{{ lang._('MSS clamping') }}</strong>
                        <span id="speedtest-shaper-mss">{{ lang._('Checking...') }}</span>
                        <small>{{ lang._('For PPPoE and other sub-1500 MTU links') }}</small>
                    </div>
                    <div>
                        <strong>{{ lang._('Safety model') }}</strong>
                        <span>{{ lang._('No pipe writes occur unless exactly one pipe can be identified per direction.') }}</span>
                        <small>{{ lang._('The firewall reloads only after a valid configuration is saved.') }}</small>
                    </div>
                </div>
                <div class="opn-shaper-actions">
                    <button class="btn btn-primary" id="saveShaperAct" type="button">
                        {{ lang._('Save shaper settings') }}
                        <i id="saveShaperAct_progress"></i>
                    </button>
                    <button class="btn btn-default" id="createShaperAct" type="button">
                        {{ lang._('Create shaper') }}
                        <i id="createShaperAct_progress"></i>
                    </button>
                    <button class="btn btn-default" id="applyShaperAct" type="button">
                        {{ lang._('Apply now') }}
                        <i id="applyShaperAct_progress"></i>
                    </button>
                    <button class="btn btn-default" id="setMssAct" type="button" style="display:none">
                        {{ lang._('Set MSS clamping') }}
                        <i id="setMssAct_progress"></i>
                    </button>
                </div>
            </div>

            <h3>{{ lang._('Pipe update history') }}</h3>
            <p class="help-block">
                {{ lang._('Every scheduled or manual update records the pipe value, reason, and result basis.') }}
            </p>
            <div class="opn-shaper-actions">
                <a class="btn btn-default btn-sm" href="/api/speedtest/shaper/export">
                    {{ lang._('Export CSV') }}
                </a>
                <button class="btn btn-default btn-sm" id="clearShaperHistoryAct" type="button">
                    {{ lang._('Clear history') }}
                    <i id="clearShaperHistoryAct_progress"></i>
                </button>
            </div>
            <div class="content-box table-responsive">
                <table class="table table-condensed opn-shaper-history">
                    <thead>
                        <tr>
                            <th>{{ lang._('Time (local)') }}</th>
                            <th>{{ lang._('Download') }}</th>
                            <th>{{ lang._('Upload') }}</th>
                            <th>{{ lang._('Measured best') }}</th>
                            <th>{{ lang._('Basis / message') }}</th>
                        </tr>
                    </thead>
                    <tbody id="speedtest-shaper-history">
                        <tr><td colspan="5" class="text-muted">{{ lang._('Loading pipe updates...') }}</td></tr>
                    </tbody>
                </table>
            </div>
        </div>

        <div class="tab-pane fade in active" id="speedtest-settings-general">
            <h2>{{ lang._('Run a specific test') }}</h2>
            <p class="help-block">
                {{ lang._('Choose a network or target for one run. This does not change automatic settings.') }}
            </p>
            <div class="opn-run-options-grid">
                <div>
                    <label for="speedtest-provider">{{ lang._('Network source') }}</label>
                    <select id="speedtest-provider" class="form-control">
                        <option value="auto">{{ lang._('Automatic') }}</option>
                    </select>
                </div>
                <div>
                    <label for="speedtest-server">{{ lang._('Measurement target') }}</label>
                    <select id="speedtest-server" class="form-control">
                        <option value="auto">{{ lang._('Automatic best target') }}</option>
                    </select>
                </div>
                <button class="btn btn-default" id="reportSettingsAct" type="button" disabled>
                    {{ lang._('Run with these options') }}
                </button>
            </div>
            <div class="alert alert-warning" id="speedtest-target-load-error"
                 role="status" style="display:none"></div>

            <h2>{{ lang._('Providers') }}</h2>
            <p class="help-block">
                {{ lang._('Choose which networks are available to Speedtest. Review how each provider handles measurement data before enabling it.') }}
            </p>
            <div class="alert" id="speedtest-provider-install-status"
                 style="display:none" role="status" aria-live="polite"></div>
            <div class="table-responsive">
                <table class="table table-condensed opn-provider-table">
                    <thead>
                        <tr>
                            <th scope="col">{{ lang._('Provider') }}</th>
                            <th scope="col">{{ lang._('Enabled') }}</th>
                            <th scope="col">{{ lang._('Status') }}</th>
                            <th scope="col">{{ lang._('Capabilities') }}</th>
                            <th scope="col">{{ lang._('Targets / refresh') }}</th>
                            <th scope="col">{{ lang._('Trust, source, and data') }}</th>
                        </tr>
                    </thead>
                    <tbody id="speedtest-provider-overview-body">
                        <tr><td colspan="6" class="text-muted">
                            {{ lang._('Loading provider capabilities...') }}
                        </td></tr>
                    </tbody>
                </table>
            </div>
            <div id="speedtest-provider-installs"></div>

            <h2>{{ lang._('Automatic behavior') }}</h2>
            <div class="content-box opn-settings-surface">
                <p class="help-block">
                    {{ lang._('Default network first uses the configured network when usable. Adaptive compares live target checks and recent results. Each test records the firewall route when available.') }}
                </p>
                {{ partial("layout_partials/base_form", ['fields':generalForm, 'id':'frm_speedtest_settings']) }}
                <div class="col-md-12 __mt">
                    <button class="btn btn-primary" id="saveSettingsAct" type="button">
                        <b>{{ lang._('Save automatic settings') }}</b>
                        <i id="saveSettingsAct_progress"></i>
                    </button>
                </div>
            </div>
        </div>

        <div class="tab-pane fade" id="speedtest-settings-providers">
            <h2>{{ lang._('Provider settings') }}</h2>
            <div class="content-box opn-provider-settings">
                <section id="speedtest-provider-settings-cloudflare" data-provider-settings="cloudflare">
                    <h3>Cloudflare</h3>
                    <p class="provider-subtitle" id="speedtest-provider-description-cloudflare"></p>
                    <div class="opn-provider-links" id="speedtest-provider-links-cloudflare"></div>
                    {{ partial("layout_partials/base_form", ['fields':providerForms['cloudflare'], 'id':'frm_speedtest_provider_cloudflare']) }}
                    <button class="btn btn-default opn-provider-save speedtest-provider-save"
                            type="button" data-provider="cloudflare"
                            data-form-id="frm_speedtest_provider_cloudflare">
                        {{ lang._('Save Cloudflare') }}
                    </button>
                </section>
                <section id="speedtest-provider-settings-librespeed" data-provider-settings="librespeed">
                    <h3>LibreSpeed</h3>
                    <p class="provider-subtitle" id="speedtest-provider-description-librespeed"></p>
                    <div class="opn-provider-links" id="speedtest-provider-links-librespeed"></div>
                    {{ partial("layout_partials/base_form", ['fields':providerForms['librespeed'], 'id':'frm_speedtest_provider_librespeed']) }}
                    <button class="btn btn-default opn-provider-save speedtest-provider-save"
                            type="button" data-provider="librespeed"
                            data-form-id="frm_speedtest_provider_librespeed">
                        {{ lang._('Save LibreSpeed') }}
                    </button>
                </section>
                <section id="speedtest-provider-settings-ookla" data-provider-settings="ookla">
                    <h3>Speedtest.net (Ookla)</h3>
                    <p class="provider-subtitle" id="speedtest-provider-description-ookla"></p>
                    <div class="opn-provider-links" id="speedtest-provider-links-ookla"></div>
                    {{ partial("layout_partials/base_form", ['fields':providerForms['ookla'], 'id':'frm_speedtest_provider_ookla']) }}
                    <button class="btn btn-default opn-provider-save speedtest-provider-save"
                            type="button" data-provider="ookla"
                            data-form-id="frm_speedtest_provider_ookla">
                        {{ lang._('Save Speedtest.net (Ookla)') }}
                    </button>
                </section>
                <section id="speedtest-provider-settings-ndt7" data-provider-settings="ndt7">
                    <h3>M-Lab NDT7</h3>
                    <p class="provider-subtitle" id="speedtest-provider-description-ndt7"></p>
                    <div class="opn-provider-links" id="speedtest-provider-links-ndt7"></div>
                    {{ partial("layout_partials/base_form", ['fields':providerForms['ndt7'], 'id':'frm_speedtest_provider_ndt7']) }}
                    <button class="btn btn-default opn-provider-save speedtest-provider-save"
                            type="button" data-provider="ndt7"
                            data-form-id="frm_speedtest_provider_ndt7">
                        {{ lang._('Save NDT7') }}
                    </button>
                </section>
                <section id="speedtest-provider-settings-iperf3" data-provider-settings="iperf3">
                    <h3>iperf3</h3>
                    <p class="provider-subtitle" id="speedtest-provider-description-iperf3"></p>
                    <div class="opn-provider-links" id="speedtest-provider-links-iperf3"></div>
                    {{ partial("layout_partials/base_form", ['fields':providerForms['iperf3'], 'id':'frm_speedtest_provider_iperf3']) }}
                    <button class="btn btn-default opn-provider-save speedtest-provider-save"
                            type="button" data-provider="iperf3"
                            data-form-id="frm_speedtest_provider_iperf3">
                        {{ lang._('Save iperf3') }}
                    </button>
                </section>
            </div>
        </div>

        <div class="tab-pane fade" id="speedtest-settings-targets">
            <h2>{{ lang._('Global target catalog') }}</h2>
            <div class="alert alert-info">
                {{ lang._("The package ships provider adapters, not a bundled volatile server snapshot. Public targets are refreshed from each enabled provider at runtime and cached locally; this preserves stable inclusion choices without waiting for a plugin release.") }}
            </div>
            <div class="alert alert-warning" id="speedtest-refresh-status" style="display:none"></div>
            <div class="opn-catalog-actions">
                <p class="help-block opn-catalog-policy">
                    {{ lang._('Disabled providers remain in the managed catalog for future use, but their targets are removed from automatic/manual run selection until the provider is enabled again.') }}
                </p>
                <button class="btn btn-default" id="refreshServersAct" type="button">
                    <b>{{ lang._('Check provider catalog updates') }}</b>
                    <i id="refreshServersAct_progress"></i>
                </button>
            </div>
            <div class="content-box">
                <h3>{{ lang._('Public targets') }}</h3>
                <p class="help-block">
                    {{ lang._('Provider-managed targets. Refresh updates availability and metadata only; inclusion choices are preserved.') }}
                </p>
                {{ partial('layout_partials/base_bootgrid_table', publicServerGrid) }}
            </div>
            <div class="content-box">
                <h3>{{ lang._('Custom targets') }}</h3>
                <p class="help-block">
                    {{ lang._('Operator-managed targets. These can be added, edited, deleted, enabled, or disabled.') }}
                </p>
                {{ partial('layout_partials/base_bootgrid_table', serverGrid) }}
            </div>
        </div>

        <div class="tab-pane fade" id="speedtest-settings-about">
            <div class="content-box" style="padding-bottom:1.5rem">
                <div class="col-md-12 __mt">
                    <details>
                        <summary>{{ lang._('Command line and automation help') }}</summary>
                        <p class="help-block">
                            {{ lang._('The plugin exposes the same network selection, progress, and saved-results functions to OPNsense automation.') }}
                        </p>
                        <pre>configctl speedtest about
configctl speedtest version
configctl speedtest providers
configctl speedtest serverlist-provider all
configctl speedtest discover all
configctl speedtest run-provider auto auto
configctl speedtest progress
configctl speedtest results 1000
configctl speedtest scheduled
configctl speedtest setshaper
configctl speedtest setshaper now
configctl speedtest createshaper
configctl speedtest shaperhistory
configctl speedtest showstat
configctl speedtest showlog
configctl speedtest showrecent
configctl speedtest deletelog

configctl speedtest run 0
configctl speedtest run 63762
configctl speedtest serverlist</pre>
                        <p class="help-block">
                            {{ lang._('Direct CLI: /usr/local/opnsense/scripts/OPNsense/speedtest/opn_speedtest.py [version|providers|list|discover|run|progress|results|stat|log|recent|clear].') }}
                        </p>
                    </details>
                </div>
            </div>
            <h2>{{ lang._('About Speedtest') }}</h2>
            <div class="content-box" style="padding:1rem">
                <p>
                    <a class="btn btn-default btn-sm" href="https://github.com/mimugmail/opn-repo"
                       target="_blank" rel="noopener noreferrer">
                        {{ lang._('View repository on GitHub') }}
                    </a>
                </p>
                <div id="speedtest-about-loading" class="text-muted">
                    {{ lang._('Loading package and client information...') }}
                </div>
                <div id="speedtest-about-content" style="display:none">
                    <div class="opn-about-summary">
                        <div>
                            <strong id="speedtest-about-version"></strong>
                            <span class="text-muted">{{ lang._('Installed package') }}</span>
                        </div>
                        <div>
                            <strong id="speedtest-about-abi"></strong>
                            <span class="text-muted">{{ lang._('OPNsense ABI / architecture') }}</span>
                        </div>
                        <div>
                            <strong id="speedtest-about-hash"></strong>
                            <span class="text-muted">{{ lang._('Build hash') }}</span>
                        </div>
                    </div>
                    <table class="table table-condensed opn-about-dependencies" id="speedtest-about-clients">
                        <thead>
                            <tr>
                                <th>{{ lang._('External client') }}</th>
                                <th>{{ lang._('Version') }}</th>
                                <th>{{ lang._('Use') }}</th>
                                <th>{{ lang._('Status') }}</th>
                            </tr>
                        </thead>
                        <tbody id="speedtest-about-dependencies"></tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>
</div>
</div>

{{ partial("layout_partials/base_dialog", [
    'fields':serverForm,
    'id':serverGrid['edit_dialog_id'],
    'label':lang._('Add or edit measurement target')
]) }}

<script>
    let speedtestServers = [];
    let speedtestProviders = [];
    let speedtestSettings = {};
    let speedtestResults = [];
    let speedtestProgressTimer = null;
    let speedtestProgressRequest = false;
    let speedtestRunRequestActive = false;
    let speedtestRunSequence = 0;
    const speedtestGauges = {
        download: {selector: '#dlspeed', unit: 'Mbps'},
        upload: {selector: '#ulspeed', unit: 'Mbps'},
        latency: {selector: '#latency', unit: 'ms'}
    };

    function speedtestFormat(value) {
        return value === null || value === undefined ? '' : String(value);
    }

    function speedtestLocalTimestamp(value) {
        const text = speedtestFormat(value);
        if (!text) {
            return "";
        }
        const parsed = new Date(text);
        return Number.isNaN(parsed.getTime()) ? text : parsed.toLocaleString();
    }

    function speedtestLoadSettingsForms(callback) {
        ajaxGet("/api/speedtest/settings/get", {}, function(data, status) {
            if (status !== "success" || !data) {
                if (callback) {
                    callback(data, status);
                }
                return;
            }
            [
                'frm_speedtest_settings',
                'frm_speedtest_schedule',
                'frm_speedtest_shaper',
                'frm_speedtest_provider_cloudflare',
                'frm_speedtest_provider_librespeed',
                'frm_speedtest_provider_ookla',
                'frm_speedtest_provider_ndt7',
                'frm_speedtest_provider_iperf3'
            ].forEach(function(formId) {
                setFormData(formId, data);
            });
            speedtestSettings = data.speedtest || {};
            speedtestShaperButtons();
            formatTokenizersUI();
            $('.selectpicker').selectpicker('refresh');
            if (callback) {
                callback(data, status);
            }
        });
    }

    function speedtestShaperEnabled() {
        return $('[id="speedtest.shaper.enabled"]').is(':checked');
    }

    function speedtestShaperButtons() {
        const enabled = speedtestShaperEnabled();
        $('#createShaperAct, #applyShaperAct').prop('disabled', !enabled);
    }

    function speedtestShaperFeedback(data, status) {
        const requestStatus = status || (data?.error ? "error" : "success");
        const failed = requestStatus !== "success" || data?.status === "error" || data?.error;
        const disabled = data?.status === "disabled";
        const message = data?.message || data?.error ||
            (failed ? "{{ lang._('The traffic shaper request failed.') }}" : "{{ lang._('Traffic shaper settings saved.') }}");
        $('#speedtest-shaper-status')
            .removeClass('alert-success alert-warning alert-danger')
            .addClass(disabled ? 'alert-warning' : (failed ? 'alert-danger' : 'alert-success'))
            .text(message)
            .show();
    }

    function speedtestShaperMssReload() {
        ajaxGet("/api/speedtest/shaper/mss", {}, function(data, status) {
            const missing = status === "success" && data?.status === "missing";
            $('#speedtest-shaper-mss')
                .toggleClass('text-danger', missing)
                .text(data?.message || "{{ lang._('MSS status unavailable') }}");
            $('#setMssAct').toggle(missing);
        });
    }

    function speedtestShaperFormatPipe(row, direction) {
        const beforeValue = row[direction + " before (Mbit/s)"];
        const afterValue = row[direction + " after (Mbit/s)"];
        if (beforeValue === undefined || beforeValue === "") {
            return "";
        }
        const format = function(value) {
            const numeric = Number.parseFloat(value);
            if (!Number.isFinite(numeric)) {
                return String(value);
            }
            return numeric < 20 ? numeric.toFixed(3).replace(/\.?0+$/, "") : numeric.toFixed(0);
        };
        const bandwidth = beforeValue === afterValue
            ? format(afterValue)
            : format(beforeValue) + " \u2192 " + format(afterValue);
        const note = String(row[direction] || "");
        return bandwidth + " Mbit/s" + (note ? " (" + note + ")" : "");
    }

    function speedtestShaperHistoryReload() {
        ajaxGet("/api/speedtest/shaper/history", {}, function(rows, status) {
            const body = $('#speedtest-shaper-history').empty();
            if (status !== "success" || !Array.isArray(rows)) {
                body.append($('<tr/>').append(
                    $('<td colspan="5" class="text-danger"/>').text(
                        rows?.error || "{{ lang._('Pipe update history is unavailable.') }}"
                    )
                ));
                return;
            }
            if (!rows.length) {
                body.append($('<tr/>').append(
                    $('<td colspan="5" class="text-muted"/>').text(
                        "{{ lang._('No pipe updates have been recorded yet.') }}"
                    )
                ));
                return;
            }
            rows.forEach(function(row) {
                const rawUtc = String(row["time (UTC)"] || "");
                let utc = rawUtc.replace(" ", "T");
                if (utc && !/(Z|[+-]\d\d:\d\d)$/i.test(utc)) {
                    utc += "Z";
                }
                const tr = $('<tr/>').append(
                    $('<td/>').text(speedtestLocalTimestamp(utc)).attr('title', rawUtc + " UTC")
                );
                if (row.status === "error") {
                    tr.append(
                        $('<td colspan="4" class="text-danger"/>').text(row.message || "")
                    );
                } else {
                    const bestDownload = row["best download (Mbit/s)"];
                    const bestUpload = row["best upload (Mbit/s)"];
                    let measured = "\u2013";
                    if (bestDownload !== "" && bestUpload !== "") {
                        measured = Number.parseFloat(bestDownload).toFixed(2) + " / " +
                            Number.parseFloat(bestUpload).toFixed(2) + " Mbps";
                    }
                    tr.append(
                        $('<td/>').text(speedtestShaperFormatPipe(row, "download")),
                        $('<td/>').text(speedtestShaperFormatPipe(row, "upload")),
                        $('<td/>').text(measured),
                        $('<td/>').text(row.basis || "")
                    );
                }
                body.append(tr);
            });
        });
    }

    function speedtestShaperSaveAndRun(button, endpoint) {
        const progress = '#' + button + '_progress';
        $(progress).addClass("fa fa-spinner fa-pulse");
        saveFormToEndpoint(
            url = "/api/speedtest/shaper/set",
            formid = 'frm_speedtest_shaper',
            callback_ok = function() {
                ajaxCall(endpoint, {}, function(data, status) {
                    $(progress).removeClass("fa fa-spinner fa-pulse");
                    speedtestShaperFeedback(data, status);
                    speedtestShaperMssReload();
                    speedtestShaperHistoryReload();
                });
            },
            disable_dialog = true,
            callback_fail = function() {
                $(progress).removeClass("fa fa-spinner fa-pulse");
            }
        );
    }

    function speedtestNiceMaximum(value, minimum = 100) {
        const numeric = Math.max(Number(value) || 0, 0);
        minimum = Math.max(Number(minimum) || 1, 1);
        if (numeric <= minimum) {
            return minimum;
        }
        const magnitude = Math.pow(10, Math.floor(Math.log10(numeric)));
        return Math.ceil((numeric * 1.12) / (magnitude / 2)) * (magnitude / 2);
    }

    function speedtestHasReading(value) {
        return (typeof value === 'number' || (typeof value === 'string' && value.trim() !== '')) &&
            Number.isFinite(Number(value)) && Number(value) >= 0;
    }

    function speedtestSetGauge(kind, value, live = false) {
        const gauge = speedtestGauges[kind];
        const reading = speedtestHasReading(value);
        const numeric = reading ? Number(value) : null;
        if (live && numeric === gauge.target) {
            return;
        }
        gauge.target = numeric;
        if (gauge.frame !== undefined) {
            cancelAnimationFrame(gauge.frame);
            delete gauge.frame;
        }

        const element = $(gauge.selector);
        const precision = live && kind !== 'latency' ? 1 : 2;
        const start = gauge.display ?? numeric;
        const priorMaximum = live ? (gauge.maximum || 0) : 0;
        gauge.maximum = reading
            ? Math.max(priorMaximum, speedtestNiceMaximum(numeric, kind === 'latency' ? 10 : 100))
            : 0;
        const amount = reading ? 100 * numeric / gauge.maximum : 0;
        $('.opn-gauge[data-gauge="' + kind + '"]').toggleClass('has-reading', reading);
        $('#' + kind + '-gauge-arc').css(
            'stroke-dasharray',
            amount.toFixed(2) + ' 200'
        );
        $('#' + kind + '-gauge-marker').css('transform', 'rotate(' + (amount * 1.8) + 'deg)');
        $('#' + kind + '-gauge-maximum').text(gauge.maximum);
        $('#' + kind + '-gauge-reading').text(reading ? numeric.toFixed(precision) + ' ' + gauge.unit : '');

        const render = function(next) {
            gauge.display = next;
            element.text(next === null ? '\u2014' : next.toFixed(precision));
        };
        if (
            !reading ||
            !live ||
            window.matchMedia('(prefers-reduced-motion: reduce)').matches ||
            Math.abs(numeric - start) < 0.005
        ) {
            render(numeric);
            return;
        }
        const started = performance.now();
        const tick = function(timestamp) {
            const progress = Math.max(0, Math.min(1, (timestamp - started) / 400));
            const eased = 1 - Math.pow(1 - progress, 3);
            render(start + (numeric - start) * eased);
            if (progress < 1) {
                gauge.frame = requestAnimationFrame(tick);
            } else {
                delete gauge.frame;
            }
        };
        gauge.frame = requestAnimationFrame(tick);
    }

    function speedtestResetGauges(message) {
        Object.keys(speedtestGauges).forEach(function(kind) {
            speedtestSetGauge(kind, null);
            $('#' + kind + '-gauge-detail').text(message);
        });
        $('.opn-gauge').removeClass('is-measuring');
    }

    function speedtestRenderHistory(rows) {
        const valid = (Array.isArray(rows) ? rows : [])
            .filter(function(row) {
                return Number.isFinite(parseFloat(row[5])) && Number.isFinite(parseFloat(row[6]));
            })
            .slice(0, 20)
            .reverse();
        if (!valid.length) {
            $('#speedtest-history-chart').hide();
            $('#speedtest-history-empty').show();
            return;
        }
        const downloads = valid.map(function(row) { return Math.max(0, parseFloat(row[5]) || 0); });
        const uploads = valid.map(function(row) { return Math.max(0, parseFloat(row[6]) || 0); });
        const maximum = speedtestNiceMaximum(Math.max.apply(Math, downloads.concat(uploads)));
        const left = 46;
        const right = 706;
        const top = 24;
        const bottom = 114;
        const points = function(values) {
            const coordinates = values.map(function(value, index) {
                const x = valid.length === 1 ? (left + right) / 2 :
                    left + (right - left) * index / (valid.length - 1);
                const y = bottom - (bottom - top) * Math.min(value / maximum, 1);
                return x.toFixed(2) + "," + y.toFixed(2);
            });
            return coordinates.length === 1
                ? coordinates[0] + " " + coordinates[0]
                : coordinates.join(" ");
        };
        $('#opn-history-download').attr('points', points(downloads));
        $('#opn-history-upload').attr('points', points(uploads));
        $('#opn-history-max').text(maximum.toFixed(maximum < 10 ? 1 : 0));
        $('#opn-history-mid').text((maximum / 2).toFixed(maximum < 10 ? 1 : 0));
        $('#speedtest-history-empty').hide();
        $('#speedtest-history-chart').show();
    }

    function speedtestSamplesByDirection(samples, direction) {
        return (Array.isArray(samples) ? samples : [])
            .filter(function(sample) {
                return sample.direction === direction || (
                    sample.direction === "result" && sample[direction] !== undefined
                );
            })
            .map(function(sample) {
                return {
                    time: parseFloat(sample.time) || 0,
                    value: sample.direction === "result" ? sample[direction] : sample.mbps
                };
            })
            .filter(function(sample) {
                return speedtestHasReading(sample.value);
            })
            .map(function(sample) {
                return {time: sample.time, value: Number(sample.value)};
            });
    }

    function speedtestRenderActivityChart(samples, downloadSelector, uploadSelector) {
        const download = speedtestSamplesByDirection(samples, "download");
        const upload = speedtestSamplesByDirection(samples, "upload");
        const values = download.concat(upload).map(function(sample) { return sample.value; });
        if (!values.length) {
            return false;
        }
        const maximum = speedtestNiceMaximum(Math.max.apply(Math, values));
        const maximumTime = Math.max.apply(
            Math,
            download.concat(upload).map(function(sample) { return sample.time; })
        ) || 1;
        const points = function(series) {
            if (!series.length) {
                return "";
            }
            const coordinates = series.map(function(sample) {
                const x = 12 + 696 * Math.min(sample.time / maximumTime, 1);
                const y = 94 - 76 * Math.min(sample.value / maximum, 1);
                return x.toFixed(2) + "," + y.toFixed(2);
            });
            return coordinates.length === 1
                ? coordinates[0] + " " + coordinates[0]
                : coordinates.join(" ");
        };
        $(downloadSelector).attr("points", points(download));
        $(uploadSelector).attr("points", points(upload));
        return true;
    }

    function speedtestRenderProgress(data) {
        const phase = data.phase;
        const active = Boolean(data.active);
        const percent = Math.max(0, Math.min(100, Number(data.percent) || 0));
        const title = {
            preparing: "{{ lang._('Preparing measurement') }}",
            'selecting-target': "{{ lang._('Selecting a target') }}",
            'target-selected': "{{ lang._('Target selected') }}",
            'preparing-transfer': "{{ lang._('Preparing transfer') }}",
            'measuring-latency': "{{ lang._('Measuring latency') }}",
            'measuring-ping': "{{ lang._('Measuring latency') }}",
            'measuring-download': "{{ lang._('Measuring download') }}",
            'measuring-upload': "{{ lang._('Measuring upload') }}",
            'measuring-throughput': "{{ lang._('Measuring throughput') }}",
            complete: "{{ lang._('Measurement complete') }}",
            error: "{{ lang._('Measurement failed') }}"
        }[phase] || "{{ lang._('Measurement in progress') }}";
        const liveTitle = $('#speedtest-live-title');
        if (liveTitle.text() !== title) {
            liveTitle.text(title);
        }
        $('#speedtest-live-status').show();
        $('#speedtest-live-message').text(active ? (data.message || '') : '');
        $('#speedtest-live-time').text(Math.max(0, Number(data.elapsed) || 0).toFixed(0) + " s");
        const samples = Array.isArray(data.samples) ? data.samples : [];
        $('#speedtest-live-progress')
            .css('width', percent + '%')
            .attr('aria-valuenow', percent.toFixed(0))
            .toggleClass('progress-bar-warning', active)
            .toggleClass('progress-bar-success', phase === 'complete')
            .toggleClass('progress-bar-danger', phase === 'error')
            .toggleClass('active progress-bar-striped', active && !samples.length);
        speedtestRenderPhaseTrack(phase, active);
        if (!active) {
            $('.opn-gauge').removeClass('is-measuring');
            return; // A completed run uses the final totals, not its last live samples.
        }

        const download = speedtestSamplesByDirection(samples, 'download').slice(-1)[0];
        const upload = speedtestSamplesByDirection(samples, 'upload').slice(-1)[0];
        const readings = {download: download?.value, upload: upload?.value, latency: data.latency};
        const measuring = {
            download: ['measuring-download', 'measuring-throughput'].includes(phase),
            upload: ['measuring-upload', 'measuring-throughput'].includes(phase),
            latency: ['measuring-latency', 'measuring-ping'].includes(phase)
        };
        Object.keys(speedtestGauges).forEach(function(kind) {
            if (speedtestHasReading(readings[kind])) {
                speedtestSetGauge(kind, readings[kind], true);
            }
            const read = speedtestGauges[kind].target != null;
            $('.opn-gauge[data-gauge="' + kind + '"]').toggleClass('is-measuring', measuring[kind]);
            $('#' + kind + '-gauge-detail').text(measuring[kind]
                ? (read ? "{{ lang._('Measuring live') }}" : "{{ lang._('Measuring - waiting for a reading') }}")
                : (read ? "{{ lang._('Last live reading') }}" : "{{ lang._('Waiting') }}"));
        });

        const hasSamples = speedtestRenderActivityChart(
            samples,
            '#opn-live-download',
            '#opn-live-upload'
        );
        $('#speedtest-live-chart,#speedtest-run-details').toggle(hasSamples);
    }

    function speedtestStopProgressPolling() {
        if (speedtestProgressTimer !== null) {
            clearInterval(speedtestProgressTimer);
            speedtestProgressTimer = null;
        }
    }

    function speedtestPollProgress() {
        if (!speedtestRunRequestActive || speedtestProgressRequest) {
            return;
        }
        const sequence = speedtestRunSequence;
        speedtestProgressRequest = true;
        ajaxCall("/api/speedtest/service/progress", {}, function(data, status) {
            if (sequence !== speedtestRunSequence) {
                return;
            }
            speedtestProgressRequest = false;
            if (speedtestRunRequestActive && status === 'success' && data?.active) {
                speedtestRenderProgress(data);
            }
        });
    }

    function speedtestStatReload() {
        ajaxCall(url = "/api/speedtest/service/showstat", sendData = {}, callback = function(l, status) {
            if (!l || l.error) {
                return;
            }
            $('#stat_samples').text(l.samples);
            $('#stat_latency').text(l.latency.avg + " ms");
            $('#stat_latency_range').text(
                "{{ lang._('min') }} " + l.latency.min + " / " +
                "{{ lang._('max') }} " + l.latency.max + " ms"
            );
            $('#stat_download').text(l.download.avg + " Mbps");
            $('#stat_download_range').text(
                "{{ lang._('min') }} " + l.download.min + " / " +
                "{{ lang._('max') }} " + l.download.max + " Mbps"
            );
            $('#stat_upload').text(l.upload.avg + " Mbps");
            $('#stat_upload_range').text(
                "{{ lang._('min') }} " + l.upload.min + " / " +
                "{{ lang._('max') }} " + l.upload.max + " Mbps"
            );
        });
    }

    function speedtestLogReload() {
        ajaxCall(url = "/api/speedtest/service/showlog", sendData = {}, callback = function(l, status) {
            if (!Array.isArray(l)) {
                speedtestRenderHistory([]);
                return;
            }
            speedtestRenderHistory(l);
        });
    }

    function speedtestResultDetails(row) {
        try {
            const details = JSON.parse(row[13] || "{}");
            return details && typeof details === "object" ? details : {};
        } catch (error) {
            return {};
        }
    }

    function speedtestResultTarget(row, details) {
        const server = (details && details.server) || {};
        if (server.name) {
            return server.name;
        }
        const serverId = row[9] === "cloudflare" && row[2] === "edge" ? "" : row[2];
        return [serverId, row[3]].filter(function(value) { return value; }).join(" ");
    }

    function speedtestProviderName(provider) {
        const match = speedtestProviders.find(function(item) {
            return item.id === provider;
        });
        return match ? match.label : provider;
    }

    function speedtestClientLocation(client) {
        if (!client || typeof client !== "object") {
            return "";
        }
        const location = [
            client.city,
            client.region || client.region_name,
            client.country || client.country_name
        ].filter(function(value) { return value; });
        let coordinates = client.loc || client.location || client.coordinates;
        if (!coordinates && (client.lat || client.latitude) && (client.lon || client.longitude)) {
            coordinates = (client.lat || client.latitude) + ", " + (client.lon || client.longitude);
        } else if (coordinates && typeof coordinates === "object") {
            coordinates = [
                coordinates.latitude || coordinates.lat,
                coordinates.longitude || coordinates.lon
            ].filter(function(value) { return value !== undefined && value !== ""; }).join(", ");
        }
        if (coordinates) {
            location.push(String(coordinates));
        }
        return location.join(", ");
    }

    function speedtestClientNetwork(client) {
        if (!client || typeof client !== "object") {
            return "";
        }
        return [
            client.isp,
            client.org || client.as_name,
            client.asn || client.as,
            client.timezone
        ].filter(function(value) { return value; }).join(" / ");
    }

    function speedtestShowResultDetail(row) {
        const details = speedtestResultDetails(row);
        const client = details.client || {};
        const server = details.server || {};
        const network = details.network || {};
        const selection = details.selection || {};
        const samples = details.samples || [];
        const fields = [];
        const addField = function(label, value, url) {
            if (value === null || value === undefined || value === "") {
                return;
            }
            fields.push(
                $('<dt>').text(label),
                $('<dd>').append(speedtestReference(value, url))
            );
        };
        addField("{{ lang._('Date') }}", speedtestLocalTimestamp(row[0]));
        addField("{{ lang._('Network') }}", speedtestProviderName(row[9]), speedtestProviderSite(row[9]));
        addField(
            "{{ lang._('Target') }}",
            speedtestResultTarget(row, details),
            speedtestRecordedTargetUrl(selection, server)
        );
        addField("{{ lang._('External IP') }}", client.ip || row[1]);
        addField("{{ lang._('Location') }}", speedtestClientLocation(client));
        addField("{{ lang._('ISP / network') }}", speedtestClientNetwork(client));
        if (network.route) {
            addField(
                "{{ lang._('Measurement route') }}",
                [
                    network.route.interface ? "interface " + network.route.interface : "",
                    network.route.localAddress ? "source " + network.route.localAddress : "",
                    network.route.gateway ? "gateway " + network.route.gateway : ""
                ].filter(function(value) { return value; }).join(" \u2022 ")
            );
        }
        addField("{{ lang._('Download') }}", row[5] + " Mbps");
        addField("{{ lang._('Upload') }}", row[6] + " Mbps");
        addField(
            "{{ lang._('Latency / jitter') }}",
            row[7] + " ms / " + (
                row[10] === "" ? "{{ lang._('not supplied') }}" : row[10] + " ms"
            )
        );
        addField(
            "{{ lang._('Packet loss') }}",
            row[14] === ""
                ? "{{ lang._('Not reported by this provider') }}"
                : row[14] + "% " + (row[15] ? "(" + row[15] + ")" : "")
        );
        addField("{{ lang._('Selection') }}", selection.method ? speedtestSelectionLabel(selection) : "");
        addField(
            "{{ lang._('Network details') }}",
            Object.keys(network).length ? JSON.stringify(network) : ""
        );
        addField("{{ lang._('Warnings') }}", (details.warnings || []).join(" \u2022 "));
        addField("{{ lang._('Shareable result') }}", row[8]);
        $('#speedtest-result-title').text(
            speedtestProviderName(row[9]) + " \u2014 " + speedtestLocalTimestamp(row[0])
        );
        $('#speedtest-result-fields').empty().append(fields);
        const hasTimeline = speedtestRenderActivityChart(
            samples,
            '#opn-result-download',
            '#opn-result-upload'
        );
        const hasLiveSamples = samples.some(function(sample) {
            return !sample.summary;
        });
        $('#speedtest-result-timeline-chart').toggle(hasTimeline);
        $('#speedtest-result-timeline-note').text(
            hasTimeline && hasLiveSamples
                ? "{{ lang._('Captured transfer activity for this measurement') }}"
                : "{{ lang._('This source reported final totals only; no intermediate samples were available.') }}"
        );
        speedtestRenderSelectionEvidence('#speedtest-history-evidence', selection, server);
        $('#speedtest-result-inspector').show();
    }

    function speedtestRenderResults(filter) {
        const term = (filter || "").toLowerCase();
        const body = $('#speedtest-results-body').empty();
        const rows = speedtestResults.filter(function(row) {
            const details = speedtestResultDetails(row);
            return !term || [
                row.join(" "),
                JSON.stringify(details)
            ].join(" ").toLowerCase().indexOf(term) !== -1;
        });
        rows.forEach(function(row) {
            const details = speedtestResultDetails(row);
            const client = details.client || {};
            const location = speedtestClientLocation(client);
            const trigger = $('<button>')
                .addClass('btn btn-xs btn-default')
                .text("{{ lang._('View') }}")
                .on('click', function(event) {
                    event.stopPropagation();
                    speedtestShowResultDetail(row);
                });
            $('<tr>')
                .append($('<td>')
                    .text(speedtestLocalTimestamp(row[0]))
                    .attr('title', speedtestFormat(row[0]) + " UTC"))
                .append($('<td>').text(speedtestProviderName(row[9])))
                .append($('<td>').text(speedtestResultTarget(row, details)))
                .append($('<td>').text(
                    [client.ip || row[1], location].filter(function(value) { return value; }).join(" \u2014 ")
                ))
                .append($('<td>').text(parseFloat(row[5] || 0).toFixed(2) + " Mbps"))
                .append($('<td>').text(parseFloat(row[6] || 0).toFixed(2) + " Mbps"))
                .append($('<td>').text(parseFloat(row[7] || 0).toFixed(2) + " ms"))
                .append($('<td>').text(
                    row[14] === "" ? "\u2014" : parseFloat(row[14]).toFixed(2) + "%"
                ))
                .append($('<td>').append(trigger))
                .on('click', function() {
                    speedtestShowResultDetail(row);
                })
                .appendTo(body);
        });
        $('#speedtest-results-empty').toggle(rows.length === 0);
    }

    function speedtestResultsReload() {
        ajaxCall(url = "/api/speedtest/service/results/5000", sendData = {}, callback = function(data, status) {
            if (!Array.isArray(data)) {
                $('#speedtest-results-body').empty();
                $('#speedtest-results-empty').show();
                return;
            }
            speedtestResults = data;
            speedtestRenderResults($('#speedtest-results-search').val());
        });
    }

    function speedtestAboutReload() {
        ajaxCall(url = "/api/speedtest/service/about", sendData = {}, callback = function(data, status) {
            if (!data || data.error) {
                $('#speedtest-about-loading').text(
                    data && data.error ? data.error : "{{ lang._('Package information is unavailable.') }}"
                );
                return;
            }
            const packageInfo = data.package || {};
            const runtime = data.runtime || {};
            $('#speedtest-about-version').text(packageInfo.product_version || "{{ lang._('development') }}");
            $('#speedtest-about-abi').text(
                [packageInfo.product_abi, packageInfo.product_arch || runtime.architecture]
                    .filter(function(value) { return value; })
                    .join(" / ")
            );
            $('#speedtest-about-hash').text(
                packageInfo.product_hash || "{{ lang._('not packaged') }}"
            );
            const clients = Array.isArray(data.dependencies)
                ? data.dependencies.filter(component => component.dependency?.package)
                : [];
            $('#speedtest-about-clients').toggle(clients.length > 0);
            const body = $('#speedtest-about-dependencies').empty();
            clients.forEach(function(dependency) {
                const available = dependency.status === "available";
                const name = dependency.website
                    ? $('<a>')
                        .attr('href', dependency.website)
                        .attr('target', '_blank')
                        .attr('rel', 'noopener noreferrer')
                        .text(dependency.name)
                    : $('<span>').text(dependency.name);
                $('<tr>')
                    .append($('<td>').append(name))
                    .append($('<td>').text(dependency.version || "\u2014"))
                    .append($('<td>').text(dependency.role || ""))
                    .append(
                        $('<td>').append(
                            $('<span>')
                                .addClass('label ' + (available ? 'label-success' : 'label-danger'))
                                .text(dependency.status)
                        )
                    )
                    .appendTo(body);
            });
            $('#speedtest-about-loading').hide();
            $('#speedtest-about-content').show();
        });
    }

    function speedtestProviderPackageButton(provider, action, label, icon) {
        return $('<button>')
            .addClass('btn btn-default btn-sm')
            .attr('type', 'button')
            .css('margin-right', '0.4rem')
            .text(label + ' ')
            .append($('<i>').addClass(icon))
            .on('click', function() {
                const button = $(this);
                const status = $('#speedtest-provider-install-status').hide();
                button.prop('disabled', true).find('i').attr('class', 'fa fa-spinner fa-pulse');
                ajaxCall(
                    url = "/api/speedtest/service/" + action + "/" +
                        encodeURIComponent(provider.dependency.installProvider),
                    sendData = {},
                    callback = function(result, requestStatus) {
                        button.prop('disabled', false).find('i').attr('class', icon);
                        const error = result?.error || (requestStatus !== 'success' || !result
                            ? "{{ lang._('Unable to update the provider dependency.') }}"
                            : '');
                        status
                            .removeClass('alert-info alert-success alert-danger')
                            .addClass(error ? 'alert-danger' : 'alert-success')
                            .text(error || (typeof result === "string"
                                ? result
                                : "{{ lang._('Provider dependency updated.') }}"))
                            .show();
                        if (!error) {
                            speedtestReloadProviders();
                            speedtestServerlistReload();
                            speedtestAboutReload();
                        }
                    }
                );
            });
    }

    function speedtestPhaseIndex(phase) {
        if (["preparing", "selecting-target", "target-selected", "preparing-transfer"].includes(phase)) {
            return 0;
        }
        if (["measuring-latency", "measuring-ping"].includes(phase)) {
            return 1;
        }
        if (phase === "measuring-download") {
            return 2;
        }
        if (phase === "measuring-upload" || phase === "measuring-throughput") {
            return 3;
        }
        if (phase === "complete") {
            return 4;
        }
        return -1;
    }

    function speedtestRenderPhaseTrack(phase, active) {
        const index = speedtestPhaseIndex(phase);
        $('.opn-phase-track li').each(function(position) {
            const item = $(this);
            item.removeClass('is-active is-complete').removeAttr('aria-current');
            if (phase === "complete" || position < index) {
                item.addClass('is-complete');
            } else if (active && position === index) {
                item.addClass('is-active').attr('aria-current', 'step');
            }
        });
    }

    function speedtestProviderToggle(provider, enabled) {
        const endpoint = "/api/speedtest/settings/toggle_provider/" +
            encodeURIComponent(provider.id) + "/" + (enabled ? "1" : "0");
        ajaxCall(endpoint, {}, function(result, status) {
            if (status !== 'success' || result?.result !== 'saved') {
                $('#speedtest-provider-install-status')
                    .removeClass('alert-info alert-success').addClass('alert-danger')
                    .text(result?.error || "{{ lang._('Unable to update provider state.') }}")
                    .show();
                speedtestReloadProviders();
                return;
            }
            speedtestReconcileProviderDependency(provider.id, function() {
                speedtestReloadProviders();
                speedtestRefreshServers(true);
                speedtestServerlistReload();
                speedtestAboutReload();
                speedtestLoadSettingsForms();
            });
        });
    }

    function speedtestReconcileProviderDependency(
        providerId, callback, feedback = $('#speedtest-provider-install-status')
    ) {
        feedback.hide().removeClass('alert-info alert-success alert-danger');
        ajaxCall("/api/speedtest/service/providerlist", {}, function(data, status) {
            if (status !== 'success' || !Array.isArray(data?.providers)) {
                feedback.addClass('alert-danger')
                    .text(data?.error || "{{ lang._('Unable to check the provider dependency.') }}")
                    .show();
                callback();
                return;
            }
            const provider = data.providers.find(function(item) {
                return item.id === providerId;
            });
            const dependency = provider && provider.dependency;
            let action = "";
            let activity = "";
            if (dependency && dependency.installRequired) {
                action = "installprovider";
                activity = "{{ lang._('Installing the client required by the enabled provider...') }}";
            } else if (dependency && dependency.removeAllowed) {
                action = "removeprovider";
                activity = "{{ lang._('Removing the client no longer needed by any enabled provider...') }}";
            }
            if (!action) {
                callback();
                return;
            }
            feedback.addClass('alert-info').text(activity).show();
            ajaxCall(
                "/api/speedtest/service/" + action + "/" +
                    encodeURIComponent(dependency.installProvider),
                {},
                function(result, requestStatus) {
                    const failed = requestStatus !== 'success' || !result ||
                        result.error || result.result === "failed";
                    feedback
                        .removeClass('alert-info')
                        .addClass(failed ? 'alert-danger' : 'alert-success')
                        .text(failed
                            ? result?.error ||
                                "{{ lang._('Unable to update the provider dependency.') }}"
                            : (typeof result === "string"
                                ? result
                                : "{{ lang._('Provider dependency updated.') }}"));
                    callback();
                }
            );
        });
    }

    function speedtestRenderProviderProfile(provider) {
        const profile = provider.profile || {};
        $('#speedtest-provider-description-' + provider.id).text(
            [
                profile.trust || "",
                profile.data ? "{{ lang._('Data') }}: " + profile.data : ""
            ].filter(function(value) { return value; }).join(" ")
        );
        const links = $('#speedtest-provider-links-' + provider.id).empty();
        [
            ["{{ lang._('Website') }}", profile.website || provider.website],
            ["{{ lang._('Source') }}", profile.source],
            ["{{ lang._('Privacy / policy') }}", profile.privacy],
            ["{{ lang._('Terms') }}", profile.terms]
        ].forEach(function(link) {
            if (link[1]) {
                $('<a>')
                    .attr('href', link[1])
                    .attr('target', '_blank')
                    .attr('rel', 'noopener noreferrer')
                    .text(link[0])
                    .appendTo(links);
            }
        });
    }

    function speedtestRenderProviderOverview(data) {
        const body = $('#speedtest-provider-overview-body').empty();
        const providers = Array.isArray(data.providers) ? data.providers : [];
        if (!providers.length) {
            $('<tr>').append(
                $('<td>').attr('colspan', 6).addClass('text-muted')
                    .text("{{ lang._('No provider status is available.') }}")
            ).appendTo(body);
            return;
        }
        providers.forEach(function(provider) {
            const profile = provider.profile || {};
            const dependency = provider.dependency || {};
            const name = $('<td>').addClass('provider-name')
                .append($('<strong>').text(provider.label))
                .append($('<small>').text([
                    profile.operator ? "\u00a9 " + profile.operator : "",
                    data.selectionMode === 'preferred' && provider.preferred
                        ? "{{ lang._('Default network') }}"
                        : "",
                    dependency.package
                        ? (dependency.available
                            ? "{{ lang._('Client available') }}"
                            : "{{ lang._('Client required when enabled') }}")
                        : "{{ lang._('Built into this plugin') }}",
                    provider.source || ""
                ].filter(function(value) { return value; }).join(" \u2022 ")));
            const enabled = $('<td>').append(
                $('<label>').addClass('opn-provider-switch')
                    .append(
                        $('<input>')
                            .attr('type', 'checkbox')
                            .attr('aria-label', provider.label)
                            .prop('checked', Boolean(provider.enabled))
                            .prop(
                                'disabled',
                                Boolean(
                                    provider.requiresConsent &&
                                    !provider.consented &&
                                    !provider.enabled
                                )
                            )
                            .attr(
                                'title',
                                provider.requiresConsent && !provider.consented
                                    ? "{{ lang._('Review consent in provider settings first') }}"
                                    : ""
                            )
                            .on('change', function() {
                                $(this).prop('disabled', true);
                                speedtestProviderToggle(provider, this.checked);
                            })
                    )
                    .append($('<span>').text(
                        provider.enabled ? "{{ lang._('On') }}" : "{{ lang._('Off') }}"
                    ))
            );
            const status = $('<td>').append(
                $('<span>')
                    .addClass('label ' + (
                        provider.enabled && provider.available
                            ? 'label-success'
                            : provider.enabled
                                ? 'label-danger'
                                : 'label-default'
                    ))
                    .text(
                        provider.enabled && provider.available
                            ? "{{ lang._('Available') }}"
                            : provider.enabled
                                ? "{{ lang._('Unavailable') }}"
                                : "{{ lang._('Disabled') }}"
                    )
            ).append($('<div>').addClass('text-muted small')
                .text(provider.message || ""));
            const capabilities = $('<td>');
            (provider.capabilities || []).forEach(function(capability) {
                $('<span>')
                    .addClass('opn-provider-capability')
                    .text(capability.replace(/[-_]/g, " "))
                    .appendTo(capabilities);
            });
            const refreshed = Number(data.catalogUpdatedAt || speedtestSettings.lastRefresh || 0);
            const targetSummary = [
                (provider.activeServers || 0) + " / " +
                    (provider.configuredServers || 0) + " {{ lang._('targets active') }}",
                refreshed
                    ? "{{ lang._('Catalog checked') }} " +
                        new Date(refreshed * 1000).toLocaleString()
                    : "{{ lang._('Catalog not checked yet') }}"
            ].join(" \u2014 ");
            const targets = $('<td>').text(targetSummary);
            if (provider.enabled && provider.supportsPublicDiscovery) {
                targets.append(
                    $('<button>')
                        .addClass('btn btn-link btn-xs')
                        .attr('type', 'button')
                        .attr('data-speedtest-refresh-provider', provider.id)
                        .text("{{ lang._('Check updates') }}")
                );
            }
            targets.append(
                $('<button>')
                    .addClass('btn btn-link btn-xs')
                    .attr('type', 'button')
                    .attr('data-speedtest-settings-provider', provider.id)
                    .text("{{ lang._('Configure') }}")
            );
            const facts = $('<td>').append(
                $('<details>').addClass('opn-provider-facts')
                    .append($('<summary>').text("{{ lang._('View provider facts') }}"))
                    .append(
                        $('<dl>')
                            .append($('<dt>').text("{{ lang._('Operator') }}"))
                            .append($('<dd>').text(profile.operator || ""))
                            .append($('<dt>').text("{{ lang._('History') }}"))
                            .append($('<dd>').text(profile.since || ""))
                            .append($('<dt>').text("{{ lang._('Discovery') }}"))
                            .append($('<dd>').text(profile.discovery || ""))
                            .append($('<dt>').text("{{ lang._('License') }}"))
                            .append($('<dd>').text(profile.license || ""))
                            .append($('<dt>').text("{{ lang._('Data') }}"))
                            .append($('<dd>').text(profile.data || ""))
                            .append($('<dt>').text("{{ lang._('Trust note') }}"))
                            .append($('<dd>').text(profile.trust || ""))
                            .append($('<dt>').text("{{ lang._('Source') }}"))
                            .append(
                                $('<dd>').append(
                                    profile.source
                                        ? $('<a>').attr('href', profile.source)
                                            .attr('target', '_blank')
                                            .attr('rel', 'noopener noreferrer')
                                            .text("{{ lang._('Official source') }}")
                                        : $('<span>').text("\u2014")
                                )
                            )
                    )
            );
            $('<tr>')
                .append(name)
                .append(enabled)
                .append(status)
                .append(capabilities)
                .append(targets)
                .append(facts)
                .appendTo(body);
            speedtestRenderProviderProfile(provider);
        });
    }

    function speedtestRenderProviderStatus(data) {
        speedtestProviders = data.providers;
        const select = $('#speedtest-provider');
        const previous = select.val();
        select.find('option:not([value="auto"])').remove();
        const installs = $('#speedtest-provider-installs').empty();
        speedtestProviders.forEach(function(provider) {
            const dependency = provider.dependency || {};
            if (dependency.installRequired) {
                speedtestProviderPackageButton(
                    provider,
                    "installprovider",
                    "{{ lang._('Install required client') }}" +
                        " {{ lang._('for') }} " + provider.label,
                    "fa fa-download"
                ).appendTo(installs);
            } else if (dependency.removeAllowed) {
                speedtestProviderPackageButton(
                    provider,
                    "removeprovider",
                    "{{ lang._('Remove') }} " + dependency.package +
                        " {{ lang._('installed by Speedtest') }}",
                    "fa fa-trash"
                ).appendTo(installs);
            }
            const available = provider.enabled && provider.available;
            const suffix = provider.enabled ? "{{ lang._('unavailable') }}" : "{{ lang._('disabled') }}";
            $('<option>')
                .val(provider.id)
                .prop("disabled", !available)
                .text(provider.label + (available ? "" : " (" + suffix + ")"))
                .appendTo(select);
        });
        speedtestRenderProviderOverview(data);
        $('#speedtest-provider option[value="auto"]').text(
            {
                preferred: "{{ lang._('Default network first') }}",
                adaptive: "{{ lang._('Adaptive') }}",
                latency: "{{ lang._('Lowest live latency') }}"
            }[data.selectionMode] || "{{ lang._('Automatic') }}"
        );
        const preserve = speedtestProviders.some(function(provider) {
            return provider.id === previous && provider.enabled && provider.available;
        });
        select.val(preserve ? previous : 'auto');
        speedtestRenderServers();
        const available = speedtestHasProvider();
        $('#speedtest-provider-loading')
            .removeClass('alert-info alert-danger').addClass('alert-warning')
            .text("{{ lang._('No measurement provider is available. Review providers in Settings.') }}")
            .toggle(!available);
        speedtestSyncRunControls();
    }

    function speedtestReloadProviders() {
        ajaxCall("/api/speedtest/service/providerlist", {}, function(data, status) {
            if (status !== 'success' || !Array.isArray(data?.providers)) {
                const message = data?.error || "{{ lang._('Unable to load measurement providers.') }}";
                $('#speedtest-provider-loading').removeClass('alert-info alert-warning')
                    .addClass('alert-danger').text(message).show();
                $('#speedtest-provider-overview-body').empty().append(
                    $('<tr>').append($('<td>').attr('colspan', 6).text(message))
                );
                return;
            }
            speedtestRenderProviderStatus(data);
        });
    }

    function speedtestRenderServers() {
        const selectedProvider = $('#speedtest-provider').val() || 'auto';
        const select = $('#speedtest-server');
        const prior = select.find('option:selected');
        const previousKey = prior.val();
        const previousProvider = prior.attr('data-provider');
        select.empty();
        $('<option>').val('auto').text(
            selectedProvider === 'auto'
                ? "{{ lang._('Automatic best target') }}"
                : "{{ lang._('Best target in this network') }}"
        ).appendTo(select);
        const groups = {};
        speedtestServers.forEach(function(server) {
            if (selectedProvider !== 'auto' && server.provider !== selectedProvider) {
                return;
            }
            if (!groups[server.provider]) {
                const label = (speedtestProviders.find(function(provider) {
                    return provider.id === server.provider;
                }) || {}).label || server.provider;
                groups[server.provider] = $('<optgroup>').attr('label', label).appendTo(select);
            }
            const parts = [server.name, server.location, server.country].filter(function(value) {
                return value;
            });
            const serverKey = server.uuid || server.serverId || 'auto';
            $('<option>')
                .val(serverKey)
                .attr('data-provider', server.provider)
                .text(parts.join(", "))
                .prop('selected', serverKey === previousKey && server.provider === previousProvider)
                .appendTo(groups[server.provider]);
        });
    }

    function speedtestServerlistReload() {
        $('#speedtest-server').attr('aria-busy', 'true');
        ajaxCall("/api/speedtest/service/serverlist/all", {}, function(data, status) {
            $('#speedtest-server').removeAttr('aria-busy');
            const loaded = status === 'success' && Array.isArray(data);
            speedtestServers = loaded ? data : [];
            speedtestRenderServers();
            $('#speedtest-target-load-error').text(
                loaded ? '' : (data?.error || "{{ lang._('Unable to load measurement targets.') }}")
            ).toggle(!loaded);
        });
    }

    function speedtestRefreshServers(automatic, provider = "all") {
        $('#refreshServersAct_progress').addClass('fa fa-spinner fa-pulse');
        ajaxCall(
            url = "/api/speedtest/settings/refresh_servers/" +
                encodeURIComponent(provider) + "/" + (automatic ? "1" : "0"),
            sendData = {},
            callback = function(data, status) {
                $('#refreshServersAct_progress').removeClass('fa fa-spinner fa-pulse');
                if (data && data.error) {
                    $('#speedtest-refresh-status').text(data.error).show();
                    speedtestServerlistReload();
                    return;
                }
                if (data && (data.status === 'unchanged' || data.status === 'disabled')) {
                    speedtestServerlistReload();
                    return;
                }
                if (automatic) {
                    $('#speedtest-refresh-status').hide();
                } else {
                    $('#speedtest-refresh-status')
                        .removeClass('alert-warning')
                        .addClass('alert-success')
                        .text("{{ lang._('Public target lists refreshed') }}" +
                            ": " + (data.discovered || 0) + " {{ lang._('targets') }}." +
                            ((data.warnings || []).length ? " " + data.warnings.join(" ") : ""))
                        .show();
                }
                $("#{{publicServerGrid['table_id']}}").bootgrid("reload");
                $("#{{serverGrid['table_id']}}").bootgrid("reload");
                speedtestSettings.lastRefresh = Math.floor(Date.now() / 1000).toString();
                speedtestServerlistReload();
            }
        );
    }

    function speedtestIsAdaptive(selection) {
        return selection.method === 'adaptive-provider-ranking' ||
            (selection.mode || selection.selectionFactors?.mode) === 'adaptive';
    }

    function speedtestSelectionLabel(selection) {
        if (selection.method === 'manual') {
            return "{{ lang._('Target selected manually') }}";
        }
        if (speedtestIsAdaptive(selection)) {
            return "{{ lang._('Adaptive') }}";
        }
        if (selection.mode === 'preferred') {
            return "{{ lang._('Default network first') }}";
        }
        if (selection.method === 'lowest-live-latency') {
            return "{{ lang._('Lowest live target latency and jitter') }}";
        }
        if (selection.method === 'latency-fallback') {
            return "{{ lang._('First selected target failed; retried the next healthy target') }}";
        }
        return "{{ lang._('The most responsive target was selected automatically') }}";
    }

    function speedtestEvidenceProvider(target) {
        return target.providerLabel || speedtestProviderName(target.provider) ||
            "{{ lang._('Unknown provider') }}";
    }

    function speedtestEvidenceTarget(target) {
        const provider = speedtestEvidenceProvider(target);
        return [provider, target.server || target.serverId].filter(Boolean).join(" \u2014 ");
    }

    function speedtestWebUrl(value) {
        if (typeof value !== 'string' || !/^https?:\/\/[^/?#]+/i.test(value) ||
            /[\s\\\x00-\x1f\x7f?#]/.test(value)) {
            return '';
        }
        try {
            const url = new URL(value);
            return !url.username && !url.password ? url.href : '';
        } catch (error) {
            return '';
        }
    }

    function speedtestProviderSite(provider) {
        const info = speedtestProviders.find(item => item.id === provider);
        return speedtestWebUrl(info?.profile?.website || info?.website);
    }

    function speedtestReference(label, url) {
        return url
            ? $('<a>').attr({href: url, target: '_blank', rel: 'noopener noreferrer', title: url}).text(label)
            : $('<span>').text(label);
    }

    function speedtestTargetName(probe) {
        return probe.server || probe.serverId || "{{ lang._('Unnamed target') }}";
    }

    function speedtestRecordedTargetUrl(probe, measuredServer) {
        return [probe.serverUrl, measuredServer?.baseUrl, measuredServer?.url, probe.server, probe.serverId]
            .map(speedtestWebUrl).find(Boolean) || '';
    }

    function speedtestTargetLink(probe, measuredServer) {
        const recorded = speedtestRecordedTargetUrl(probe, measuredServer);
        if (recorded) {
            return {url: recorded, current: false};
        }
        if (!probe.serverUuid && !probe.serverId) {
            return {url: '', current: false};
        }
        const matches = speedtestServers.filter(server => (
            server.provider === probe.provider &&
            (probe.serverUuid && server.uuid
                ? probe.serverUuid === server.uuid
                : probe.serverId && String(probe.serverId) === String(server.serverId)) &&
            (!probe.server || probe.server === server.selectionName)
        ));
        const current = matches.length === 1 ? speedtestWebUrl(matches[0].baseUrl) : '';
        return {url: current, current: Boolean(current)};
    }

    function speedtestGroupProbes(probes) {
        const collator = new Intl.Collator(undefined, {numeric: true, sensitivity: 'base'});
        const groups = new Map();
        probes.forEach(function(probe) {
            if (!groups.has(probe.provider)) {
                groups.set(probe.provider, {
                    provider: probe.provider, label: speedtestEvidenceProvider(probe), probes: []
                });
            }
            groups.get(probe.provider).probes.push(probe);
        });
        const ordered = [...groups.values()].sort((a, b) => collator.compare(a.label, b.label));
        ordered.forEach(group => group.probes.sort((a, b) =>
            collator.compare(speedtestTargetName(a), speedtestTargetName(b)) ||
            collator.compare(a.serverId || '', b.serverId || '')
        ));
        return ordered;
    }

    function speedtestSelectedProbe(probe, selection) {
        if (probe.provider !== selection.provider) {
            return false;
        }
        if (probe.serverUuid && selection.serverUuid) {
            return probe.serverUuid === selection.serverUuid;
        }
        if (probe.serverId && selection.serverId) {
            return String(probe.serverId) === String(selection.serverId);
        }
        return Boolean(probe.server && probe.server === selection.server);
    }

    function speedtestEvidenceNumber(value, decimals, unit = "") {
        return speedtestHasReading(value) ? Number(value).toFixed(decimals) + unit : "\u2014";
    }

    function speedtestProbePlot(selected, alternatives) {
        const hasTrace = probe => Array.isArray(probe?.latencySamples) &&
            probe.latencySamples.length > 0 && probe.latencySamples.every(speedtestHasReading);
        if (!hasTrace(selected)) {
            return null;
        }
        const comparison = alternatives.find(hasTrace);
        const series = [selected, comparison].filter(Boolean);
        const maximum = speedtestNiceMaximum(Math.max(...series.flatMap(probe => probe.latencySamples)), 1);
        const count = Math.max(...series.map(probe => probe.latencySamples.length));
        const left = 44, right = 382, top = 14, bottom = 78;
        const x = index => count === 1 ? (left + right) / 2 : left + (right - left) * index / (count - 1);
        const y = value => bottom - (bottom - top) * value / maximum;
        const node = function(tag, attrs, value) {
            const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
            Object.entries(attrs).forEach(([name, attribute]) => element.setAttribute(name, attribute));
            if (value !== undefined) {
                element.textContent = value;
            }
            return element;
        };
        const svg = node('svg', {viewBox: '0 0 400 103', 'aria-hidden': 'true', focusable: 'false'});
        [maximum, maximum / 2, 0].forEach(value => {
            svg.append(
                node('line', {class: 'opn-live-chart-grid', x1: left, x2: right, y1: y(value), y2: y(value)}),
                node('text', {x: left - 6, y: y(value) + 4, 'text-anchor': 'end'}, value.toLocaleString())
            );
        });
        svg.append(node('text', {x: x(0), y: 97, 'text-anchor': 'middle'}, '1'));
        if (count > 1) {
            svg.append(node('text', {x: x(count - 1), y: 97, 'text-anchor': 'middle'}, count));
        }
        const legend = $('<ul>').addClass('opn-probe-legend');
        series.forEach((probe, index) => {
            const samples = probe.latencySamples;
            const css = 'opn-probe-line' + (index ? ' is-comparison' : '');
            svg.append(samples.length === 1
                ? node('circle', {class: css, cx: x(0), cy: y(samples[0]), r: 2})
                : node('polyline', {
                    class: css,
                    points: samples.map((value, i) => x(i) + ',' + y(value)).join(' ')
                }));
            legend.append($('<li>').text(speedtestEvidenceTarget(probe) + ': ' +
                samples.map(value => Number(value).toFixed(2)).join(', ') + ' ms'));
        });
        return $('<figure>').addClass('opn-probe-plot').append(
            $('<figcaption>').text("{{ lang._('Latency by probe number (ms)') }}"), svg, legend
        );
    }

    function speedtestProbeBullets(probes, selected, adaptive, measuredServer) {
        const groups = $('<div>');
        speedtestGroupProbes(probes).forEach(function(group) {
            const list = $('<ul>');
            group.probes.forEach(function(probe) {
                const used = probe === selected;
                const endpoint = speedtestTargetLink(probe, used ? measuredServer : undefined);
                const item = $('<li>').append(
                    $('<strong>').append(speedtestReference(speedtestTargetName(probe), endpoint.url))
                );
                if (used) {
                    item.append(" ", $('<span>').addClass('label label-success').text("{{ lang._('Used') }}"));
                }
                if (endpoint.current) {
                    item.append(" ", $('<small>').text("{{ lang._('(current catalog)') }}"));
                }
                const facts = [];
                if (probe.error) {
                    facts.push("{{ lang._('Probe unavailable:') }} " + probe.error);
                } else {
                    if (speedtestHasReading(probe.latency)) {
                        facts.push("{{ lang._('Median latency:') }} " + speedtestEvidenceNumber(probe.latency, 2, " ms"));
                    }
                    if (speedtestHasReading(probe.jitter)) {
                        facts.push("{{ lang._('Jitter:') }} " + speedtestEvidenceNumber(probe.jitter, 2, " ms"));
                    }
                    if (probe.sampleCount > 0) {
                        facts.push("{{ lang._('Samples:') }} " + probe.sampleCount);
                    }
                    const factors = probe.selectionFactors || {};
                    if (adaptive && factors.historyRuns > 0) {
                        facts.push("{{ lang._('Recent throughput:') }} " +
                            speedtestEvidenceNumber(factors.historyThroughputMbps, 2, " Mbps") +
                            " (" + factors.historyRuns + " {{ lang._('runs') }})");
                    }
                    if (adaptive && speedtestHasReading(probe.selectionScore)) {
                        facts.push("{{ lang._('Score:') }} " + speedtestEvidenceNumber(probe.selectionScore, 4));
                    }
                }
                item.append($('<div>').addClass('opn-probe-meta').text(
                    facts.join(" \u2022 ") || "{{ lang._('No probe measurements available.') }}"
                ));
                list.append(item);
            });
            groups.append($('<section>').addClass('opn-probe-group').append(
                $('<h5>').append(speedtestReference(group.label, speedtestProviderSite(group.provider))),
                list
            ));
        });
        return groups;
    }

    function speedtestRenderSelectionEvidence(selector, selection, measuredServer) {
        const section = $(selector).empty().hide();
        const probes = Array.isArray(selection.probes) ? selection.probes : [];
        if (!probes.length) {
            return;
        }
        const adaptive = speedtestIsAdaptive(selection);
        const selected = probes.find(probe => speedtestSelectedProbe(probe, selection));
        const ranked = probes.filter(probe => !probe.error && speedtestHasReading(probe.selectionScore));
        const alternatives = ranked.filter(probe => probe !== selected);
        section.append($('<h4>').text(adaptive
            ? "{{ lang._('Adaptive target selection') }}"
            : "{{ lang._('Target checks') }}"));
        const target = selected || selection;
        section.append($('<p>').append(
            $('<strong>').text("{{ lang._('Used for this test:') }} "),
            speedtestReference(speedtestEvidenceProvider(target), speedtestProviderSite(target.provider)),
            " \u2014 ",
            speedtestReference(speedtestTargetName(target), speedtestRecordedTargetUrl(target, measuredServer))
        ));
        if (adaptive && selected && speedtestHasReading(selected.latency)) {
            section.append($('<p>').text(
                "{{ lang._('Median latency:') }} " + speedtestEvidenceNumber(selected.latency, 2, " ms") +
                " \u2022 {{ lang._('Jitter:') }} " + speedtestEvidenceNumber(selected.jitter, 2, " ms")
            ));
        }
        if (selection.method === 'latency-fallback') {
            const initial = selection.initialTarget
                ? " {{ lang._('First choice:') }} " + speedtestEvidenceTarget(selection.initialTarget)
                : "";
            section.append($('<p>').text(
                "{{ lang._('The first choice could not complete its transfer. This target completed a retry.') }}" + initial
            ));
        } else if (adaptive && selected && speedtestHasReading(selected.selectionScore)) {
            const nearest = alternatives[0];
            const tied = nearest && Number(nearest.selectionScore) === Number(selected.selectionScore);
            section.append($('<p>').text(
                (tied ? "{{ lang._('Tied for the lowest score:') }}" : "{{ lang._('Lowest score:') }}") + " " +
                speedtestEvidenceNumber(selected.selectionScore, 4) +
                (nearest ? " \u2022 {{ lang._('Next target:') }} " +
                    speedtestEvidenceTarget(nearest) + " (" + speedtestEvidenceNumber(nearest.selectionScore, 4) + ")" : "")
            ));
        }
        if (adaptive) {
            const weights = selected?.selectionFactors?.weights || selection.selectionFactors?.weights;
            const note = weights && !weights.providerPreference &&
                [weights.latency, weights.jitter, weights.history].every(speedtestHasReading)
                ? [
                    Math.round(weights.latency * 100) + "% {{ lang._('median latency') }}",
                    Math.round(weights.jitter * 100) + "% {{ lang._('jitter') }}",
                    Math.round(weights.history * 100) + "% {{ lang._('recent throughput') }}"
                ].join(" \u2022 ") + ". {{ lang._('Sparse history counts less.') }}"
                : "{{ lang._('Scores reflect the rules in effect when the test ran.') }}";
            section.append($('<p>').text("{{ lang._('Lower scores rank higher.') }} " + note));
            const plot = speedtestProbePlot(selected, alternatives);
            if (plot) {
                section.append(plot);
            }
        }
        section.append($('<details>').append(
            $('<summary>').text("{{ lang._('Target checks by provider') }} (" + probes.length + ")"),
            speedtestProbeBullets(probes, selected, adaptive, measuredServer)
        )).show();
    }

    function speedtestRenderResult(result, elapsed) {
        Object.keys(speedtestGauges).forEach(function(kind) {
            speedtestSetGauge(kind, result[kind]);
            const detail = speedtestHasReading(result[kind])
                ? (kind === 'latency' && speedtestHasReading(result.jitter)
                    ? "{{ lang._('Jitter') }} " + Number(result.jitter).toFixed(2) + ' ms'
                    : "{{ lang._('Final result') }}")
                : "{{ lang._('Not reported') }}";
            $('#' + kind + '-gauge-detail').text(detail);
        });
        const provider = result.providerLabel || speedtestProviderName(result.provider);
        $('#speedtest-run-summary').text([provider, result.servername].filter(Boolean).join(" \u2014 ")).show();
        $('#result_provider').text(provider);
        const visibleServerId =
            result.provider === "cloudflare" && result.serverid === "edge"
                ? ""
                : (result.serverid ? "id: " + result.serverid : "");
        $('#result_server').text(
            [visibleServerId, result.servername, result.country]
                .filter(function(value) { return value; })
                .join(" \u2014 ")
        );
        $('#result_packet_loss').text(
            result.packetLossMeasured && result.packetLoss !== null && result.packetLoss !== undefined
                ? Number(result.packetLoss).toFixed(2) + "% " +
                    (result.packetLossMethod ? "(" + result.packetLossMethod + ")" : "")
                : "{{ lang._('Not reported by this provider') }}"
        );
        const client = result.client || {};
        const route = (result.network && result.network.route) ||
            (result.selection && result.selection.route) || {};
        $('#result_route').text([
            route.interface ? "{{ lang._('interface') }} " + route.interface : "",
            route.localAddress ? "{{ lang._('source') }} " + route.localAddress : "",
            route.gateway ? "{{ lang._('gateway') }} " + route.gateway : "",
            route.destination ? "{{ lang._('destination') }} " + route.destination : ""
        ].filter(function(value) { return value; }).join(" \u2022 ") ||
            "{{ lang._('System default route') }}");
        $('#client').text(client.ip || result.clientip || "\u2014");
        $('#client_geo').text([
            speedtestClientLocation(client),
            speedtestClientNetwork(client)
        ].filter(function(value) { return value; }).join(" \u2022 "));
        const resultBox = $('#result').empty();
        if (result.link) {
            $('<a>').attr('href', result.link).attr('target', '_blank').attr('rel', 'noopener noreferrer')
                .text(result.link).appendTo(resultBox);
        } else {
            resultBox.text("\u2014");
        }
        const selection = result.selection || {};
        $('#result_selection').text(speedtestSelectionLabel(selection));
        speedtestRenderSelectionEvidence('#speedtest-run-evidence', selection, result.serverDetails);
        const warnings = result.warnings || [];
        $('#result_warnings_row,#result_warnings').toggle(warnings.length > 0);
        $('#result_warnings').text(warnings.join(" \u2022 "));
        const hasSamples = speedtestRenderActivityChart(
            result.samples || [],
            '#opn-live-download',
            '#opn-live-upload'
        );
        $('#speedtest-live-chart').toggle(hasSamples);
        $('#speedtest-run-details,#speedtest-run-details-fields').show();
        speedtestRenderProgress({phase: 'complete', percent: 100, elapsed: elapsed});
    }

    function speedtestHasProvider() {
        return speedtestProviders.some(function(provider) {
            return provider.enabled && provider.available;
        });
    }

    function speedtestSyncRunControls() {
        $('#reportAct,#reportSettingsAct').prop('disabled', speedtestRunRequestActive || !speedtestHasProvider());
        $('#reportAct_label').text(speedtestRunRequestActive
            ? "{{ lang._('Test running') }}"
            : "{{ lang._('Start speed test') }}");
        $('#reportAct_icon').attr('class', speedtestRunRequestActive ? 'fa fa-spinner fa-pulse' : 'fa fa-play');
    }

    function speedtestRun(provider, target) {
        if (speedtestRunRequestActive || !speedtestHasProvider()) {
            return;
        }
        speedtestRunRequestActive = true;
        speedtestRunSequence += 1;
        speedtestProgressRequest = false;
        speedtestSyncRunControls();
        $('#speedtest-error,#speedtest-run-summary,#speedtest-live-chart,#speedtest-run-details-fields,' +
            '#speedtest-run-evidence').hide();
        $('#speedtest-run-details').prop('open', false).hide();
        speedtestResetGauges("{{ lang._('Waiting') }}");
        speedtestRenderProgress({active: true, phase: 'preparing', percent: 0});
        const startedAt = performance.now();
        speedtestProgressTimer = setInterval(speedtestPollProgress, 500);
        ajaxCall(
            "/api/speedtest/service/run/" + encodeURIComponent(provider) + "/" + encodeURIComponent(target),
            {},
            function(result, status) {
                speedtestRunRequestActive = false;
                speedtestStopProgressPolling();
                speedtestSyncRunControls();
                const elapsed = (performance.now() - startedAt) / 1000;
                if (status !== 'success' || result?.error || !result?.provider) {
                    speedtestResetGauges("{{ lang._('No result') }}");
                    $('#speedtest-run-details').prop('open', false).hide();
                    speedtestRenderProgress({phase: 'error', elapsed: elapsed});
                    $('#speedtest-error').text(
                        result?.error || "{{ lang._('The measurement backend returned no result.') }}"
                    ).show();
                    return;
                }
                speedtestRenderResult(result, elapsed);
                speedtestStatReload();
                speedtestLogReload();
                if ($('#speedtest-results-history').hasClass('active')) {
                    speedtestResultsReload();
                }
            }
        );
    }

    $(document).ready(function() {
        $("#{{publicServerGrid['table_id']}}").UIBootgrid({
            search: '/api/speedtest/settings/search_public_server/',
            toggle: '/api/speedtest/settings/toggle_public_server/'
        });
        $("#{{serverGrid['table_id']}}").UIBootgrid({
            search: '/api/speedtest/settings/search_custom_server/',
            get: '/api/speedtest/settings/get_server/',
            set: '/api/speedtest/settings/set_server/',
            add: '/api/speedtest/settings/add_server/',
            del: '/api/speedtest/settings/del_server/',
            toggle: '/api/speedtest/settings/toggle_server/'
        });

        speedtestLoadSettingsForms();

        speedtestReloadProviders();
        speedtestRefreshServers(true);
        speedtestStatReload();
        speedtestLogReload();
        speedtestAboutReload();
    });

    $(function() {
        $('#speedtest-provider').change(function() {
            speedtestRenderServers();
        });
        $('#refreshServersAct').click(function() {
            speedtestRefreshServers(false);
        });
        $('#speedtest-tabs a[data-toggle="tab"]').on('shown.bs.tab', function(event) {
            const target = $(event.target).attr('href');
            if (target === '#speedtest-settings') {
                $('#speedtest-settings-tabs li.active a').trigger('shown.bs.tab');
            } else if (target === '#speedtest-results-history') {
                speedtestResultsReload();
            }
        });
        $('#speedtest-settings-tabs a[data-toggle="tab"]').on('shown.bs.tab', function(event) {
            const target = $(event.target).attr('href');
            if (target === '#speedtest-settings-targets') {
                $("#{{publicServerGrid['table_id']}}").bootgrid("reload");
                $("#{{serverGrid['table_id']}}").bootgrid("reload");
            } else if (target === '#speedtest-settings-automation') {
                speedtestShaperMssReload();
                speedtestShaperHistoryReload();
            }
        });
        $('#speedtest-results-search').on('input', function() {
            speedtestRenderResults($(this).val());
        });
        $(document).on('click', '[data-speedtest-settings-provider]', function() {
            const provider = $(this).data('speedtest-settings-provider');
            $('#speedtest-tabs a[href="#speedtest-settings"]').tab('show');
            $('#speedtest-settings-tabs a[href="#speedtest-settings-providers"]').tab('show');
            const section = $('[data-provider-settings="' + provider + '"]');
            if (section.length) {
                setTimeout(function() {
                    section[0].scrollIntoView({
                        behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
                            ? 'auto'
                            : 'smooth',
                        block: 'start'
                    });
                }, 180);
            }
        });
        $(document).on('click', '[data-speedtest-refresh-provider]', function() {
            speedtestRefreshServers(false, $(this).data('speedtest-refresh-provider'));
        });
        $('#saveSettingsAct').click(function() {
            saveFormToEndpoint(
                url = "/api/speedtest/settings/set",
                formid = 'frm_speedtest_settings',
                callback_ok = function() {
                    $('#saveSettingsAct_progress').addClass("fa fa-spinner fa-pulse");
                    speedtestLoadSettingsForms(function() {
                        speedtestReloadProviders();
                        speedtestServerlistReload();
                        $('#saveSettingsAct_progress').removeClass("fa fa-spinner fa-pulse");
                    });
                }
            );
        });
        $('.speedtest-provider-save').click(function() {
            const button = $(this).prop('disabled', true);
            const formId = button.data('form-id');
            const providerId = button.data('provider');
            let feedback = button.next('.opn-provider-feedback');
            if (!feedback.length) {
                feedback = $('<div>').addClass('alert opn-provider-feedback').attr('role', 'status')
                    .hide().insertAfter(button);
            }
            saveFormToEndpoint(
                url = "/api/speedtest/settings/set",
                formid = formId,
                callback_ok = function() {
                    speedtestLoadSettingsForms(function() {
                        speedtestReconcileProviderDependency(providerId, function() {
                            speedtestReloadProviders();
                            speedtestServerlistReload();
                            speedtestRefreshServers(true);
                            speedtestAboutReload();
                            button.prop('disabled', false);
                        }, feedback);
                    });
                },
                disable_dialog = false,
                callback_fail = function() {
                    button.prop('disabled', false);
                }
            );
        });

        $('[id="speedtest.shaper.enabled"]').change(speedtestShaperButtons);
        $('#saveScheduleAct').click(function() {
            $('#saveScheduleAct_progress').addClass("fa fa-spinner fa-pulse");
            saveFormToEndpoint(
                url = "/api/speedtest/shaper/set",
                formid = 'frm_speedtest_schedule',
                callback_ok = function(data, status) {
                    $('#saveScheduleAct_progress').removeClass("fa fa-spinner fa-pulse");
                    speedtestShaperFeedback(data, status);
                },
                disable_dialog = false,
                callback_fail = function() {
                    $('#saveScheduleAct_progress').removeClass("fa fa-spinner fa-pulse");
                }
            );
        });
        $('#applyScheduleAct').click(function() {
            $('#applyScheduleAct_progress').addClass("fa fa-spinner fa-pulse");
            saveFormToEndpoint(
                url = "/api/speedtest/shaper/set",
                formid = 'frm_speedtest_schedule',
                callback_ok = function() {
                    ajaxCall("/api/speedtest/shaper/schedule", {}, function(data, status) {
                        $('#applyScheduleAct_progress').removeClass("fa fa-spinner fa-pulse");
                        speedtestShaperFeedback(data, status);
                    });
                },
                disable_dialog = true,
                callback_fail = function() {
                    $('#applyScheduleAct_progress').removeClass("fa fa-spinner fa-pulse");
                }
            );
        });
        $('#saveShaperAct').click(function() {
            $('#saveShaperAct_progress').addClass("fa fa-spinner fa-pulse");
            saveFormToEndpoint(
                url = "/api/speedtest/shaper/set",
                formid = 'frm_speedtest_shaper',
                callback_ok = function(data, status) {
                    $('#saveShaperAct_progress').removeClass("fa fa-spinner fa-pulse");
                    speedtestLoadSettingsForms();
                    speedtestShaperFeedback(data, status);
                    speedtestShaperMssReload();
                },
                disable_dialog = false,
                callback_fail = function() {
                    $('#saveShaperAct_progress').removeClass("fa fa-spinner fa-pulse");
                }
            );
        });
        $('#createShaperAct').click(function() {
            stdDialogConfirm(
                "{{ lang._('Create traffic shaper') }}",
                "{{ lang._('Create the WAN download/upload pipes, queues, and rules on the selected interface where none exist? Rules created here exclude the firewall address so the Speedtest itself is not shaped.') }}",
                "{{ lang._('Yes') }}",
                "{{ lang._('Cancel') }}",
                function() {
                    speedtestShaperSaveAndRun('createShaperAct', "/api/speedtest/shaper/create");
                }
            );
        });
        $('#applyShaperAct').click(function() {
            speedtestShaperSaveAndRun('applyShaperAct', "/api/speedtest/shaper/apply");
        });
        $('#setMssAct').click(function() {
            stdDialogConfirm(
                "{{ lang._('Set MSS clamping') }}",
                "{{ lang._('Set the WAN interface MSS to its MTU and reload the firewall rules?') }}",
                "{{ lang._('Yes') }}",
                "{{ lang._('Cancel') }}",
                function() {
                    $('#setMssAct_progress').addClass("fa fa-spinner fa-pulse");
                    ajaxCall("/api/speedtest/shaper/setmss", {}, function(data, status) {
                        $('#setMssAct_progress').removeClass("fa fa-spinner fa-pulse");
                        speedtestShaperFeedback(data, status);
                        speedtestShaperMssReload();
                    });
                }
            );
        });
        $('#clearShaperHistoryAct').click(function() {
            stdDialogConfirm(
                "{{ lang._('Clear pipe update history') }}",
                "{{ lang._('Clear the saved list of traffic shaper updates?') }}",
                "{{ lang._('Yes') }}",
                "{{ lang._('Cancel') }}",
                function() {
                    $('#clearShaperHistoryAct_progress').addClass("fa fa-spinner fa-pulse");
                    ajaxCall("/api/speedtest/shaper/clearhistory", {}, function(data, status) {
                        $('#clearShaperHistoryAct_progress').removeClass("fa fa-spinner fa-pulse");
                        speedtestShaperFeedback(data, status);
                        speedtestShaperHistoryReload();
                    });
                }
            );
        });

        $('#reportAct').click(function() {
            speedtestRun('auto', 'auto');
        });

        $('#reportSettingsAct').click(function() {
            const selectedServer = $('#speedtest-server').find('option:selected');
            const providerSelection = $('#speedtest-provider').val() || 'auto';
            const server = selectedServer.val() || 'auto';
            const provider = server === 'auto'
                ? providerSelection
                : selectedServer.attr('data-provider') || providerSelection;
            $('#speedtest-tabs a[href="#speedtest-run"]').tab('show').trigger('focus');
            speedtestRun(provider, server);
        });

        $('#deletelogAct').click(function() {
            $('#deletelogAct_progress').addClass("fa fa-spinner fa-pulse");
            ajaxCall(url = "/api/speedtest/service/deletelog", sendData = {}, callback = function() {
                speedtestStatReload();
                speedtestLogReload();
                speedtestResults = [];
                speedtestRenderResults("");
                $('#speedtest-result-inspector').hide();
                $('#deletelogAct_progress').removeClass("fa fa-spinner fa-pulse");
            });
        });

    });
</script>
