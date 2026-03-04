import Pyro4
from Pyro4.errors import CommunicationError
import os
import base64
import yaml

# Load configurations from YAML file
def load_config():
    with open('client_config.yaml', 'r') as file:
        config = yaml.safe_load(file)
    return config

# Load configuration
config = load_config()

# Configurations from YAML
server_ip_addr = config['client']['server']['ip_address']
server_port = config['client']['server']['port']
object_name = config['client']['object_name']
timeout = config['client']['connection']['timeout']

# Text colors
RED = "\033[31m"
GRN = "\033[32m"
YEL = "\033[33m"
CYN = "\033[36m"
RESET = "\033[0m"

def main():
    connected = True

    # If no nameserver is available
    uri = f"PYRO:{object_name}@{server_ip_addr}:{server_port}"
    try:
        server = Pyro4.Proxy(uri)
        server._pyroTimeout = timeout # seconds
        server._pyroBind()
        print(f"{GRN}INFO: Connected to {uri}\n{RESET}")
    except CommunicationError:
        print(f"{RED}ERROR: Unable to connect to {uri}. Exiting Program.\n{RESET}")
        connected= False  

    while connected:
        command = input(r"Client:\> ").strip()
        filename = command.split()[1] if len(command.split()) == 2 else ""

        # list files in current directory
        if command == "list":
            # Get list of files from server
            response = server.list_files()
            print(f"{CYN}[INFO] {response}{RESET}\n")    

        # Upload
        elif command.split()[0] == "store" and len(command.split()) == 2:
            try:
                # Read file contents and upload to the server.
                with open(filename, "rb") as file:
                    file_data = file.read()
                    file_size = os.path.getsize(filename)
                    response = server.store_file(filename, file_data, file_size)
                    print(f"{response}\n")
            except FileNotFoundError:
                print(f"{RED}[ERROR] The file '{filename}' was not found. Please check the file path.{RESET}\n")
            except Exception as e:
                print(f"{RED}[ERROR] {e}\n{RESET}")

        # Donwload
        elif command.split()[0] == "get" and len(command.split()) == 2:
            file_data = server.get_file(filename)

            if file_data is None:
                print(f"{RED}[ERROR] Unable to download the file due to unknown server-side error.\n{RESET}")
                continue

            if not file_data:
                print(f"{RED}[ERROR] Unable to download the {filename} as it doesn't exists.\n{RESET}")
                continue

            try:
                # Decode file data
                if isinstance(file_data, dict) and file_data.get("encoding") == "base64":
                    data = base64.b64decode(file_data["data"])

                with open(filename, "wb") as file:
                    file.write(data)

                print(f"{GRN}[SUCCESS] {filename} has been downloaded{RESET}\n")
            except:
                print(f"{RED}[ERROR] Unable to download the file due to unknown server-side error.\n{RESET}")
            
        # Delete
        elif command.split()[0] == "delete" and len(command.split()) == 2:
            response = server.delete_file(filename)
            if response:
                print(f"{GRN}[SUCCESS] {filename} has been deleted\n{RESET}")
            else:
                print(f"{RED}[ERROR] {filename} doesn't exists\n{RESET}")

        # Exit
        elif command == "exit":
            print(f"{CYN}[INFO] Exiting Program. . .\n{RESET}")
            connected = False


        elif len(command.split()) == 0:
            print("\n", end="")
            continue

        else:
            print(f"{RED}[ERROR] Please enter a valid command{RESET}\n")

if __name__ == "__main__":
    main()