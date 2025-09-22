# Before running, you must install the required library:
# pip install pywin32

import tkinter as tk
from tkinter import ttk
import subprocess
import re
import platform
import datetime
import win32evtlog

class WLANStatusApp(tk.Tk):
    """
    A simple tkinter-based application to display detailed WLAN status
    and events on a Windows machine.
    """
    def __init__(self):
        super().__init__()

        # Set up the main window properties
        self.title("Windows WLAN Status & Health App")
        self.geometry("800x600")
        self.style = ttk.Style(self)
        self.style.theme_use('clam')  # 'clam', 'alt', 'default', 'classic'

        # Create a main frame with padding
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid for better layout management
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Create a title label
        title_label = ttk.Label(main_frame, text="WLAN Status and Health", font=("Helvetica", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 10))

        # Create a notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=1, column=0, columnspan=2, sticky="nsew")

        # Create frames for each tab
        self.status_frame = ttk.Frame(self.notebook, padding="10")
        self.events_frame = ttk.Frame(self.notebook, padding="10")
        
        # Add the frames to the notebook
        self.notebook.add(self.status_frame, text="WLAN Status")
        self.notebook.add(self.events_frame, text="Event Log")

        # Set up the Status frame content
        self.setup_status_frame()
        
        # Set up the Events frame content
        self.setup_events_frame()

        # Create a refresh button
        refresh_button = ttk.Button(main_frame, text="Refresh Data", command=self.refresh_all_data)
        refresh_button.grid(row=2, column=0, columnspan=2, pady=(10, 0))

        # Initial data load
        self.refresh_all_data()

    def setup_status_frame(self):
        """Sets up the UI elements for the WLAN Status tab."""
        self.status_frame.columnconfigure(1, weight=1)
        
        # Labels for displaying network information
        self.os_label = self.create_info_label(self.status_frame, "Operating System:")
        self.mac_label = self.create_info_label(self.status_frame, "MAC Address:")
        self.ip_label = self.create_info_label(self.status_frame, "IP Address:")
        self.subnet_label = self.create_info_label(self.status_frame, "Subnet Mask:")
        self.gateway_label = self.create_info_label(self.status_frame, "Default Gateway:")
        self.dns_label = self.create_info_label(self.status_frame, "DNS Servers:")
        self.hardware_label = self.create_info_label(self.status_frame, "Adapter Hardware:")
        self.driver_label = self.create_info_label(self.status_frame, "Driver:")
        self.rssi_label = self.create_info_label(self.status_frame, "Current RSSI:")
        self.protocol_label = self.create_info_label(self.status_frame, "Current Protocol:")
        self.supported_protocols_label = self.create_info_label(self.status_frame, "Supported Protocols:")
        self.ssid_label = self.create_info_label(self.status_frame, "Connected SSID:")

        # Arrange labels in a grid
        self.os_label.grid(row=0, column=0, sticky="w", pady=5)
        self.mac_label.grid(row=1, column=0, sticky="w", pady=5)
        self.ip_label.grid(row=2, column=0, sticky="w", pady=5)
        self.subnet_label.grid(row=3, column=0, sticky="w", pady=5)
        self.gateway_label.grid(row=4, column=0, sticky="w", pady=5)
        self.dns_label.grid(row=5, column=0, sticky="w", pady=5)
        self.hardware_label.grid(row=6, column=0, sticky="w", pady=5)
        self.driver_label.grid(row=7, column=0, sticky="w", pady=5)
        self.rssi_label.grid(row=8, column=0, sticky="w", pady=5)
        self.protocol_label.grid(row=9, column=0, sticky="w", pady=5)
        self.supported_protocols_label.grid(row=10, column=0, sticky="w", pady=5)
        self.ssid_label.grid(row=11, column=0, sticky="w", pady=5)
        
    def setup_events_frame(self):
        """Sets up the UI elements for the Event Log tab."""
        self.events_frame.columnconfigure(0, weight=1)
        self.events_frame.rowconfigure(0, weight=1)
        
        # Create a text widget to display the event log
        self.event_text = tk.Text(self.events_frame, wrap="word", state="disabled", font=("Courier", 10))
        self.event_text.grid(row=0, column=0, sticky="nsew")
        
        # Create a scrollbar for the text widget
        event_scrollbar = ttk.Scrollbar(self.events_frame, command=self.event_text.yview)
        event_scrollbar.grid(row=0, column=1, sticky="ns")
        self.event_text['yscrollcommand'] = event_scrollbar.set

    def create_info_label(self, parent_frame, text):
        """Helper function to create a styled label for displaying info."""
        label = ttk.Label(parent_frame, text=text, font=("Helvetica", 10))
        return label

    def refresh_all_data(self):
        """Refreshes all data displayed in both tabs."""
        self.update_status_data()
        self.update_event_log()

    def update_status_data(self):
        """Updates the labels in the WLAN Status tab with current data."""
        # Get system and network information
        os_info = self.get_os_info()
        wlan_info = self.get_wlan_adapter_info()
        wlan_status = self.get_wlan_status()
        
        # Update the labels
        self.os_label.config(text=f"Operating System: {os_info}")
        self.mac_label.config(text=f"MAC Address: {wlan_info.get('mac_address', 'N/A')}")
        self.ip_label.config(text=f"IP Address: {wlan_info.get('ip_address', 'N/A')}")
        self.subnet_label.config(text=f"Subnet Mask: {wlan_info.get('subnet_mask', 'N/A')}")
        self.gateway_label.config(text=f"Default Gateway: {wlan_info.get('default_gateway', 'N/A')}")
        self.dns_label.config(text=f"DNS Servers: {', '.join(wlan_info.get('dns_servers', ['N/A']))}")
        self.hardware_label.config(text=f"Adapter Hardware: {wlan_info.get('hardware_name', 'N/A')}")
        self.driver_label.config(text=f"Driver: {wlan_info.get('driver', 'N/A')} (Version: {wlan_info.get('driver_version', 'N/A')})")
        
        self.rssi_label.config(text=f"Current RSSI: {wlan_status.get('rssi', 'N/A')}")
        self.protocol_label.config(text=f"Current Protocol: {wlan_status.get('protocol', 'N/A')}")
        self.supported_protocols_label.config(text=f"Supported Protocols: {wlan_status.get('supported_protocols', 'N/A')}")
        self.ssid_label.config(text=f"Connected SSID: {wlan_status.get('ssid', 'N/A')}")

    def update_event_log(self):
        """Updates the text widget with the latest WLAN events."""
        events = self.get_wlan_events()
        
        # Clear the text widget and set to writable state
        self.event_text.config(state="normal")
        self.event_text.delete("1.0", tk.END)
        
        if not events:
            self.event_text.insert(tk.END, "No recent WLAN events found.\n")
        else:
            for event in events:
                self.event_text.insert(tk.END, event + "\n" + "-"*40 + "\n")
        
        # Set text widget back to read-only
        self.event_text.config(state="disabled")

    def get_os_info(self):
        """
        Gets the machine's operating system information.
        """
        return platform.platform()

    def get_wlan_adapter_info(self):
        """
        Gets network configuration details by parsing netsh and ipconfig outputs.
        This method is more robust than relying on WMIC queries.
        """
        wlan_info = {
            'hardware_name': 'N/A',
            'driver': 'N/A',
            'driver_version': 'N/A',
            'mac_address': 'N/A',
            'ip_address': 'N/A',
            'subnet_mask': 'N/A',
            'default_gateway': 'N/A',
            'dns_servers': ['N/A']
        }
        
        try:
            # First, find the interface name of the Wi-Fi adapter using netsh
            netsh_output = subprocess.run('netsh wlan show interfaces', shell=True, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            netsh_text = netsh_output.stdout
            
            interface_name_match = re.search(r'Name\s+:\s(.*)', netsh_text)
            if not interface_name_match:
                raise ValueError("Could not find a connected WLAN interface name.")
            
            interface_name = interface_name_match.group(1).strip()
            wlan_info['hardware_name'] = interface_name

            # Now use ipconfig to get the detailed network info for this specific interface
            ipconfig_output = subprocess.run('ipconfig /all', shell=True, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            ipconfig_text = ipconfig_output.stdout
            
            # Find the section for the specific adapter
            section_found = False
            lines = ipconfig_text.splitlines()
            default_gateway_found = False
            dns_servers_found = False

            for i, line in enumerate(lines):
                if interface_name in line:
                    section_found = True
                    # Now parse the subsequent lines in this section
                    for j in range(i + 1, len(lines)):
                        sub_line = lines[j].strip()
                        if not sub_line: # End of section
                            break
                        
                        if "Physical Address" in sub_line:
                            wlan_info['mac_address'] = sub_line.split(':')[1].strip()
                        elif "IPv4 Address" in sub_line:
                            wlan_info['ip_address'] = sub_line.split(':')[1].strip().split('(')[0].strip()
                        elif "Subnet Mask" in sub_line:
                            wlan_info['subnet_mask'] = sub_line.split(':')[1].strip()
                        elif "Default Gateway" in sub_line and not default_gateway_found:
                            # Only capture the first IPv4 gateway found
                            gateway_match = re.search(r'([\d.]+)', sub_line)
                            if gateway_match:
                                wlan_info['default_gateway'] = gateway_match.group(1).strip()
                                default_gateway_found = True
                        elif "DNS Servers" in sub_line:
                            # Collect all IPv4 DNS servers
                            dns_servers = []
                            dns_match = re.search(r'([\d.]+)', sub_line)
                            if dns_match:
                                dns_servers.append(dns_match.group(1).strip())
                                # Look for additional DNS servers on subsequent lines
                                for k in range(j + 1, len(lines)):
                                    next_line = lines[k].strip()
                                    next_dns_match = re.search(r'([\d.]+)', next_line)
                                    if not next_dns_match:
                                        break
                                    dns_servers.append(next_dns_match.group(1).strip())
                                wlan_info['dns_servers'] = dns_servers
                                dns_servers_found = True

            
        except (subprocess.CalledProcessError, ValueError) as e:
            print(f"Error getting network info: {e}")
            
        # Get driver version separately using netsh
        try:
            drivers_output = subprocess.run('netsh wlan show drivers', shell=True, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            drivers_text = drivers_output.stdout
            
            # Use a dictionary to parse the key-value pairs
            driver_info = {}
            for line in drivers_text.splitlines():
                if ':' in line:
                    key, value = line.split(':', 1)
                    driver_info[key.strip()] = value.strip()
            
            wlan_info['driver'] = driver_info.get('Driver', 'N/A')
            wlan_info['driver_version'] = driver_info.get('Driver version', 'N/A')
            
        except (subprocess.CalledProcessError, ValueError):
            pass

        return wlan_info

    def get_wlan_status(self):
        """
        Gets live WLAN status using netsh wlan show interfaces.
        """
        status_info = {}
        try:
            # Use shell=True for robustness
            netsh_output = subprocess.run('netsh wlan show interfaces', shell=True, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            netsh_text = netsh_output.stdout
            
            # Extract details using more flexible regex
            ssid_match = re.search(r'SSID\s*:\s*(.*)', netsh_text)
            status_info['ssid'] = ssid_match.group(1).strip() if ssid_match else "N/A"
            
            rssi_match = re.search(r'Signal\s*:\s*(\d+)%', netsh_text)
            status_info['rssi'] = f"{rssi_match.group(1)}%" if rssi_match else "N/A"
            
            radio_type_match = re.search(r'Radio type\s*:\s*(.*)', netsh_text)
            status_info['protocol'] = radio_type_match.group(1).strip() if radio_type_match else "N/A"
            
            # Get supported protocols by running netsh wlan show drivers
            drivers_output = subprocess.run('netsh wlan show drivers', shell=True, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            drivers_text = drivers_output.stdout
            
            supported_match = re.search(r'Supported radio types\s*:\s*(.*)', drivers_text)
            if supported_match:
                supported_list = supported_match.group(1).strip().split(';')
                protocols = [p.strip() for p in supported_list]
                status_info['supported_protocols'] = ", ".join(protocols)
            else:
                status_info['supported_protocols'] = "N/A"

        except subprocess.CalledProcessError as e:
            print(f"Error getting WLAN status: {e}")
            status_info = {
                'ssid': 'N/A',
                'rssi': 'N/A',
                'protocol': 'N/A',
                'supported_protocols': 'N/A'
            }
            
        return status_info

    def get_wlan_events(self):
        """
        Reads recent WLAN events from the Windows Event Log using the older
        win32evtlog API.
        Source: Microsoft-Windows-WLAN-AutoConfig
        Event IDs: 8001 (Association), 8003 (Disconnection).
        """
        events = []
        try:
            # Use the older OpenEventLog and ReadEventLog API
            log_handle = win32evtlog.OpenEventLog(None, "Application")
            
            flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
            total_events = win32evtlog.GetNumberOfEventLogRecords(log_handle)
            
            # Read a chunk of events, starting from the end of the log
            events_read = win32evtlog.ReadEventLog(log_handle, flags, 0, 500)
            
            for event in events_read:
                # Filter for the relevant source and event IDs
                if event.SourceName == "Microsoft-Windows-WLAN-AutoConfig" and event.EventID in [8001, 8003]:
                    event_data = {
                        'time': event.TimeGenerated,
                        'event_id': event.EventID,
                        'source': event.SourceName,
                    }
                    
                    if event_data['event_id'] == 8001:  # Association event
                        events.append(f"Association Event at {event_data['time'].strftime('%Y-%m-%d %H:%M:%S')}\n- Associated to WLAN.")

                    elif event_data['event_id'] == 8003: # Disconnection event
                        events.append(f"Disconnection Event at {event_data['time'].strftime('%Y-%m-%d %H:%M:%S')}\n- Disconnected from WLAN.")

                # Break after finding a reasonable number of events
                if len(events) >= 50:
                    break
        
        except Exception as e:
            print(f"Error reading event log. Please run as an administrator: {e}")
            events.append("Error reading event log. Please run this application with administrator privileges.")
        
        finally:
            if 'log_handle' in locals() and log_handle:
                win32evtlog.CloseEventLog(log_handle)
        
        return events

if __name__ == "__main__":
    app = WLANStatusApp()
    app.mainloop()

