# Assignment 6 DA24S009

# Combined Exporter for Memory, I/O, and CPU Metrics

This Python script (`combined_exporter.py`) is a custom Prometheus exporter that exposes system memory, I/O, and CPU metrics. It collects data from `/proc/meminfo` and the `iostat` command and serves it at the `/metrics` endpoint on port `18000`.
## File structure 
```
.
├── README.md
├── Report.pdf
├── combined_exporter.log
└── combined_exporter.py
```
## Features

- **Memory Metrics**: Extracted from `/proc/meminfo` and reported in bytes (except for hugepages metrics).
- **I/O Metrics**: Extracted using the `iostat` command, including read/write rates and bytes.
- **CPU Metrics**: Extracted using the `iostat` command, including CPU usage percentages for different modes (user, system, idle, etc.).
- **Prometheus Integration**: Metrics are exposed in a format compatible with Prometheus.

## Prerequisites

1. **Python 3.6+**: Ensure Python is installed on your system.
2. **`iostat` Command**: Install the `sysstat` package to provide the `iostat` command:
   ```bash
   sudo apt update
   sudo apt install sysstat
   ```

## Installation

1. Clone or copy the script to your desired directory:
   ```bash
   git clone <repository-url>
   cd <repository-directory>
   ```

2. Make the script executable:
   ```bash
   chmod +x combined_exporter.py
   ```

## Usage

1. Run the exporter:
   ```bash
   python3 combined_exporter.py
   ```

2. Verify that the exporter is running by accessing the `/metrics` endpoint in your browser or using `curl`:
   ```bash
   curl http://localhost:18000/metrics
   ```

   Example output:
   ```
   meminfo_memtotal_bytes 16777216
   meminfo_memfree_bytes 8388608
   meminfo_hugepages_total 0
   meminfo_hugepages_free 0
   io_read_bytes{device="sda"} 123456789
   io_write_bytes{device="sda"} 987654321
   cpu_avg_percent{mode="user"} 12.34
   ```

## Prometheus Configuration

To integrate this exporter with Prometheus, follow these steps:

1. Open your Prometheus configuration file (`prometheus.yml`).

2. Add the following scrape configuration:
   ```yaml
   scrape_configs:
     - job_name: "io_cpu_mem_exporter"
       scrape_interval: 2s
       scrape_timeout: 2s
       static_configs:
         - targets: ["localhost:18000"]
   ```

3. Restart Prometheus to apply the changes:
   ```bash
   ./prometheus --config.file=prometheus.yml
   ```

4. Verify that Prometheus is scraping the exporter by visiting the Prometheus web interface (`http://localhost:9090`) and navigating to the **Targets** page. You should see the `io_cpu_mem_exporter` target listed as `UP`.

## Metrics Exposed

### Memory Metrics
- `meminfo_memtotal_bytes`: Total memory in bytes.
- `meminfo_memfree_bytes`: Free memory in bytes.
- `meminfo_hugepages_total`: Total hugepages (no unit).
- `meminfo_hugepages_free`: Free hugepages (no unit).
- `meminfo_hugepages_rsvd`: Reserved hugepages (no unit).
- `meminfo_hugepages_surp`: Surplus hugepages (no unit).

### I/O Metrics
- `io_read_bytes{device="DEVICE"}`: Bytes read per device.
- `io_write_bytes{device="DEVICE"}`: Bytes written per device.
- `io_tps{device="DEVICE"}`: Transactions per second per device.

### CPU Metrics
- `cpu_avg_percent{mode="MODE"}`: CPU usage percentage for different modes (`user`, `system`, `idle`, etc.).

## Troubleshooting

1. **Exporter Not Running**:
   - Ensure the script is running and accessible on port `18000`.
   - Check the logs in `combined_exporter.log` for errors.

2. **Prometheus Target Down**:
   - Verify that the `/metrics` endpoint is accessible:
     ```bash
     curl http://localhost:18000/metrics
     ```
   - Check the `scrape_interval` and `scrape_timeout` in `prometheus.yml`.

3. **Slow Response**:
   - Optimize the `parse_meminfo` and `parse_iostat` functions.
   - Increase the `scrape_timeout` in Prometheus if necessary.