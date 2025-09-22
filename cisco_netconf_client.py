import sys
import xml.etree.ElementTree as ET
from ncclient import manager, operations
from ncclient.operations.rpc import RPCError

# --- IMPORTANT CONFIGURATION ---
# Replace with the actual device details
HOST = "192.168.68.112"
PORT = 830
USER = "admin"
PASSWORD = "I0yf7fewch33"
HOSTKEY_VERIFY = True # Set to True in a production environment with proper host key validation

def connect_netconf():
    """Establishes a NETCONF connection to the device."""
    try:
        print(f"Connecting to {HOST}...")
        m = manager.connect(
            host=HOST,
            port=PORT,
            username=USER,
            password=PASSWORD,
            hostkey_verify=HOSTKEY_VERIFY,
            device_params={"name": "iosxe"}
        )
        print("Connection successful!")
        return m
    except Exception as e:
        print(f"Error connecting to the device: {e}")
        return None

def get_interfaces_extended(m):
    """Retrieves extended interface information from the device, including error counters."""
    print("\n--- Getting Extended Interface Information ---")
    try:
        # The XML filter is modified to also request interface statistics
        interface_filter = """
        <filter xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
            <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
                <interface>
                    <name/>
                    <description/>
                    <enabled/>
                    <statistics/>
                </interface>
            </interfaces>
            <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native">
                <interface>
                    <GigabitEthernet>
                        <name/>
                        <ip>
                            <address>
                                <primary>
                                    <address/>
                                </primary>
                            </address>
                        </ip>
                        <switchport>
                            <mode>
                                <access/>
                                <trunk/>
                            </mode>
                            <access>
                                <vlan/>
                            </access>
                            <trunk>
                                <allowed>
                                    <vlan>
                                        <vlans/>
                                    </vlan>
                                </allowed>
                            </trunk>
                        </switchport>
                    </GigabitEthernet>
                    <Loopback>
                        <name/>
                        <ip>
                            <address>
                                <primary>
                                    <address/>
                                </primary>
                            </address>
                        </ip>
                    </Loopback>
                </interface>
            </native>
        </filter>
        """
        result = m.get(filter=interface_filter)
        root = ET.fromstring(result.xml)

        # Define all required namespaces
        ns = {
            'nc': 'urn:ietf:params:xml:ns:netconf:base:1.0',
            'if': 'urn:ietf:params:xml:ns:yang:ietf-interfaces',
            'ios-native': 'http://cisco.com/ns/yang/Cisco-IOS-XE-native'
        }

        # Find all interfaces from the native model for comprehensive data
        interfaces = root.findall('.//ios-native:interface/*', ns)
        if not interfaces:
            print("No interfaces found.")
            return

        print("{:<20} {:<15} {:<10} {:<10} {:<15} {:<12} {:<12} {:<30}".format(
            "Name", "IP Address", "Status", "Mode", "VLAN", "In-Errors", "Out-Errors", "Description"
        ))
        print("-" * 140)

        for native_iface in interfaces:
            name_elem = native_iface.find('ios-native:name', ns)
            # Correctly extract the interface type from the XML tag itself
            iface_type = native_iface.tag.replace(f'{{{ns["ios-native"]}}}', '')
            # Construct the full interface name by combining the type and the name element
            full_name = f"{iface_type}{name_elem.text}" if name_elem is not None else iface_type

            ip_address = ""
            status = "N/A"
            mode = "N/A"
            vlan = "N/A"
            description = ""
            in_errors = "0"
            out_errors = "0"

            # Get IETF interface data (for enabled/description/statistics) using the full name
            ietf_iface = root.find(f'.//if:interface[if:name="{full_name}"]', ns)
            if ietf_iface is not None:
                description = ietf_iface.find('if:description', ns).text if ietf_iface.find('if:description', ns) is not None else ""
                enabled_elem = ietf_iface.find('if:enabled', ns)
                # Check for the presence of the 'enabled' tag to determine status
                status = "UP" if enabled_elem is None or enabled_elem.text.lower() == 'true' else "DOWN"

                # Get interface statistics
                stats_elem = ietf_iface.find('if:statistics', ns)
                if stats_elem is not None:
                    in_errors_elem = stats_elem.find('if:in-errors', ns)
                    out_errors_elem = stats_elem.find('if:out-errors', ns)
                    in_errors = in_errors_elem.text if in_errors_elem is not None else "0"
                    out_errors = out_errors_elem.text if out_errors_elem is not None else "0"

            # Get IP address from native model
            ip_elem = native_iface.find('ios-native:ip/ios-native:address/ios-native:primary/ios-native:address', ns)
            if ip_elem is not None:
                ip_address = ip_elem.text
            
            # Get switchport mode and VLAN
            mode_elem = native_iface.find('ios-native:switchport/ios-native:mode', ns)
            if mode_elem is not None:
                if mode_elem.find('ios-native:access', ns) is not None:
                    mode = "Access"
                    vlan_elem = native_iface.find('ios-native:switchport/ios-native:access/ios-native:vlan', ns)
                    if vlan_elem is not None:
                        vlan = vlan_elem.text
                elif mode_elem.find('ios-native:trunk', ns) is not None:
                    mode = "Trunk"
                    trunk_vlan_elem = native_iface.find('ios-native:switchport/ios-native:trunk/ios-native:allowed/ios-native:vlan/ios-native:vlans', ns)
                    if trunk_vlan_elem is not None:
                        vlan = f"Trunk {trunk_vlan_elem.text}"

            print("{:<20} {:<15} {:<10} {:<10} {:<15} {:<12} {:<12} {:<30}".format(
                full_name, ip_address, status, mode, vlan, in_errors, out_errors, description
            ))
            
    except RPCError as rpc_e:
        print(f"NETCONF RPC Error: {rpc_e.info}")
    except Exception as e:
        print(f"Error getting interfaces: {e}")

def main():
    """Main function to run the NETCONF client application."""
    print("Cisco NETCONF Information Retriever")

    m = connect_netconf()
    if m:
        try:
            # Get extended interface information
            get_interfaces_extended(m)

        finally:
            # Always close the connection
            if m.connected:
                m.close_session()
                print("\nConnection closed.")
    else:
        print("Application terminated due to connection error.")

if __name__ == "__main__":
    main()
