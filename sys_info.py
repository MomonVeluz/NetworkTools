import platform
import psutil
from ping3 import ping
import os
import re
import socket

def get_network_details():
    """
    Retrieves network information including IP, subnet mask, and MAC address
    using the psutil library.
    Returns a dictionary with the collected details.
    """
    details = {
        "ip_address": "Not Found",
        "subnet_mask": "Not Found",
        "mac_address": "Not Found"
    }

    # Iterate over all network interfaces
    for iface in psutil.net_if_addrs():
        addrs = psutil.net_if_addrs()[iface]
        mac_addr = psutil.net_if_addrs()[iface][0].address

        # Find the first non-loopback, IPv4 interface that is up
        if iface != 'lo' and psutil.net_if_stats()[iface].isup:
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    details["ip_address"] = addr.address
                    details["subnet_mask"] = addr.netmask
                    details["mac_address"] = mac_addr
                    return details # Return as soon as a valid interface is found
    return details

def get_default_gateway():
    """
    Retrieves the default gateway address using platform-specific commands.
    This is less reliable and portable than using a dedicated library.
    """
    if os.name == 'posix':  # For Linux and macOS
        try:
            # Use 'ip route' for Linux
            route_output = os.popen("ip route show default").read()
            if not route_output:
                # Fallback to 'netstat' for older Linux or macOS
                route_output = os.popen("netstat -rn | grep default").read()

            # Attempt to parse the output using a regular expression
            match = re.search(r'default via (\S+)', route_output)
            if match:
                return match.group(1)
        except Exception:
            pass
    elif os.name == 'nt':  # For Windows
        try:
            # Use 'route print' for Windows
            route_output = os.popen("route print -4").read()
            lines = route_output.split('\n')
            for line in lines:
                if '0.0.0.0' in line and '0.0.0.0' in line:
                    parts = line.split()
                    if len(parts) >= 3:
                        return parts[2]
        except Exception:
            pass

    return "Not Found"

def get_latency(host):
    """
    Pings a host and returns the latency in milliseconds.
    Returns 'Failed' if the ping is unsuccessful.
    """
    try:
        latency_ms = ping(host)
        if latency_ms is not None:
            return f"{latency_ms * 1000:.2f} ms"
        else:
            return "Failed"
    except Exception as e:
        return "Failed"

def display_info():
    """
    Main function to gather and display all the required information.
    """
    print("-" * 50)
    print("        System and Network Information")
    print("-" * 50)

    # 1. Machine Operating System
    print("\n[1] Operating System:")
    print(f"    - OS: {platform.system()} {platform.architecture()} ({platform.version()})")
    print(f"    - Architecture: {platform.machine()}")

    # 2. Network Details (MAC, IP, Subnet Mask, Gateway)
    network_details = get_network_details()
    default_gateway = get_default_gateway()
    
    print("\n[2] Network Information:")
    print(f"    - IP Address: {network_details['ip_address']}")
    print(f"    - Subnet Mask: {network_details['subnet_mask']}")
    print(f"    - MAC Address: {network_details['mac_address']}")
    print(f"    - Default Gateway: {default_gateway}")
    print(f"    - DNS Servers: {'Not reliably available without additional libraries.'}")

    # 3. Latency towards default gateway and 8.8.8.8
    google_dns = '8.8.8.8'

    print("\n[3] Network Latency:")
    if default_gateway != "Not Found":
        latency_gateway = get_latency(default_gateway)
        print(f"    - Latency to Default Gateway ({default_gateway}): {latency_gateway}")
    else:
        print("    - Latency to Default Gateway: Failed (Gateway not found)")
        
    latency_google = get_latency(google_dns)
    print(f"    - Latency to Google DNS ({google_dns}): {latency_google}")

    print("\n" + "-" * 50)
    print("Script finished.")
    print("-" * 50)

if __name__ == "__main__":
    display_info()
