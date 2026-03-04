import Pyro4
from Pyro4.errors import CommunicationError
import os
import yaml
# import Threading

# Load configurations from YAML file
def load_config():
    with open('metadata_server_config.yaml', 'r') as file:
        config = yaml.safe_load(file)
    return config

# Load configuration
config = load_config()

# Configurations from YAML
ip_addr = config['metadata_server']['server']['ip_address']
port_num = config['metadata_server']['server']['port']
object_name = config['metadata_server']['object_name']
StorageNode_URIs = config['metadata_server']['storage_nodes']['uris']
algorithm = config['metadata_server']['algorithm']['type']
threshold_percentage = config['metadata_server']['algorithm']['threshold_percentage']
timeout = config['metadata_server']['connection']['timeout']

# Text colors
RED = "\033[31m"
GRN = "\033[32m"
YEL = "\033[33m"
CYN = "\033[36m"
RESET = "\033[0m"

next_node = 0

@Pyro4.expose
class MetadataServer(object):
    def __init__(self, nodes):
        self.nodes = nodes

    def list_files(self):
        files = set()

        # Get list of files for all storage nodes
        for node in self.nodes:
            files.update(node.list_files())
        
        return files

    def store_file(self, filename, file_data, file_size):
        global next_node
        storage_server_response = None
        reply = None

        # Round-robin Algorithm
        if algorithm == "round-robin":
            print(f"{CYN}[COMMAND] Storing file using {algorithm}. . .{RESET}")
            for _ in range(len(self.nodes)):
                node = self.nodes[next_node]
                print(f"{YEL}[INFO] Checking Availability of Storage Server#{node.get_id()}{RESET}")

                # Move to next node if storage is full (Fault-Tolerance)
                if node.get_available_space() < file_size:
                    print(f"{RED}[WARNING]Storage Server#{node.get_id()} has insufficient storage{RESET}")
                    next_node = (next_node + 1) % len(self.nodes)
                    continue
                
                # If space is available, store the file to the storage server
                storage_server_response = node.store_file(filename, file_data, file_size)
                if storage_server_response["status"] == "success":
                    reply = f"{GRN}[SUCCESS] Filename {filename} uploaded to Storage Server#{node.get_id()}{RESET}"

                    # Store the next file on to the next storage server (Round-robin)
                    next_node = (next_node + 1) % len(self.nodes)
                    break
                else:
                    # If unable to store file for whatever reason, store the file to the next storage server (Fault-Tolerance)
                    print(storage_server_response["message"])
                    next_node = (next_node + 1) % len(self.nodes)

        # Thresholding algorithm
        elif algorithm == "thresholding":
            print(f"{CYN}[COMMAND] Storing file using {algorithm} with threshold of {threshold_percentage * 100}%. . .{RESET}")
            for _ in range(len(self.nodes)):
                node = self.nodes[next_node]
                print(f"{YEL}[INFO] Checking Availability of Storage Server#{node.get_id()}{RESET}")

                # Calculate the threshold limit based on the total capacity
                threshold_limit = node.get_total_space() * threshold_percentage
                # Calculate the total space consumed based on the total capacity
                total_space_consumed = node.get_total_space() - node.get_available_space()

                if total_space_consumed + file_size >= threshold_limit or file_size > node.get_available_space():
                    # Move to next node if storage reaches a certain threshold or if storage is insufficient (Thresholding)
                    print(f"{RED}[WARNING] Storage Server#{node.get_id()} has insufficient space or exceeded threshold{RESET}")
                    next_node = (next_node + 1) % len(self.nodes)
                else:
                    # Store the file in the server storage that has not yet reach the threshold (Thresholding)
                    storage_server_response = node.store_file(filename, file_data, file_size)

                    # Check server response
                    if storage_server_response["status"] == "success":
                        reply = f"{GRN}[SUCCESS] Filename {filename} uploaded to Storage Server#{node.get_id()}{RESET}"
                        curr_threshold = (node.get_total_space() - node.get_available_space()) / node.get_total_space() * 100
                        print(f"{YEL}[DEBUG] Current Threshold of Server Storage#{node.get_id()}: {curr_threshold}{RESET}%")
                        break
                    else:
                        # If unable to store file for whatever reason, store the file to the next storage server (Fault Tolerance)
                        print(storage_server_response["message"])
                        next_node = (next_node + 1) % len(self.nodes)
            if reply is None:
                reply = f"{RED}[ERROR]All Storage Servers have exceeded the threshold a unknown error has been encountered for all servers!!!{RESET}"
        
        # Balancing algorithm
        elif algorithm == "balancing":
            print(f"{CYN}[COMMAND] Storing file using {algorithm} algorithm. . .{RESET}")
            
            # Find the storage node with the lowest utilization that can accommodate the file
            best_node = None
            lowest_utilization = float('inf')
            
            for i, node in enumerate(self.nodes):
                print(f"{YEL}[INFO] Checking Storage Server#{node.get_id()}{RESET}")
                
                available_space = node.get_available_space()
                total_space = node.get_total_space()
                current_utilization = (total_space - available_space) / total_space * 100
                
                print(f"{YEL}[DEBUG] Server#{node.get_id()} - Utilization: {current_utilization:.2f}%, Available: {available_space} bytes{RESET}")
                
                # Check if this node can accommodate the file and has lower utilization
                if available_space >= file_size and current_utilization < lowest_utilization:
                    best_node = node
                    lowest_utilization = current_utilization
            
            # If we found a suitable node, store the file
            if best_node is not None:
                storage_server_response = best_node.store_file(filename, file_data, file_size)
                
                if storage_server_response["status"] == "success":
                    reply = f"{GRN}[SUCCESS] Filename {filename} uploaded to Storage Server#{best_node.get_id()} (Utilization: {lowest_utilization:.2f}%){RESET}"
                    print(f"{YEL}[DEBUG] Selected Server#{best_node.get_id()} for optimal load balancing{RESET}")
                else:
                    reply = f"{RED}[ERROR] Failed to store file on Storage Server#{best_node.get_id()}: {storage_server_response['message']}{RESET}"
            else:
                reply = f"{RED}[ERROR] No storage server has sufficient space to accommodate the file{RESET}"

        # If the loop ends without a successful file storage, it means all nodes are full or all servers show an error
        # if storage_server_response is None or storage_server_response["status"] != "success":
        if reply is None:
            reply = f"{RED}[ERROR] All Storage Servers are full or a unknown error has been encountered for all servers!!!{RESET}"

        print(reply)

        return reply

    def get_file(self, filename):
        # For all storage servers, check if file exists and send it to client
        print(f"{CYN}[COMMAND] Finding and downloading {filename}{RESET}")
        for node in self.nodes:
            if node.check_if_file_exists(filename):
                file_data = node.get_file(filename)
                if file_data["status"] == "success":
                    print(f"{GRN} [SUCCESS] {filename} has been downloaded{RESET}")
                    return file_data
                else:
                    print(file_data["message"])
                    return None

        print(f"{RED}[ERROR] Cannot download {filename} as it doesn't exists.{RESET}")
        return False

    def delete_file(self, filename):
        # For all storage servers, check if file exists and delete it
        print(f"{CYN}[COMMAND] Finding and deleting {filename}{RESET}")
        for node in self.nodes:
            if node.check_if_file_exists(filename):
                node.delete_file(filename)
                print(f"{GRN} [SUCCESS] {filename} has been deleted{RESET}")
                return True
        
        print(f"{RED}[ERROR] Cannot delete {filename} as it doesn't exists.{RESET}")
        return False
    
def setup():
    nodes = []
    print(f"{CYN}[INFO] Connecting to storage nodes. . .{RESET}")

    for uri in StorageNode_URIs:
        try:
            node = Pyro4.Proxy(uri)
            node._pyroTimeout = timeout # seconds
            node._pyroBind()
            nodes.append(node)
            print(f"{GRN}[SUCCESS] Connected to {uri}{RESET}")
        except CommunicationError:
            print(f"{YEL}[WARNING] Cannot connect to {uri}. Some files might be missing!!!{RESET}")

    return nodes

def main():
    print(f"{CYN}[INFO] Starting MetadaServer. . .{RESET}")
    nodes = setup()
    
    if not nodes:
        print(f"{RED}[ERROR] Cannot connect to a single storage server. Exiting Program. . .{RESET}")
        os._exit(1)

    metadata_server = MetadataServer(nodes)

    daemon = Pyro4.Daemon(host=ip_addr, port=port_num)
    uri = daemon.register(metadata_server, objectId=object_name)
    uri = f"PYRO:{object_name}@{ip_addr}:{port_num}"

    daemon.requestLoop()

if __name__ == "__main__":
    main()