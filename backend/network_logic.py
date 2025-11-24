import os
import networkx as nx
import threading
import queue
import time
import random  # for simulating traffic loads


##########################
# Config Parsing Functions
##########################

def parse_config(file_path):
    device = {"name": None, "interfaces": [], "ospf": False}
    current_intf = None
    with open(file_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("hostname"):
                device["name"] = line.split()[1]
            elif line.startswith("interface"):
                if current_intf:
                    # Assign random expected traffic load (Mbps)
                    current_intf["expected_traffic"] = random.randint(10, 100)
                    device["interfaces"].append(current_intf)
                current_intf = {"name": line.split(), "ip": None, "bandwidth": None, "expected_traffic": 0}
            elif line.startswith("ip address") and current_intf:
                parts = line.split()
                if len(parts) >= 3:
                    current_intf["ip"] = parts  # Only IP string here
                else:
                    current_intf["ip"] = None
            elif line.startswith("bandwidth") and current_intf:
                try:
                    current_intf["bandwidth"] = int(line.split())
                except:
                    current_intf["bandwidth"] = None
            elif "router ospf" in line:
                device["ospf"] = True
        if current_intf:
            current_intf["expected_traffic"] = random.randint(10, 100)
            device["interfaces"].append(current_intf)
    return device


def extract_ip(ip_field):
    if isinstance(ip_field, list):
        for item in ip_field:
            if isinstance(item, str):
                parts = item.split('.')
                if len(parts) == 4 and all(p.isdigit() for p in parts):
                    return item
        return None
    elif isinstance(ip_field, str):
        return ip_field
    else:
        return None


def sanitize_ip(ip):
    return extract_ip(ip)


def parse_all_configs(conf_dir="Conf"):
    devices = {}
    for fname in os.listdir(conf_dir):
        if fname.endswith(".dump"):
            full_path = os.path.join(conf_dir, fname)
            device = parse_config(full_path)
            if device and device["name"]:
                primary_ip = None
                for intf in device["interfaces"]:
                    ip = extract_ip(intf.get("ip"))
                    if ip:
                        primary_ip = ip
                        break

                devices[device["name"]] = {
                    "ip": primary_ip,
                    "model": "Cisco Model XYZ",
                    "os_version": "15.2(3)M",
                    "interfaces": device["interfaces"],
                    "status": "active",
                    "ospf": device["ospf"],
                    "raw": device
                }
    return devices


##########################
# Topology Functions
##########################

def same_subnet(ip1, ip2):
    ip1 = sanitize_ip(ip1)
    ip2 = sanitize_ip(ip2)
    if not ip1 or not ip2:
        return False
    return ".".join(ip1.split(".")[:3]) == ".".join(ip2.split(".")[:3])


def build_topology(devices):
    G = nx.Graph()
    for dev_name, dev_info in devices.items():
        G.add_node(dev_name, data=dev_info)

    for d1_name, d1_info in devices.items():
        for d2_name, d2_info in devices.items():
            if d1_name == d2_name:
                continue
            for i1 in d1_info["interfaces"]:
                for i2 in d2_info["interfaces"]:
                    if same_subnet(i1.get("ip"), i2.get("ip")):
                        bw1 = i1.get("bandwidth") or 100
                        bw2 = i2.get("bandwidth") or 100
                        G.add_edge(d1_name, d2_name, bandwidth=min(bw1, bw2))
    return G


def calculate_link_loads(topology):
    load_map = {}
    for u, v, data in topology.edges(data=True):
        dev_u = topology.nodes[u]['data']
        dev_v = topology.nodes[v]['data']

        traffic_u = sum(i.get("expected_traffic", 0) for i in dev_u["interfaces"])
        traffic_v = sum(i.get("expected_traffic", 0) for i in dev_v["interfaces"])
        total_load = traffic_u + traffic_v
        load_map[(u, v)] = {"load": total_load, "bandwidth": data.get("bandwidth", 100)}

    return load_map


def get_load_balancing_recommendations(link_loads):
    recommendations = []
    for (u, v), stats in link_loads.items():
        load = stats["load"]
        bandwidth = stats["bandwidth"]
        utilization = (load / bandwidth) * 100 if bandwidth else 0
        if utilization > 70:
            recommendations.append(f"High utilization on link {u} <-> {v}: {utilization:.1f}% capacity used. Consider load balancing.")
    return recommendations


##########################
# Validation Functions
##########################

def check_duplicate_ips(devices):
    ip_map = {}
    duplicates = []
    for d_name, d_info in devices.items():
        for i in d_info["interfaces"]:
            ip = sanitize_ip(i.get("ip"))
            if ip:
                if ip in ip_map:
                    duplicates.append((ip, ip_map[ip], d_name))
                else:
                    ip_map[ip] = d_name
    return duplicates


##########################
# Simulation Functions
##########################

class DeviceSimThread(threading.Thread):
    def __init__(self, device, mailboxes, logs):
        super().__init__()
        self.device = device
        self.mailboxes = mailboxes
        self.logs = logs
        self.running = True

    def run(self):
        name = self.device.get("raw", {}).get("name", "Unknown")
        self.logs.put(f"{name}: Starting device simulation.")
        time.sleep(1)
        self.logs.put(f"{name}: ARP/OSPF discovery completed.")
        time.sleep(1)
        self.logs.put(f"{name}: Device simulation finished.")

    def stop(self):
        self.running = False


def run_network_simulation(devices):
    logs = queue.Queue()
    mailboxes = {d_name: queue.Queue() for d_name in devices.keys()}
    threads = []

    for d_info in devices.values():
        t = DeviceSimThread(d_info, mailboxes, logs)
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    collected_logs = []
    while not logs.empty():
        collected_logs.append(logs.get())

    return collected_logs
