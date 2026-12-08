"use strict";

const element = (id) => document.getElementById(id);

let refreshing = false;

async function fetchJSON(url) {
    const controller = new AbortController();

    const timeout = setTimeout(
        () => controller.abort(),
        12000
    );

    try {
        const response = await fetch(url, {
            cache: "no-store",
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        return await response.json();

    } finally {
        clearTimeout(timeout);
    }
}

function setText(id, value) {
    element(id).textContent = value;
}

function createBadge(status) {
    const allowed = [
        "healthy",
        "critical",
        "warning",
        "unknown"
    ];

    const normalized = String(
        status || "unknown"
    ).toLowerCase();

    const safeStatus = allowed.includes(normalized)
        ? normalized
        : "unknown";

    const badge = document.createElement("span");

    badge.className = `badge ${safeStatus}`;
    badge.textContent = safeStatus.toUpperCase();

    return badge;
}

function renderChecks(checks) {
    const container = document.createElement("div");
    container.className = "service-checks";

    for (const check of checks) {
        const row = document.createElement("div");
        row.className = "service-check";

        const name = document.createElement("span");
        name.textContent = check.name;

        row.append(
            name,
            createBadge(check.status)
        );

        container.appendChild(row);
    }

    return container;
}

function renderNode(id, host) {
    const node = element(id);

    node.replaceChildren();

    const title = document.createElement("h3");
    title.textContent = host.hostname;

    const address = document.createElement("p");
    address.textContent = host.private_ip;

    const services = document.createElement("p");
    services.textContent = host.services.join(" · ");

    const source = document.createElement("p");

    source.textContent =
        `Health source: ${host.source || "unknown"}`;

    node.append(
        title,
        address,
        services,
        createBadge(host.status),
        source
    );

    if (host.checks && host.checks.length > 0) {
        node.appendChild(
            renderChecks(host.checks)
        );
    }
}

function renderInfrastructure(data) {
    setText("total-hosts", data.total_hosts);

    const healthy = data.hosts.filter(
        host => host.status === "healthy"
    ).length;

    const unknown = data.hosts.some(
        host => host.status === "unknown"
    );

    setText(
        "healthy-hosts",
        unknown ? `${healthy} / ${data.total_hosts} verified`
                : healthy
    );

    const table = element("hosts-table");
    table.replaceChildren();

    const nodeIds = {
        "phoenixops-control": "control-node",
        "phoenixops-web-1": "web-node-1",
        "phoenixops-web-2": "web-node-2"
    };

    for (const host of data.hosts) {
        const row = document.createElement("tr");

        for (const value of [
            host.hostname,
            host.role,
            host.private_ip
        ]) {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        }

        const statusCell = document.createElement("td");

        statusCell.appendChild(
            createBadge(host.status)
        );

        row.appendChild(statusCell);
        table.appendChild(row);

        if (Object.hasOwn(nodeIds, host.hostname)) {
            renderNode(nodeIds[host.hostname], host);
        }
    }
}

function markInfrastructureUnknown() {
    setText("healthy-hosts", "--");

    const badges = document.querySelectorAll(
        ".topology .badge, #hosts-table .badge"
    );

    for (const badge of badges) {
        badge.className = "badge unknown";
        badge.textContent = "UNKNOWN";
    }
}

async function refreshDashboard() {
    if (refreshing) {
        return;
    }

    refreshing = true;

    const button = element("refresh-button");
    const status = element("api-status");

    button.disabled = true;

    try {
        const [health, infrastructure] =
            await Promise.all([
                fetchJSON("/api/health"),
                fetchJSON("/api/infrastructure")
            ]);

        if (health.status !== "healthy") {
            throw new Error("Dashboard API unhealthy");
        }

        renderInfrastructure(infrastructure);

        status.className = "badge healthy";
        status.textContent = "API ONLINE";

        setText(
            "last-updated",
            `Updated: ${new Date().toLocaleTimeString()}`
        );

    } catch (error) {
        status.className = "badge critical";
        status.textContent = "DATA UNAVAILABLE";

        markInfrastructureUnknown();

        console.error("Dashboard refresh failed", error);

    } finally {
        refreshing = false;
        button.disabled = false;
    }
}

element("refresh-button").addEventListener(
    "click",
    refreshDashboard
);

refreshDashboard();

setInterval(refreshDashboard, 15000);