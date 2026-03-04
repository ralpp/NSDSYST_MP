import Pyro4
import os
import base64
import yaml

# Load configurations from YAML file
def load_config():
    with open('storage_node_config.yaml', 'r') as file:
        config = yaml.safe_load(file)
    return config

# Load configuration
config = load_config()

# Configurations from YAML
ip_addr = config['storage_node']['server']['ip_address']
port_num = config['storage_node']['server']['port']
object_name = config['storage_node']['object_name']
storage_directory = config['storage_node']['storage']['directory']
node_id = config['storage_node']['storage']['node_id']
total_capacity = config['storage_node']['storage']['total_capacity']

# Text colors
RED = "\033[31m"
GRN = "\033[32m"
YEL = "\033[33m"
CYN = "\033[36m"
RESET = "\033[0m"

@Pyro4.expose
class StorageNode(object):
    def __init__(self):
        self.available_space = self.get_initial_available_space()
        os.makedirs(storage_directory, exist_ok=True)
        self.display_storage_server_info()

    def display_storage_server_info(self):
        print(f"{YEL}[CONFIG] Storage Server Configurations{RESET}")
        print(f"{YEL}[CONFIG] Ip Address: {ip_addr}")
        print(f"{YEL}[CONFIG] Port Number: {port_num}")
        print(f"{YEL}[CONFIG] Storage ID: {node_id}{RESET}")
        print(f"{YEL}[CONFIG] Total Server Capacity: {total_capacity} bytes{RESET}")
        print(f"{YEL}[CONFIG] Total available Space: {self.available_space} bytes{RESET}")
        print(F"{YEL}[CONFIG] Total Space Consumed: {total_capacity - self.available_space} bytes{RESET}")
        return

    def get_id(self):
        return node_id
    
    def get_available_space(self):
        return self.available_space
    
    def get_total_space(self):
        return total_capacity
    
    def get_initial_available_space(self):
        available_space = total_capacity

        # For each file in storage directory, get each file size and calculate available space.
        for file in os.listdir(storage_directory):
            file_path = os.path.join(storage_directory, file)
            file_size = os.path.getsize(file_path)
            available_space  = available_space - file_size

        return available_space 

    def list_files(self):
        # List files in storage directory.
        files = os.listdir(storage_directory)
        return files
    
    def store_file(self, filename, file_data, file_size):
        try:
            # Decode the file_data using base 64
            if isinstance(file_data, dict) and file_data.get("encoding") == "base64":
                file_data = base64.b64decode(file_data["data"])

            # Store the file on the specified directory
            filepath = os.path.join(storage_directory, filename)
            with open(filepath, "wb") as file:
                file.write(file_data)

            print(f"{GRN}[SUCCESS] Stored file: {filename}{RESET}")
            
            # Update available space
            self.available_space = self.available_space - file_size
            print(f"{YEL}[INFO] Available Space: {self.available_space} bytes{RESET}")
        except Exception as e:
            # Handle exceptions
            print(f"{RED}[ERROR] Unable to store file: {filename}. Exception: {e}{RESET}")
            return {"status": "error", "message": f"{RED}[ERROR] Unable to store file {filename}. Exception: {e}{RESET}"}
        
        return {"status": "success", "message": f"[SUCCESS]{filename} stored successfully."}

    def check_if_file_exists(self, filename):
        file_path = os.path.join(storage_directory, filename)

        # Check if file exists
        return os.path.exists(file_path)

    def get_file(self, filename):
        try:
            # Build the full file path
            filepath = os.path.join(storage_directory, filename)
            with open(filepath, "rb") as file:
                file_data = file.read()
            
            # Encode the file data in base64 for transfer
            encoded_data = base64.b64encode(file_data).decode("utf-8")
            print(f"{GRN}[SUCCESS] Retrieved file: {filename}{RESET}")
            return {
                "status": "success",
                "message": f"[SUCCESS] {filename} retrieved successfully.",
                "data": encoded_data,
                "encoding": "base64"
            }
        except Exception as e:
            print(f"{RED}[ERROR] Unable to retrieve file: {filename}. Exception: {e}{RESET}")
            return {
                "status": "error",
                "message": f"{RED}[ERROR] Unable to retrieve file {filename}. Exception: {e}{RESET}"
            }
    
    def delete_file(self, filename):
        # Delete file
        file_path = os.path.join(storage_directory, filename)
        file_size = os.path.getsize(file_path)
        print(f"{CYN}[SUCCESS] {filename} has been deleted{RESET}")
        os.remove(file_path)

        # Update available space
        self.available_space = self.available_space + file_size
        print(f"{CYN}[INFO] Available Space: {self.available_space} bytes{RESET}")
        
def main():
    print(f"{CYN}[INFO] Starting Storage Server {node_id}. . .{RESET}")
    storage_node = StorageNode()
    daemon = Pyro4.Daemon(host=ip_addr, port=port_num)
    uri = daemon.register(storage_node, objectId=object_name)
    uri = f"PYRO:{object_name}@{ip_addr}:{port_num}"
    
    daemon.requestLoop()

if __name__ == "__main__":
    main()