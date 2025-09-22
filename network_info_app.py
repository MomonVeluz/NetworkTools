import tkinter as tk
from tkinter import ttk, scrolledtext
import subprocess
import json
import re
import platform
import psutil
import socket
from datetime import datetime

class NetworkInfoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PC Network Information Tool")
        self.root.geometry("800x600")
        self.root.configure(bg='#f0f0f0')
        
        # Create main frame
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="PC Network Information", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Refresh button
        refresh_btn = ttk.Button(main_frame, text="Refresh Information", 
                               command=self.refresh_info)
        refresh_btn.grid(row=1, column=0, columnspan=2, pady=(0, 10))
        
        # Create notebook for tabs
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.rowconfigure(2, weight=1)
        
        # Network Interfaces tab
        self.network_frame = ttk.Frame(notebook)
        notebook.add(self.network_frame, text="Network Interfaces")
        
        # WiFi Details tab
        self.wifi_frame = ttk.Frame(notebook)
        notebook.add(self.wifi_frame, text="WiFi Details")
        
        # System Info tab
        self.system_frame = ttk.Frame(notebook)
        notebook.add(self.system_frame, text="System Information")
        
        # Initialize display areas
        self.setup_network_tab()
        self.setup_wifi_tab()
        self.setup_system_tab()
        
        # Load initial data
        self.refresh_info()
    
    def setup_network_tab(self):
        """Setup the network interfaces tab"""
        # Network interfaces text area
        self.network_text = scrolledtext.ScrolledText(self.network_frame, 
                                                     wrap=tk.WORD, height=20)
        self.network_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def setup_wifi_tab(self):
        """Setup the WiFi details tab"""
        # WiFi details text area
        self.wifi_text = scrolledtext.ScrolledText(self.wifi_frame, 
                                                  wrap=tk.WORD, height=20)
        self.wifi_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def setup_system_tab(self):
        """Setup the system information tab"""
        # System info text area
        self.system_text = scrolledtext.ScrolledText(self.system_frame, 
                                                    wrap=tk.WORD, height=20)
        self.system_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def refresh_info(self):
        """Refresh all network information"""
        self.get_network_interfaces()
        self.get_wifi_details()
        self.get_system_info()
    
    def get_network_interfaces(self):
        """Get network interface information"""
        self.network_text.delete(1.0, tk.END)
        
        try:
            # Get network interfaces using psutil
            interfaces = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            
            info_text = f"Network Interfaces Information\n"
            info_text += f"{'='*50}\n\n"
            info_text += f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            
            for interface_name, addresses in interfaces.items():
                info_text += f"Interface: {interface_name}\n"
                info_text += f"{'-'*30}\n"
                
                # Get interface statistics
                if interface_name in stats:
                    stat = stats[interface_name]
                    info_text += f"Status: {'UP' if stat.isup else 'DOWN'}\n"
                    info_text += f"Speed: {stat.speed} Mbps\n"
                    info_text += f"MTU: {stat.mtu}\n"
                
                # Get addresses for this interface
                for addr in addresses:
                    if addr.family == socket.AF_INET:  # IPv4
                        info_text += f"IPv4 Address: {addr.address}\n"
                        info_text += f"Subnet Mask: {addr.netmask}\n"
                        info_text += f"Broadcast: {addr.broadcast}\n"
                    elif addr.family == socket.AF_INET6:  # IPv6
                        info_text += f"IPv6 Address: {addr.address}\n"
                
                # Determine connection type
                connection_type = self.determine_connection_type(interface_name)
                info_text += f"Connection Type: {connection_type}\n"
                
                # Get default gateway
                gateway = self.get_default_gateway()
                if gateway:
                    info_text += f"Default Gateway: {gateway}\n"
                
                info_text += "\n"
            
            self.network_text.insert(tk.END, info_text)
            
        except Exception as e:
            self.network_text.insert(tk.END, f"Error getting network interfaces: {str(e)}")
    
    def get_wifi_details(self):
        """Get WiFi details including SSID, RSSI, and BSSID"""
        self.wifi_text.delete(1.0, tk.END)
        
        try:
            info_text = f"WiFi Network Details\n"
            info_text += f"{'='*50}\n\n"
            info_text += f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            
            # Check if we're connected to WiFi
            wifi_info = self.get_wifi_connection_info()
            
            if wifi_info:
                info_text += f"WiFi Status: ✅ CONNECTED\n"
                info_text += f"{'='*50}\n"
                info_text += f"📶 CURRENTLY CONNECTED TO:\n"
                info_text += f"{'='*50}\n"
                info_text += f"SSID (Network Name): {wifi_info.get('ssid', 'Unknown')}\n"
                info_text += f"BSSID (Access Point MAC): {wifi_info.get('bssid', 'Unknown')}\n"
                info_text += f"Signal Strength (RSSI): {wifi_info.get('rssi', 'Unknown')} dBm\n"
                info_text += f"Frequency: {wifi_info.get('frequency', 'Unknown')} MHz\n"
                info_text += f"Channel: {wifi_info.get('channel', 'Unknown')}\n"
                info_text += f"Security: {wifi_info.get('security', 'Unknown')}\n"
            else:
                info_text += f"WiFi Status: ❌ NOT CONNECTED\n"
                info_text += f"{'='*50}\n"
                info_text += f"No active WiFi connection detected.\n"
                info_text += f"Please check your WiFi adapter and connection.\n"
            
            # Get available WiFi networks
            info_text += "\n" + "="*50 + "\n"
            info_text += "Available WiFi Networks:\n"
            info_text += "="*50 + "\n"
            
            available_networks = self.get_available_wifi_networks()
            if available_networks:
                for i, network in enumerate(available_networks, 1):
                    info_text += f"\n{i}. {network.get('ssid', 'Hidden Network')}\n"
                    info_text += f"   BSSID: {network.get('bssid', 'Unknown')}\n"
                    info_text += f"   Signal: {network.get('rssi', 'Unknown')} dBm\n"
                    info_text += f"   Security: {network.get('security', 'Unknown')}\n"
                    info_text += f"   Channel: {network.get('channel', 'Unknown')}\n"
            else:
                info_text += "No WiFi networks found or WiFi is disabled\n"
            
            self.wifi_text.insert(tk.END, info_text)
            
        except Exception as e:
            self.wifi_text.insert(tk.END, f"Error getting WiFi details: {str(e)}")
    
    def get_system_info(self):
        """Get general system information"""
        self.system_text.delete(1.0, tk.END)
        
        try:
            info_text = f"System Information\n"
            info_text += f"{'='*50}\n\n"
            info_text += f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            
            # Basic system info
            info_text += f"Computer Name: {platform.node()}\n"
            info_text += f"Operating System: {platform.system()} {platform.release()}\n"
            info_text += f"Architecture: {platform.machine()}\n"
            info_text += f"Processor: {platform.processor()}\n"
            info_text += f"Python Version: {platform.python_version()}\n\n"
            
            # Network statistics
            info_text += "Network Statistics:\n"
            info_text += "-" * 20 + "\n"
            net_io = psutil.net_io_counters()
            info_text += f"Bytes Sent: {net_io.bytes_sent:,}\n"
            info_text += f"Bytes Received: {net_io.bytes_recv:,}\n"
            info_text += f"Packets Sent: {net_io.packets_sent:,}\n"
            info_text += f"Packets Received: {net_io.packets_recv:,}\n"
            info_text += f"Errors In: {net_io.errin:,}\n"
            info_text += f"Errors Out: {net_io.errout:,}\n"
            info_text += f"Dropped In: {net_io.dropin:,}\n"
            info_text += f"Dropped Out: {net_io.dropout:,}\n"
            
            self.system_text.insert(tk.END, info_text)
            
        except Exception as e:
            self.system_text.insert(tk.END, f"Error getting system information: {str(e)}")
    
    def determine_connection_type(self, interface_name):
        """Determine if interface is LAN or WLAN"""
        interface_lower = interface_name.lower()
        
        # Common WiFi interface names
        wifi_keywords = ['wifi', 'wireless', 'wlan', 'wi-fi', '802.11']
        
        # Common Ethernet interface names
        ethernet_keywords = ['ethernet', 'eth', 'lan', 'local area connection']
        
        for keyword in wifi_keywords:
            if keyword in interface_lower:
                return "WLAN (Wireless)"
        
        for keyword in ethernet_keywords:
            if keyword in interface_lower:
                return "LAN (Ethernet)"
        
        # Check if it's a loopback interface
        if 'loopback' in interface_lower or interface_name == 'lo':
            return "Loopback"
        
        return "Unknown"
    
    def get_default_gateway(self):
        """Get the default gateway IP address"""
        try:
            if platform.system() == "Windows":
                # Use route command on Windows
                result = subprocess.run(['route', 'print', '0.0.0.0'], 
                                      capture_output=True, text=True, shell=True)
                lines = result.stdout.split('\n')
                for line in lines:
                    if '0.0.0.0' in line and '0.0.0.0' in line.split():
                        parts = line.split()
                        if len(parts) >= 3:
                            return parts[2]
            else:
                # Use ip route on Linux/Mac
                result = subprocess.run(['ip', 'route', 'show', 'default'], 
                                      capture_output=True, text=True)
                lines = result.stdout.split('\n')
                for line in lines:
                    if 'default via' in line:
                        parts = line.split()
                        gateway_index = parts.index('via') + 1
                        if gateway_index < len(parts):
                            return parts[gateway_index]
        except Exception:
            pass
        return None
    
    def get_wifi_connection_info(self):
        """Get current WiFi connection information"""
        try:
            if platform.system() == "Windows":
                # Get current connection details
                result = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'], 
                                       capture_output=True, text=True, shell=True)
                
                wifi_info = {}
                lines = result.stdout.split('\n')
                
                for line in lines:
                    line = line.strip()
                    if 'SSID' in line and ':' in line and 'Profile' not in line:
                        ssid_value = line.split(':', 1)[1].strip()
                        if ssid_value and ssid_value != 'None':
                            wifi_info['ssid'] = ssid_value
                    elif 'BSSID' in line and ':' in line:
                        bssid_value = line.split(':', 1)[1].strip()
                        if bssid_value and bssid_value != 'None':
                            wifi_info['bssid'] = bssid_value
                    elif 'Signal' in line and ':' in line:
                        signal_text = line.split(':', 1)[1].strip()
                        # Extract RSSI value
                        rssi_match = re.search(r'(\d+)%', signal_text)
                        if rssi_match:
                            percentage = int(rssi_match.group(1))
                            # Convert percentage to approximate dBm
                            rssi = -100 + (percentage * 0.5)  # Rough conversion
                            wifi_info['rssi'] = f"{rssi:.1f}"
                    elif 'Radio type' in line and ':' in line:
                        wifi_info['radio_type'] = line.split(':', 1)[1].strip()
                    elif 'Channel' in line and ':' in line:
                        channel_value = line.split(':', 1)[1].strip()
                        if channel_value and channel_value != 'None':
                            wifi_info['channel'] = channel_value
                
                # Only return info if we have an SSID (meaning we're connected)
                return wifi_info if wifi_info.get('ssid') else None
                
        except Exception as e:
            print(f"Error getting WiFi info: {e}")
            return None
    
    def get_available_wifi_networks(self):
        """Get list of available WiFi networks"""
        try:
            if platform.system() == "Windows":
                result = subprocess.run(['netsh', 'wlan', 'show', 'profiles'], 
                                      capture_output=True, text=True, shell=True)
                
                # Also get available networks
                result2 = subprocess.run(['netsh', 'wlan', 'show', 'network'], 
                                        capture_output=True, text=True, shell=True)
                
                networks = []
                lines = result2.stdout.split('\n')
                current_network = {}
                
                for line in lines:
                    line = line.strip()
                    if line.startswith('SSID'):
                        if current_network:
                            networks.append(current_network)
                        current_network = {'ssid': line.split(':', 1)[1].strip()}
                    elif line.startswith('Network type'):
                        current_network['type'] = line.split(':', 1)[1].strip()
                    elif line.startswith('Authentication'):
                        current_network['security'] = line.split(':', 1)[1].strip()
                    elif line.startswith('Encryption'):
                        current_network['encryption'] = line.split(':', 1)[1].strip()
                
                if current_network:
                    networks.append(current_network)
                
                return networks
                
        except Exception as e:
            print(f"Error getting available networks: {e}")
            return []

def main():
    root = tk.Tk()
    app = NetworkInfoApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
