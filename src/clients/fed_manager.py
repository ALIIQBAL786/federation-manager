# -------------------------------------------------------------------------- #
# Copyright 2025-present, Federation Manager, by Software Networks, i2CAT    #
#                                                                            #
# Licensed under the Apache License, Version 2.0 (the "License"); you may    #
# not use this file except in compliance with the License. You may obtain    #
# a copy of the License at                                                   #
#                                                                            #
# http://www.apache.org/licenses/LICENSE-2.0                                 #
#                                                                            #
# Unless required by applicable law or agreed to in writing, software        #
# distributed under the License is distributed on an "AS IS" BASIS,          #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.   #
# See the License for the specific language governing permissions and        #
# limitations under the License.                                             #
# -------------------------------------------------------------------------- #
import requests
from urllib.parse import urlparse


def check_url(api_root, path):

    url = f"{api_root}/operatorplatform/federation/v1/{path}"
    parsed_url = urlparse(url)
    try:
        if parsed_url.scheme and parsed_url.netloc:
            requests.head(url, timeout=5)
            return url
    except requests.RequestException:
        return None


def create_federation(body, token, api_root):

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}"
    }

    partner_op_url = check_url(api_root, "partner")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.post(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def get_federation(federation_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/partner")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def update_federation(federation_id, body, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/partner")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.patch(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def delete_federation(federation_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/partner")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.delete(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def get_federation_context_id(token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, "fed-context-id")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)

    return response.json()


def create_availability_zones(federation_id, body, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/zones")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.post(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def get_availability_zones(federation_id, zone_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/zones/{zone_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Zone not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def delete_availability_zones(federation_id, zone_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/zones/{zone_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.delete(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Zone not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def create_artefact(federation_id, body, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/artefact")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.post(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def get_artefact(federation_id, artefact_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/artefact/{artefact_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Artefact not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def delete_artefact(federation_id, artefact_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/artefact/{artefact_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.delete(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Artefact not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def create_profile(federation_id, body, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/application/onboarding")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.post(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def delete_profile(federation_id, app_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/application/onboarding/app/{app_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.delete(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Application not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def update_profile(federation_id, app_id, body, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/application/onboarding/app/{app_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.patch(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Application not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def get_profile(federation_id, app_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/application/onboarding/app/{app_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Application not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def get_all_instances_deployment(federation_id, app_id, app_provider_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root,
                               f"{federation_id}/application/lcm/app/{app_id}/appProvider/{app_provider_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Application instances not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def get_instance_details_deployment(federation_id, app_id, app_instance_id, zone_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root,
                               f"{federation_id}/application/lcm/app/{app_id}/instance/{app_instance_id}/zone/{zone_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.get(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Application instance not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()


def install_app_deployment(federation_id, body, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root, f"{federation_id}/application/lcm")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    json_payload = body.to_gsma_input()

    response = requests.post(partner_op_url, headers=headers, json=json_payload)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Federation not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}
    
    data_response = response.json()

    return data_response


def remove_app_deployment(federation_id, app_id, app_instance_id, zone_id, token, api_root):

    headers = {"Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {token}"}

    partner_op_url = check_url(api_root,
                               f"{federation_id}/application/lcm/app/{app_id}/instance/{app_instance_id}/zone/{zone_id}")
    if not partner_op_url:
        return {"error": f"Invalid URL: {partner_op_url}"}

    response = requests.delete(partner_op_url, headers=headers)
    
    # Handle different HTTP status codes
    if response.status_code == 404:
        return {"error": "Application instance not found", "status_code": 404}
    elif response.status_code >= 400:
        return {"error": f"HTTP {response.status_code}: {response.text}", "status_code": response.status_code}

    return response.json()
