#!/usr/bin/env python3
import logging
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
import time

# Configure logging to write to a file
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("combined_exporter.log"),  # Log to a file
        logging.StreamHandler()  # Also log to the console
    ]
)

# Function to parse /proc/meminfo
def parse_meminfo():
    """
    Parses the /proc/meminfo file to extract memory metrics.
    Returns a dictionary of memory metrics in bytes.
    """
    metrics = {}
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split(":")
                if len(parts) == 2:
                    key = parts[0].strip()
                    value = parts[1].strip().split()[0]  # Get the numeric value
                    metrics[key] = int(value) * 1024  # Convert kB to bytes
        logging.info("Successfully parsed /proc/meminfo")
    except Exception as e:
        logging.error(f"Error reading /proc/meminfo: {e}")
    return metrics

# Function to parse iostat output
def parse_iostat():
    """
    Runs the iostat command and parses its output to extract I/O and CPU metrics.
    Returns a dictionary of metrics.
    """
    metrics = {
        "io_read_rate": {},
        "io_write_rate": {},
        "io_tps": {},
        "io_read_bytes": {},
        "io_write_bytes": {},
        "cpu_avg_percent": {}
    }

    try:
        # Run iostat command
        result = subprocess.run(["iostat", "-x", "1", "1"], capture_output=True, text=True)
        lines = result.stdout.splitlines()
        logging.debug("iostat output: %s", lines)

        # Parse device statistics
        device_section = False
        for line in lines:
            if line.startswith("Device"):
                device_section = True
                continue
            if device_section and line.strip():
                parts = line.split()
                if len(parts) >= 14:  # Ensure there are enough columns
                    device = parts[0]
                    metrics["io_tps"][device] = float(parts[1])
                    metrics["io_read_rate"][device] = float(parts[2])
                    metrics["io_write_rate"][device] = float(parts[7])
                    metrics["io_read_bytes"][device] = float(parts[2]) * 1024  # Convert KB to bytes
                    metrics["io_write_bytes"][device] = float(parts[7]) * 1024  # Convert KB to bytes

        # Parse CPU statistics
        cpu_section = False
        for line in lines:
            if line.startswith("avg-cpu:"):
                cpu_section = True
                continue
            if cpu_section and line.strip():
                parts = line.split()
                if len(parts) >= 5:  # Ensure there are enough columns
                    metrics["cpu_avg_percent"]["user"] = float(parts[0])
                    metrics["cpu_avg_percent"]["nice"] = float(parts[1])
                    metrics["cpu_avg_percent"]["system"] = float(parts[2])
                    metrics["cpu_avg_percent"]["iowait"] = float(parts[3])
                    metrics["cpu_avg_percent"]["idle"] = float(parts[4])
                break

        logging.info("Successfully parsed iostat output")
    except Exception as e:
        logging.error(f"Error running iostat: {e}")

    return metrics

# HTTP handler to expose metrics
class MetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """
        Handles GET requests to expose combined memory and I/O metrics.
        """
        if self.path == "/metrics":
            start_time = time.time()
            response = []

            # Parse and format memory metrics
            meminfo_metrics = parse_meminfo()
            for key, value in meminfo_metrics.items():
                metric_name = key.lower().replace("(", "").replace(")", "").replace("-", "_").replace(" ", "_")
                
                # Omit "_bytes" for specific hugepages metrics
                if metric_name in ["hugepages_total", "hugepages_free", "hugepages_rsvd", "hugepages_surp"]:
                    response.append(f'meminfo_{metric_name} {value}')
                else:
                    response.append(f'meminfo_{metric_name}_bytes {value}')  # Append "_bytes" for other metrics

            # Parse and format I/O and CPU metrics
            iostat_metrics = parse_iostat()
            for metric, devices in iostat_metrics.items():
                if metric.startswith("io_"):
                    for device, value in devices.items():
                        response.append(f'{metric}{{device="{device}"}} {value}')
            for mode, value in iostat_metrics["cpu_avg_percent"].items():
                response.append(f'cpu_avg_percent{{mode="{mode}"}} {value}')

            # Debugging: Log parsed metrics and response
            logging.debug("Parsed Meminfo Metrics: %s", meminfo_metrics)
            logging.debug("Parsed Iostat Metrics: %s", iostat_metrics)
            logging.debug("Response: %s", response)

            # Measure execution time
            execution_time = time.time() - start_time
            logging.info(f"Metrics generated in {execution_time:.2f} seconds")

            # Send response
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            try:
                self.wfile.write("\n".join(response).encode("utf-8"))
            except BrokenPipeError:
                logging.warning("Client disconnected before response was sent.")
        else:
            self.send_response(404)
            self.end_headers()

# Start HTTP server
if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 18000), MetricsHandler)
    logging.info("Starting Prometheus metrics server on port 18000...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Shutting down the server...")
        server.server_close()
