import requests
import json
import warnings

# Suppress the InsecureRequestWarning from requests for self-signed certificates in labs
warnings.filterwarnings("ignore", message="Unverified HTTPS request")

# --- Configuration ---
# Replace with the actual IP address of your Cisco 8000V router.
HOST = '192.168.68.112'
# Use the username and password configured for RESTCONF access on the device.
USERNAME = 'admin'
PASSWORD = 'I0yf7fewch33'

# --- RESTCONF API Endpoint ---
# This is the base URL for the RESTCONF data API on a Cisco IOS XE device.
# The `ietf-interfaces` YANG model is used to get all interface data.
URL = f"https://{HOST}/restconf/data/ietf-interfaces:interfaces"

# --- HTTP Request Headers ---
# Tell the device we want the response in JSON format based on the YANG model.
HEADERS = {
    'Accept': 'application/yang-data+json'
}

def get_interfaces_config():
    """
    Retrieves the configuration for all interfaces on a Cisco device
    using the RESTCONF protocol.
    """
    print(f"Attempting to retrieve interface configurations from {HOST}...")

    try:
        # Perform the GET request to the RESTCONF endpoint.
        # We use `verify=False` to ignore SSL certificate warnings, common in lab environments.
        response = requests.get(
            URL,
            headers=HEADERS,
            auth=(USERNAME, PASSWORD),
            verify=False
        )

        # Check if the request was successful (HTTP status code 200).
        if response.status_code == 200:
            print("Successfully retrieved data!")
            # Parse the JSON response.
            data = response.json()
            
            # The interface data is a list of dictionaries. We can iterate over it.
            interfaces = data.get('ietf-interfaces:interfaces', {}).get('interface', [])
            
            if not interfaces:
                print("No interfaces found in the response.")
                return

            print("\n--- Interface Configurations ---")
            for interface in interfaces:
                name = interface.get('name', 'N/A')
                config_status = "enabled" if interface.get('enabled', False) else "disabled"
                
                print(f"  Interface: {name}")
                print(f"  Status: {config_status}")
                
                # Check for IP address information
                ipv4_data = interface.get('ietf-ip:ipv4')
                if ipv4_data and 'address' in ipv4_data:
                    for addr in ipv4_data['address']:
                        ip_address = addr.get('ip')
                        netmask = addr.get('netmask')
                        print(f"    IPv4 Address: {ip_address}/{netmask}")
                
                ipv6_data = interface.get('ietf-ip:ipv6')
                if ipv6_data and 'address' in ipv6_data:
                    for addr in ipv6_data['address']:
                        ip_address = addr.get('ip')
                        prefix_length = addr.get('prefix-length')
                        print(f"    IPv6 Address: {ip_address}/{prefix_length}")

                print("-" * 30)

        else:
            # Print an error if the request was not successful.
            print(f"Failed to retrieve data. Status Code: {response.status_code}")
            print(f"Response Body: {response.text}")

    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")

if __name__ == '__main__':
    get_interfaces_config()
