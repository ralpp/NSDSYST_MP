# Distributed File System (DFS)

NSDSYST – Distributed Systems
De La Salle University – Manila
Term 3, A.Y. 2024–2025

---

## Overview

This project implements a Distributed File System (DFS) that provides a unified storage interface across multiple storage nodes. Although files are physically stored on different machines, the system presents them as a single logical storage unit to clients.

The system demonstrates key distributed systems concepts such as message passing, coordination, load balancing, and fault tolerance. No pre-built DFS libraries were used; the system was implemented from scratch using Python and Pyro4.

---

## System Architecture

The system consists of three main components:

Client → Metadata Server → Storage Nodes

### Metadata Server

The metadata server acts as the central coordinator.

Responsibilities:

* Manages file metadata
* Handles client requests (store, get, delete, list)
* Selects storage nodes using a configured algorithm
* Communicates with storage nodes via Pyro4
* Handles partial fault tolerance

Supported algorithms:

* Round-Robin: Sequential distribution across nodes, skipping those with insufficient space.
* Thresholding: Prevents nodes from exceeding a configurable usage percentage.
* Balancing: Selects the node with the lowest utilization that can accommodate the file.

Configuration file:

```
metadata_server_config.yaml
```

---

### Storage Nodes

Each storage node is an independent Pyro4 object responsible for physical file storage.

Features:

* Stores files in a local directory
* Tracks available storage dynamically
* Supports:

  * list_files()
  * store_file()
  * get_file()
  * delete_file()
  * check_if_file_exists()
* Uses Base64 encoding for binary file transmission
* Logs operations for monitoring

Configuration file:

```
storage_node_config.yaml
```

---

### Client Program

The client provides an FTP-style command-line interface.

Supported commands:

```
list
store <filename>
get <filename>
delete <filename>
exit
```

Features:

* Connects to metadata server via client_config.yaml
* Base64 encoding/decoding for file transfer
* Error handling for missing files and connection issues
* Clear status messages

---

## Technologies Used

* Python
* Pyro4
* YAML configuration files
* Virtual machines or containers (Linux recommended)

---

## Performance Summary

Load Balancing:

* Round-Robin distributes files sequentially.
* Thresholding prevents node overload.
* Balancing selects the least utilized node.

File Operations:

* Upload: 50–200 ms average
* Download: 30–150 ms average
* Aggregated file listing across nodes
* Real-time storage monitoring

Fault Tolerance:

* Handles unreachable nodes
* Skips nodes with insufficient storage
* Timeout handling and error reporting

---

## Limitations

* Tested with a single client
* Only two storage nodes used
* Local network testing only
* No metadata persistence across restarts

---

## Future Improvements

* File chunking and distribution
* Replication for redundancy
* Multi-client concurrency support
* Persistent metadata storage
* Enhanced scalability and fault tolerance

---

## Conclusion

The system successfully demonstrates a functional distributed file system prototype with unified storage abstraction, multiple load balancing strategies, and coordinated file operations. With further enhancements such as chunking, replication, and concurrency control, it can evolve toward a more production-ready distributed storage system.
