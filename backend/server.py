import os
import traceback
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import networkx as nx
from network_logic import (
    parse_all_configs,
    build_topology,
    check_duplicate_ips,
    run_network_simulation,
    calculate_link_loads,
    get_load_balancing_recommendations,
)

app = Flask(__name__)
CORS(app)

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/api/network', methods=['GET'])
def get_network_data():
    try:
        conf_dir = os.path.join(os.path.dirname(__file__), 'Conf')
        devices = parse_all_configs(conf_dir)
        topology = build_topology(devices)
        duplicate_ips = check_duplicate_ips(devices)
        simulation_logs = run_network_simulation(devices)

        # Calculate performance & load management data
        link_loads = calculate_link_loads(topology)
        load_recommendations = get_load_balancing_recommendations(link_loads)

        edges = [{"from": u, "to": v, "bandwidth": d['bandwidth']} for u, v, d in topology.edges(data=True)]
        nodes = list(topology.nodes)

        return jsonify({
            "devices": devices,
            "nodes": nodes,
            "edges": edges,
            "duplicate_ips": duplicate_ips,
            "logs": simulation_logs,
            "link_loads": {f"{u}--{v}": stats for (u, v), stats in link_loads.items()},
            "load_recommendations": load_recommendations
        })

    except Exception as e:
        trace = traceback.format_exc()
        app.logger.error(f"Exception in /api/network:\n{trace}")
        return jsonify({"error": "Internal Server Error"}), 500


@app.route('/api/ping', methods=['POST'])
def ping():
    try:
        data = request.get_json()
        src = data.get('src')
        dst = data.get('dst')

        conf_dir = os.path.join(os.path.dirname(__file__), 'Conf')
        devices = parse_all_configs(conf_dir)
        topology = build_topology(devices)

        if src not in topology or dst not in topology:
            return jsonify({
                "success": False,
                "path": [],
                "message": "Source or destination device not found."
            })

        try:
            path = nx.shortest_path(topology, src, dst)
            return jsonify({
                "success": True,
                "path": path,
                "message": "Ping successful!"
            })
        except nx.NetworkXNoPath:
            return jsonify({
                "success": False,
                "path": [],
                "message": "No route to host."
            })

    except Exception as e:
        trace = traceback.format_exc()
        app.logger.error(f"Exception in /api/ping:\n{trace}")
        return jsonify({"error": "Internal Server Error"}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
