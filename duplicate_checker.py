# requirements.txt
# paramiko
# requests

import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText
import paramiko
import re
import threading
import requests
import json
import urllib3

# Suppress the InsecureRequestWarning that is raised when using verify=False
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def get_mac_vendor(mac_address):
    """
    Looks up the vendor of a given MAC address using a public API.
    Args:
        mac_address (str): The MAC address to look up.
    Returns:
        str: The name of the vendor or "Vendor not found."
    """
    # Normalize the MAC address to a format the API can accept
    normalized_mac = mac_address.replace('.', '').replace(':', '').replace('-', '')
    
    # Use a public API that doesn't require an API key
    url = f"https://api.macvendors.com/{normalized_mac}"
    try:
        # The verify=False parameter tells the requests library to ignore SSL certificate validation.
        # This is often necessary in corporate networks with HTTPS inspection.
        response = requests.get(url, timeout=5, verify=False)
        if response.status_code == 200:
            return response.text.strip()
        else:
            return "Vendor not found."
    except requests.exceptions.RequestException as e:
        return f"Vendor lookup failed: {e}"

def analyze_log():
    """
    Main function to parse the log, connect via SSH, and gather network information.
    Runs in a separate thread to keep the GUI responsive.
    """
    # Disable the button while processing
    analyze_button.config(state=tk.DISABLED)
    output_text.delete('1.0', tk.END)
    output_text.insert(tk.END, "Analyzing log and connecting via SSH...\n")

    log_message = log_entry.get().strip()
    username = username_entry.get().strip()
    password = password_entry.get().strip()

    # Create a new thread to perform the network operations
    thread = threading.Thread(target=run_analysis, args=(log_message, username, password))
    thread.start()

