document.addEventListener("DOMContentLoaded", () => {
  const errorMessage = document.getElementById("error-message");
  const nodesList = document.getElementById("nodes-list");
  const edgesList = document.getElementById("edges-list");
  const duplicateIpsList = document.getElementById("duplicate-ips-list");
  const logsElem = document.getElementById("logs");
  const searchInput = document.getElementById("device-search");
  const networkGraphContainer = document.getElementById("network-graph");
  const deviceInfoDiv = document.getElementById("device-info");
  const loadRecommendationsDiv = document.getElementById("load-recommendations");

  let allNodes = [];
  let allEdges = [];
  let allDevices = {};
  let network;

  function renderNetworkGraph(nodes, edges) {
    if (network) {
      network.destroy();
    }

    const visNodes = new vis.DataSet(
      nodes.map(n => ({ id: n, label: n }))
    );
    const visEdges = new vis.DataSet(
      edges.map(e => ({ from: e.from, to: e.to, label: `BW: ${e.bandwidth}` }))
    );

    const data = { nodes: visNodes, edges: visEdges };

    const options = {
      edges: { arrows: 'to', font: { align: 'middle' } },
      layout: {
        improvedLayout: true,
        randomSeed: 12345  // Fixed seed for consistent layout
      },
      interaction: {
        hover: true,
        dragNodes: true,
        dragView: true,
        zoomView: true,
        zoomSpeed: 0.1  // Slower zoom speed for smooth zooming
      },
      physics: {
        stabilization: {
          enabled: true,
          iterations: 200,
          updateInterval: 25,
          onlyDynamicEdges: false,
          fit: true
        },
        barnesHut: {
          springLength: 150,
          springConstant: 0.005,
          damping: 0.3
        }
      }
    };

    network = new vis.Network(networkGraphContainer, data, options);

    network.on("selectNode", (params) => {
      if (!params.nodes.length) return;

      const nodeId = params.nodes[0];
      const device = allDevices[nodeId];
      if (device) {
        deviceInfoDiv.innerHTML = `
          <h5>Device: ${nodeId}</h5>
          <p><strong>IP:</strong> ${device.ip || 'N/A'}</p>
          <p><strong>Model:</strong> ${device.model || 'N/A'}</p>
          <p><strong>OS Version:</strong> ${device.os_version || 'N/A'}</p>
          <p><strong>Interfaces:</strong> ${device.interfaces ? device.interfaces.map(i => i.name).join(', ') : 'N/A'}</p>
          <p><strong>Status:</strong> ${device.status || 'N/A'}</p>
        `;
        deviceInfoDiv.classList.remove("d-none");
        deviceInfoDiv.scrollIntoView({ behavior: "smooth" });
      } else {
        deviceInfoDiv.classList.add("d-none");
        deviceInfoDiv.innerHTML = "";
      }
    });
  }

  function updateLists(filterText = "") {
    const ft = filterText.toLowerCase();

    const filteredNodes = allNodes.filter(n => n.toLowerCase().includes(ft));
    if (nodesList) {
      nodesList.innerHTML = "";
      if (filteredNodes.length === 0) {
        nodesList.innerHTML = '<li class="list-group-item text-muted">No matching devices found.</li>';
      } else {
        filteredNodes.forEach(node => {
          const li = document.createElement("li");
          li.className = "list-group-item";
          li.textContent = node;
          nodesList.appendChild(li);
        });
      }
    }

    const filteredEdges = allEdges.filter(e =>
      ft === "" || e.from.toLowerCase().includes(ft) || e.to.toLowerCase().includes(ft)
    );
    if (edgesList) {
      edgesList.innerHTML = "";
      if (filteredEdges.length === 0) {
        edgesList.innerHTML = '<li class="list-group-item text-muted">No matching connections found.</li>';
      } else {
        filteredEdges.forEach(edge => {
          const li = document.createElement("li");
          li.className = "list-group-item";
          li.textContent = `${edge.from} -> ${edge.to} (Bandwidth: ${edge.bandwidth})`;
          edgesList.appendChild(li);
        });
      }
    }
  }

  if (searchInput) {
    let searchTimeout;
    searchInput.addEventListener("input", e => {
      clearTimeout(searchTimeout);
      searchTimeout = setTimeout(() => {
        updateLists(e.target.value.trim());
      }, 300);
    });
  }

  fetch("/api/network")
    .then(response => {
      if (!response.ok) throw new Error("Network response not ok");
      return response.json();
    })
    .then(data => {
      if (errorMessage?.classList) {
        errorMessage.classList.add("d-none");
      }

      allNodes = data.nodes || [];
      allEdges = data.edges || [];
      allDevices = data.devices || {};

      renderNetworkGraph(allNodes, allEdges);
      updateLists();

      if (duplicateIpsList) {
        duplicateIpsList.innerHTML = "";
        (data.duplicate_ips || []).forEach(dup => {
          const li = document.createElement("li");
          li.className = "list-group-item list-group-item-warning";
          li.textContent = typeof dup === "string" ? dup : dup.join(" - ");
          duplicateIpsList.appendChild(li);
        });
      }

      if (logsElem) {
        logsElem.textContent = (data.logs || []).join("\n");
      }

      // Display load balancing recommendations if available
      if (data.load_recommendations && data.load_recommendations.length > 0) {
        if (loadRecommendationsDiv) {
          loadRecommendationsDiv.innerHTML = "<h4>Load Balancing Recommendations</h4><ul>" +
            data.load_recommendations.map(r => `<li>${r}</li>`).join('') +
            "</ul>";
        }
      } else {
        if (loadRecommendationsDiv) {
          loadRecommendationsDiv.innerHTML = ""; // Clear if none
        }
      }
    })
    .catch(error => {
      console.error("Fetch error:", error);
      if (errorMessage?.classList) {
        errorMessage.classList.remove("d-none");
      }
    });

  const pingBtn = document.getElementById("ping-btn");
  if (pingBtn) {
    pingBtn.addEventListener("click", () => {
      const srcInput = document.getElementById("ping-src");
      const dstInput = document.getElementById("ping-dst");
      const resultDiv = document.getElementById("ping-result");

      if (!srcInput || !dstInput || !resultDiv) return;

      const src = srcInput.value;
      const dst = dstInput.value;

      fetch("/api/ping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ src, dst })
      })
        .then(response => response.json())
        .then(data => {
          if (data.success) {
            resultDiv.textContent = data.message + " Path: " + data.path.join(" -> ");
            resultDiv.classList.remove("text-danger");
            resultDiv.classList.add("text-success");
          } else {
            resultDiv.textContent = data.message;
            resultDiv.classList.remove("text-success");
            resultDiv.classList.add("text-danger");
          }
          srcInput.value = "";
          dstInput.value = "";
        })
        .catch(() => {
          resultDiv.textContent = "Error during ping test.";
          resultDiv.classList.remove("text-success");
          resultDiv.classList.add("text-danger");
        });
    });
  }
});
