fetch('http://127.0.0.1:5000/api/network')
  .then(response => response.json())
  .then(data => {
    document.getElementById('topology').innerText = "Devices:\n" + JSON.stringify(data.devices, null, 2);
    document.getElementById('issues').innerText = "Duplicate IPs:\n" + JSON.stringify(data.duplicate_ips, null, 2);
    document.getElementById('logs').innerText = "Simulation Logs:\n" + data.logs.join('\n');
  })
  .catch(error => {
    document.getElementById('topology').innerText = 'Error fetching network data';
  });
