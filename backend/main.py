from network_logic import parse_all_configs, build_topology, check_duplicate_ips, run_network_simulation

def main():
    # Parse all router configs
    devices = parse_all_configs("backend/Conf/")
    
    # Build network topology graph
    topology = build_topology(devices)
    
    # Validate for duplicate IPs (extend for other validations)
    duplicate_ips = check_duplicate_ips(devices)
    
    # Run basic network simulation (threaded)
    simulation_logs = run_network_simulation(devices)
    
    # Print outputs for now (can be API or file output)
    print("Duplicate IP Addresses Found:")
    if duplicate_ips:
        for ip, d1, d2 in duplicate_ips:
            print(f"IP {ip} duplicated on devices {d1} and {d2}")
    else:
        print("No duplicate IPs detected.")
    
    print("\nSimulation Logs:")
    for log in simulation_logs:
        print(log)
    
    # Future: Save topology and validation to JSON for frontend
    # save_topology_json(topology)
    
if __name__ == "__main__":
    main()
