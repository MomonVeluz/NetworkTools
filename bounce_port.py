# File 1: app.py
# This is the main Flask application.

from flask import Flask, render_template_string, request, jsonify
import subprocess
import os

app = Flask(__name__)

# Basic HTML template for the web form.
# The template includes some basic Tailwind CSS classes for a clean look.
# It uses a modern, responsive design.
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cisco Switchport Bouncer</title>
    <!-- Tailwind CSS CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            background-color: #f3f4f6;
        }
    </style>
</head>
<body class="bg-gray-100 flex items-center justify-center min-h-screen">
    <div class="bg-white p-8 rounded-2xl shadow-xl w-full max-w-lg space-y-6 transform transition-all hover:scale-105">
        <div class="text-center">
            <h1 class="text-3xl font-bold text-gray-800">Switchport Bouncer</h1>
            <p class="mt-2 text-gray-500">Bounce a Cisco switchport using Ansible.</p>
        </div>
        
        <form id="bounceForm" class="space-y-4">
            <div>
                <label for="ip_address" class="block text-sm font-medium text-gray-700">Device IP Address</label>
                <input type="text" id="ip_address" name="ip_address" required 
                       class="mt-1 block w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm transition-colors duration-200">
            </div>
            <div>
                <label for="port_number" class="block text-sm font-medium text-gray-700">Port Number (e.g., GigabitEthernet0/1)</label>
                <input type="text" id="port_number" name="port_number" required 
                       class="mt-1 block w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm transition-colors duration-200">
            </div>
            
            <button type="submit" 
                    class="w-full flex justify-center py-3 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition-colors duration-200">
                Bounce Port
            </button>
        </form>
        
        <div id="status" class="mt-6 p-4 rounded-lg text-center font-medium" style="display:none;"></div>

    </div>

    <script>
        document.getElementById('bounceForm').addEventListener('submit', async function(event) {
            event.preventDefault(); // Prevent default form submission
            
            const form = event.target;
            const formData = new FormData(form);
            const statusDiv = document.getElementById('status');
            
            statusDiv.style.display = 'block';
            statusDiv.className = 'mt-6 p-4 rounded-lg text-center font-medium bg-blue-100 text-blue-800';
            statusDiv.textContent = 'Executing Ansible playbook... Please wait.';

            try {
                const response = await fetch('/bounce', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                
                if (response.ok) {
                    statusDiv.className = 'mt-6 p-4 rounded-lg text-center font-medium bg-green-100 text-green-800';
                    statusDiv.innerHTML = `
                        <p><strong>Success!</strong> Port bounce initiated.</p>
                        <pre class="text-left mt-2 p-2 bg-green-50 rounded-md overflow-x-auto text-xs">${result.output}</pre>
                    `;
                } else {
                    statusDiv.className = 'mt-6 p-4 rounded-lg text-center font-medium bg-red-100 text-red-800';
                    statusDiv.innerHTML = `
                        <p><strong>Error:</strong> Failed to execute playbook.</p>
                        <pre class="text-left mt-2 p-2 bg-red-50 rounded-md overflow-x-auto text-xs">${result.error}</pre>
                    `;
                }
            } catch (error) {
                statusDiv.className = 'mt-6 p-4 rounded-lg text-center font-medium bg-red-100 text-red-800';
                statusDiv.innerHTML = `
                    <p><strong>Fatal Error:</strong> An unexpected error occurred.</p>
                    <pre class="text-left mt-2 p-2 bg-red-50 rounded-md overflow-x-auto text-xs">${error.message}</pre>
                `;
            }
        });
    </script>
</body>
</html>
"""

# The playbook file will be created on the fly for simplicity.
# In a real-world scenario, you would keep this as a separate, pre-existing file.
PLAYBOOK_CONTENT = """
---
- name: Bounce Cisco Switchport
  hosts: "{{ target_host }}"
  gather_facts: no
  connection: network_cli
  vars:
    ansible_network_os: cisco.ios.ios
    ansible_user: your_ansible_username  # Replace with your username
    ansible_password: your_ansible_password  # Replace with your password
    # For security, consider using Ansible Vault or environment variables for credentials.

  tasks:
    - name: "Shut down interface {{ target_port }}"
      cisco.ios.ios_config:
        parents: "interface {{ target_port }}"
        lines:
          - "shutdown"

    - name: "Wait for 5 seconds to ensure port is down"
      ansible.builtin.pause:
        seconds: 5

    - name: "No shut interface {{ target_port }}"
      cisco.ios.ios_config:
        parents: "interface {{ target_port }}"
        lines:
          - "no shutdown"
"""

# Inventory file for Ansible
INVENTORY_CONTENT = """
[network_devices]
{{ target_host }}
"""

@app.route("/")
def index():
    """Renders the main HTML form."""
    return render_template_string(HTML_TEMPLATE)

@app.route("/bounce", methods=["POST"])
def bounce_port():
    """
    Handles the form submission, creates necessary files, and runs the Ansible playbook.
    """
    ip_address = request.form.get("ip_address")
    port_number = request.form.get("port_number")

    if not ip_address or not port_number:
        return jsonify({"error": "IP address and port number are required."}), 400

    try:
        # Create a temporary hosts file and playbook file for this run.
        # This is a simple approach; for production, you might manage these files differently.
        hosts_file_path = "hosts"
        playbook_file_path = "bounce_port.yml"
        
        # Write the dynamic hosts file.
        with open(hosts_file_path, "w") as f:
            f.write(INVENTORY_CONTENT.replace("{{ target_host }}", ip_address))

        # Write the playbook file.
        with open(playbook_file_path, "w") as f:
            f.write(PLAYBOOK_CONTENT)

        # Construct the command to run the Ansible playbook.
        # We pass the IP and port as extra variables (-e).
        command = [
            "ansible-playbook",
            "-i", hosts_file_path,
            playbook_file_path,
            "-e", f"target_host={ip_address}",
            "-e", f"target_port={port_number}"
        ]

        # Execute the command and capture the output.
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )

        # Clean up the temporary files after the run.
        os.remove(hosts_file_path)
        os.remove(playbook_file_path)

        return jsonify({"output": result.stdout}), 200

    except subprocess.CalledProcessError as e:
        # Handle errors from the playbook execution.
        return jsonify({"error": e.stderr}), 500
    except Exception as e:
        # Handle other potential errors.
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
