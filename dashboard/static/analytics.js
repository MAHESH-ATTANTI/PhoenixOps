"use strict";

(() => {
    let loading = false;

    const byId = id => document.getElementById(id);

    const scenarioNames = {
        nginx_stop: "Nginx Service Stop",
        nginx_package_removal: "Nginx Package Removal",
        website_file_deletion: "Website File Deletion",
        website_content_drift: "Website Content Drift"
    };

    function scenarioName(value) {
        return scenarioNames[value] || value || "Unknown";
    }

    function seconds(value) {
        return typeof value === "number"
            && Number.isFinite(value)
            ? `${value.toFixed(2)}s`
            : "--";
    }

    function create(tag, text, className) {
        const node = document.createElement(tag);

        if (text !== undefined) {
            node.textContent = text;
        }

        if (className) {
            node.className = className;
        }

        return node;
    }

    function messageRow(table, message, columns) {
        table.replaceChildren();

        const row = create("tr");
        const cell = create("td", message);

        cell.colSpan = columns;

        row.appendChild(cell);
        table.appendChild(row);
    }

    function resultBadge(status) {
        const styles = {
            recovered: "healthy",
            escalated: "critical",
            verification_failed: "critical",
            error: "critical",
            skipped: "unknown",
            reconciled: "warning",
            dispatched_unverified: "warning",
            unresolved: "warning",
            success: "healthy",
            failed: "critical"
        };

        return create(
            "span",
            status.replaceAll("_", " ").toUpperCase(),
            `badge ${styles[status] || "unknown"}`
        );
    }

    function renderMetrics(metrics) {
        byId("success-rate").textContent =
            metrics.success_rate === null
                ? "--"
                : `${metrics.success_rate}%`;

        byId("mttd").textContent =
            seconds(metrics.mttd_seconds);

        byId("mttr").textContent =
            seconds(metrics.mttr_seconds);

        byId("remediation-time").textContent =
            seconds(metrics.mean_remediation_seconds);
    }

    function renderRecoveryChart(data) {
        const container = byId("recovery-chart");

        container.replaceChildren();
        container.className = "analytics-chart";

        const metrics = data.metrics;

        if (!data.available || !data.experiments.length) {
            container.appendChild(
                create("p", "Experiment data unavailable.")
            );
            return;
        }

        const summary = create(
            "div",
            undefined,
            "analytics-summary"
        );

        const cards = [
            ["Experiments", metrics.total_experiments],
            ["Recovered", metrics.successful_experiments],
            ["Failed", metrics.failed_experiments],
            ["Scenarios", metrics.scenario_count]
        ];

        for (const [label, value] of cards) {
            const card = create(
                "div",
                undefined,
                "analytics-stat"
            );

            card.append(
                create("strong", String(value)),
                create("span", label)
            );

            summary.appendChild(card);
        }

        container.appendChild(summary);

        const provenance = create(
            "p",
            `${metrics.automatic_reports} automatic reports · `
            + `${metrics.reconstructed_reports} reconstructed reports`,
            "analytics-caption"
        );

        container.appendChild(provenance);

        if (data.read_errors > 0) {
            container.appendChild(
                create(
                    "p",
                    "Some report sources could not be read. "
                    + "Displayed results may be incomplete.",
                    "analytics-warning"
                )
            );
        }

        container.appendChild(
            create("h3", "Recovery Duration by Experiment")
        );

        const valid = data.experiments.filter(
            item => typeof item.recovery_time_seconds
                === "number"
        );

        const maximum = Math.max(
            1,
            ...valid.map(
                item => item.recovery_time_seconds
            )
        );

        data.experiments.forEach((experiment, index) => {
            const row = create(
                "div",
                undefined,
                "chart-row"
            );

            const heading = create(
                "div",
                undefined,
                "chart-heading"
            );

            heading.append(
                create(
                    "span",
                    `${index + 1}. `
                    + scenarioName(experiment.scenario)
                ),
                create(
                    "strong",
                    seconds(experiment.recovery_time_seconds)
                )
            );

            row.appendChild(heading);

            if (
                typeof experiment.recovery_time_seconds
                === "number"
            ) {
                const bar = create(
                    "progress",
                    undefined,
                    "recovery-bar"
                );

                bar.max = maximum;
                bar.value = experiment.recovery_time_seconds;

                bar.setAttribute(
                    "aria-label",
                    scenarioName(experiment.scenario)
                    + " recovery duration"
                );

                bar.title = seconds(
                    experiment.recovery_time_seconds
                );

                row.appendChild(bar);
            }

            const detail = create(
                "details",
                undefined,
                "experiment-detail"
            );

            detail.appendChild(
                create("summary", "View experiment breakdown")
            );

            const fields = [
                [
                    "Detection",
                    seconds(experiment.detection_time_seconds)
                ],
                [
                    "Failure confirmation",
                    seconds(experiment.confirmation_time_seconds)
                ],
                [
                    "Dispatch delay",
                    seconds(experiment.dispatch_delay_seconds)
                ],
                [
                    "Remediation",
                    seconds(experiment.remediation_duration_seconds)
                ],
                [
                    "Total recovery",
                    seconds(experiment.recovery_time_seconds)
                ],
                [
                    "Report type",
                    experiment.report_generation || "Unknown"
                ]
            ];

            for (const [label, value] of fields) {
                detail.appendChild(
                    create("p", `${label}: ${value}`)
                );
            }

            row.appendChild(detail);
            container.appendChild(row);
        });

        container.appendChild(
            create(
                "p",
                "Recovery averages use successful experiments. "
                + "Missing durations are excluded.",
                "analytics-caption"
            )
        );
    }

    function renderExperiments(data) {
        const table = byId("experiments-table");

        if (!data.experiments.length) {
            messageRow(
                table,
                "No experiment reports available.",
                4
            );
            return;
        }

        table.replaceChildren();

        for (const experiment of data.experiments) {
            const row = create("tr");

            const scenario = create("td");

            scenario.append(
                create(
                    "strong",
                    scenarioName(experiment.scenario)
                ),
                create(
                    "small",
                    experiment.hostname,
                    "table-subtitle"
                ),
                create(
                    "small",
                    experiment.report_generation || "Unknown",
                    "table-subtitle"
                )
            );

            row.append(
                scenario,
                create(
                    "td",
                    seconds(experiment.detection_time_seconds)
                ),
                create(
                    "td",
                    seconds(experiment.recovery_time_seconds)
                )
            );

            const result = create("td");

            result.appendChild(
                resultBadge(
                    experiment.success ? "success" : "failed"
                )
            );

            row.appendChild(result);
            table.appendChild(row);
        }
    }

    function renderTimeline(incident) {
        const timeline = create(
            "details",
            undefined,
            "incident-timeline"
        );

        timeline.dataset.incidentId = incident.incident_id;

        timeline.appendChild(
            create(
                "summary",
                `View timeline (${incident.event_count} events)`
            )
        );

        for (const event of incident.timeline) {
            const entry = create(
                "div",
                undefined,
                "timeline-event"
            );

            entry.append(
                create(
                    "strong",
                    event.event.replaceAll("_", " ")
                ),
                create(
                    "small",
                    event.timestamp
                ),
                create(
                    "span",
                    event.level || "UNKNOWN",
                    "timeline-level"
                )
            );

            timeline.appendChild(entry);
        }

        return timeline;
    }

    function renderIncidents(data) {
        const table = byId("incidents-table");

        if (!data.available) {
            messageRow(
                table,
                "Live incident logs unavailable. "
                + "Connect to the AWS control server.",
                5
            );
            return;
        }

        if (!data.incidents.length) {
            messageRow(
                table,
                "No incidents recorded.",
                5
            );
            return;
        }

        const expanded = new Set(
            Array.from(
                table.querySelectorAll("details[open]")
            ).map(item => item.dataset.incidentId)
        );

        table.replaceChildren();

        for (const incident of data.incidents) {
            const row = create("tr");

            row.append(
                create("td", incident.updated_at),
                create("td", incident.hostname),
                create("td", incident.service || "--")
            );

            const eventCell = create("td");

            const timeline = renderTimeline(incident);

            timeline.open = expanded.has(
                incident.incident_id
            );

            eventCell.append(
                create(
                    "span",
                    incident.latest_event.replaceAll("_", " ")
                ),
                timeline
            );

            const statusCell = create("td");

            statusCell.appendChild(
                resultBadge(incident.status)
            );

            row.append(eventCell, statusCell);
            table.appendChild(row);
        }

        if (data.truncated || data.invalid_records > 0) {
            const row = create("tr");
            const cell = create(
                "td",
                "Incident history may be incomplete."
            );

            cell.colSpan = 5;

            row.appendChild(cell);
            table.appendChild(row);
        }
    }

    async function refreshAnalytics() {
        if (loading) return;

        loading = true;

        try {
            const results = await Promise.allSettled([
                fetchJSON("/api/analytics"),
                fetchJSON("/api/incidents")
            ]);

            const [analytics, incidents] = results;

            if (analytics.status === "fulfilled") {
                renderMetrics(analytics.value.metrics);
                renderRecoveryChart(analytics.value);
                renderExperiments(analytics.value);

            } else {
                renderMetrics({
                    success_rate: null,
                    mttd_seconds: null,
                    mttr_seconds: null,
                    mean_remediation_seconds: null
                });

                byId("recovery-chart").textContent =
                    "Recovery analytics unavailable.";

                messageRow(
                    byId("experiments-table"),
                    "Experiment data unavailable.",
                    4
                );
            }

            if (incidents.status === "fulfilled") {
                renderIncidents(incidents.value);

            } else {
                messageRow(
                    byId("incidents-table"),
                    "Incident data unavailable.",
                    5
                );
            }

        } catch (error) {
            console.error("Analytics refresh failed", error);

        } finally {
            loading = false;
        }
    }

    byId("refresh-button").addEventListener(
        "click",
        refreshAnalytics
    );

    refreshAnalytics();

    setInterval(refreshAnalytics, 15000);

})();