def run_analysis(log_message, username, password):
    """
    Worker function to perform the core logic: parsing, SSH connection, and command execution.
    """
    try:
        # --- Step 1: Parse the log message using a regular expression ---
        # The regex extracts the detector IP, the conflicting IP, and the MAC address.
        # It's flexible enough to handle slight variations in the log format.
        log_pattern = re.compile(
            r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}),.*Duplicate address (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}).*sourced by ([\da-fA-F.]+)"
        )
        match = log_pattern.search(log_message)

        if not match:
            output_text.insert(tk.END, "Error: Could not parse the log message.\n")
            return

        detector_ip = match.group(1)
        conflicting_ip = match.group(2)
        conflicting_mac = match.group(3)

        output_text.insert(tk.END, f"Parsed log message:\n")
        output_text.insert(tk.END, f"  - Detector IP: {detector_ip}\n")
        output_text.insert(tk.END, f"  - Conflicting IP: {conflicting_ip}\n")
        output_text.insert(tk.END, f"  - Conflicting MAC: {conflicting_mac}")
        
        # New Step: Look up the MAC address vendor
        vendor = get_mac_vendor(conflicting_mac)
        output_text.insert(tk.END, f" ({vendor})\n\n")

        # --- Step 2: Establish SSH connection to the detector IP ---
        ssh_client = paramiko.SSHClient()
        # Automatically add the host key to the known hosts file. This is useful for simple tools.
        ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        output_text.insert(tk.END, f"Attempting to connect to {detector_ip}...\n")
        ssh_client.connect(hostname=detector_ip, username=username, password=password, timeout=10)
        output_text.insert(tk.END, "SSH connection successful.\n\n")

        # --- Step 3: Run 'show ip arp' and check the conflicting MAC ---
        arp_command = f"show ip arp | include {conflicting_ip}"
        output_text.insert(tk.END, f"Executing command: {arp_command}\n")
        
        stdin, stdout, stderr = ssh_client.exec_command(arp_command)
        arp_output = stdout.read().decode('utf-8')
        error_output = stderr.read().decode('utf-8')
        
        if error_output:
            output_text.insert(tk.END, f"Command error: {error_output}\n")
            return
        
        arp_mac_pattern = re.compile(r"Hardware address is ([\da-fA-F.]+)")
        arp_mac_match = arp_mac_pattern.search(arp_output)
        
        if arp_mac_match:
            mac_from_arp = arp_mac_match.group(1)
            output_text.insert(tk.END, f"MAC address from 'show ip arp': {mac_from_arp}\n")
            if mac_from_arp.lower() == conflicting_mac.lower():
                output_text.insert(tk.END, "Result: MAC addresses match. This confirms the ARP entry on the device.\n\n")
            else:
                output_text.insert(tk.END, "Warning: MAC addresses do not match. The log and ARP table may be out of sync.\n\n")
        else:
            output_text.insert(tk.END, "Warning: Could not find the conflicting IP in the ARP table.\n\n")

        # --- Step 4: Find the port for the MAC address ---
        mac_table_command = f"show mac address-table address {conflicting_mac}"
        output_text.insert(tk.END, f"Executing command: {mac_table_command}\n")
        
        stdin, stdout, stderr = ssh_client.exec_command(mac_table_command)
        mac_table_output = stdout.read().decode('utf-8')
        error_output = stderr.read().decode('utf-8')
        
        if error_output:
            output_text.insert(tk.END, f"Command error: {error_output}\n")
            return
        
        port_pattern = re.compile(r"VLAN.+?(\S{2,}\d+)")
        port_match = port_pattern.search(mac_table_output)
        
        if port_match:
            port_name = port_match.group(1)
            output_text.insert(tk.END, f"Conflicting MAC is connected to port: {port_name}\n\n")
            
            # --- Step 5: Get interface configuration details ---
            interface_command = f"show running-config interface {port_name}"
            output_text.insert(tk.END, f"Executing command: {interface_command}\n")
            
            stdin, stdout, stderr = ssh_client.exec_command(interface_command)
            interface_config_output = stdout.read().decode('utf-8')
            error_output = stderr.read().decode('utf-8')
            
            if error_output:
                output_text.insert(tk.END, f"Command error: {error_output}\n")
            else:
                output_text.insert(tk.END, f"Port Configuration:\n{interface_config_output}\n")
        else:
            output_text.insert(tk.END, "Warning: Could not find the MAC address in the MAC address table.\n\n")

    except paramiko.AuthenticationException:
        output_text.insert(tk.END, "Error: Authentication failed. Please check your username and password.\n")
    except paramiko.SSHException as ssh_err:
        output_text.insert(tk.END, f"Error: SSH connection failed. {ssh_err}\n")
    except Exception as e:
        output_text.insert(tk.END, f"An unexpected error occurred: {e}\n")
    finally:
        # Re-enable the button when processing is done
        analyze_button.config(state=tk.NORMAL)
        # Close the SSH connection if it was opened
        if 'ssh_client' in locals():
            ssh_client.close()
            output_text.insert(tk.END, "SSH connection closed.\n")

# --- GUI Setup ---
root = tk.Tk()
root.title("Network Duplicate IP Analyzer")
root.geometry("800x600")

# Frame for input fields
input_frame = tk.Frame(root, padx=10, pady=10)
input_frame.pack(fill=tk.X)

# Log Message Input
log_label = tk.Label(input_frame, text="Log Message:")
log_label.grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
log_entry = tk.Entry(input_frame, width=80)
log_entry.insert(0, "10.24.123.201, 10.162.22.1, Duplicate address 10.162.22.1 on Vlan1240, sourced by 0009.0f09.0012")
log_entry.grid(row=1, column=0, sticky=tk.W, pady=(0, 10))

# Credentials Input
username_label = tk.Label(input_frame, text="SSH Username:")
username_label.grid(row=2, column=0, sticky=tk.W)
username_entry = tk.Entry(input_frame, width=40)
username_entry.grid(row=3, column=0, sticky=tk.W, pady=(0, 5))

password_label = tk.Label(input_frame, text="SSH Password:")
password_label.grid(row=4, column=0, sticky=tk.W)
password_entry = tk.Entry(input_frame, show="*", width=40)
password_entry.grid(row=5, column=0, sticky=tk.W, pady=(0, 10))

# Analyze Button
analyze_button = tk.Button(input_frame, text="Analyze Log", command=analyze_log)
analyze_button.grid(row=6, column=0, sticky=tk.W, pady=(0, 10))

# Output Text Area
output_text = ScrolledText(root, wrap=tk.WORD, width=90, height=25)
output_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

# Run the GUI event loop
root.mainloop()
