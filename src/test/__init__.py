import logging

import connexion
import requests
from flask_testing import TestCase

from encoder import JSONEncoder

from configparser import ConfigParser
from clients import tf_sdk
import util

CONFIG = ConfigParser()
CONFIG.read("conf/config.cfg")
HOST = CONFIG.get("server", "host")
PORT = int(CONFIG.get("server", "port"))
CLIENT_ID = CONFIG.get("keycloak", "client1_id")
CLIENT_SECRET = CONFIG.get("keycloak", "client1_secret")
SERVER = "/operatorplatform/federation/v1"
HOST_KEYCLOAK = CONFIG.get("keycloak", "host")
PORT_KEYCLOAK = int(CONFIG.get("keycloak", "port"))

# Dual role testing configuration
PARTNER_API_ROOT = "http://127.0.0.1:8990"


class BaseTestCase(TestCase):

    def create_app(self):
        # logging.getLogger('connexion.operation').setLevel('ERROR')
        logging.basicConfig(level=logging.ERROR)
        app = connexion.App(__name__, specification_dir='../swagger/')
        app.app.json_encoder = JSONEncoder
        app.add_api('swagger.yaml')

        # keycloak
        self.client_id = CLIENT_ID
        self.client_secret = CLIENT_SECRET

        # Base url application server
        self.base_url = f"{HOST}:{PORT}{SERVER}"

        # Partner OP (POP) configuration
        self.artefact_id_pop = "3fa85f64-5717-4562-b3fc-222222222222"
        self.app_id_pop = "test_app_pop"
        self.artefact_name_pop = "ollama"
        self.artefact_repo_pop = "https://otwld.github.io/ollama-helm/"

        # Originating OP (OOP) configuration
        self.artefact_id_oop = "3fa85f64-5717-4562-b3fc-222222222223"
        self.app_id_oop = "test_app_oop"
        self.artefact_name_oop = "kubernetes-dashboard"
        self.artefact_repo_oop = "https://kubernetes.github.io/dashboard/"

        # Common artifact configuration
        self.app_provider = "test_app_provider"
        self.artefact_version = "0.3.0"
        self.repo_type = util.RepoType.PUBLIC.value

        return app.app

    def get_access_token(self):
        # URL to obtain access token from Keycloak
        token_url = f"http://{HOST_KEYCLOAK}:{PORT_KEYCLOAK}/realms/federation/protocol/openid-connect/token"

        payload = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials"
        }

        try:
            # POST to  obtain access token
            response = requests.post(token_url, data=payload)
            # Returns access token
            return response.json()["access_token"]
        except Exception as e:
            print(f"Warning: Could not get access token: {e}")
            return "mock_token_for_testing"

    def make_request_partner_op(self, method, url, body=None, token=None):
        """Make request as Partner OP (external request without X-Internal header)"""
        headers = {
            "Content-Type": "application/json; accept=application/json",
            "Authorization": f"Bearer {token or self.get_access_token()}"
        }

        if method.upper() == "GET":
            return requests.get(url, headers=headers)
        elif method.upper() == "POST":
            return requests.post(url, headers=headers, json=body)
        elif method.upper() == "PUT":
            return requests.put(url, headers=headers, json=body)
        elif method.upper() == "PATCH":
            return requests.patch(url, headers=headers, json=body)
        elif method.upper() == "DELETE":
            return requests.delete(url, headers=headers)

    def make_request_originating_op(self, method, url, body=None, token=None, partner_api_root=None):
        """Make request as Originating OP (internal request with X-Internal header)"""
        headers = {
            "Content-Type": "application/json; accept=application/json",
            "Authorization": f"Bearer {token or self.get_access_token()}",
            "X-Internal": "true",
            "X-Partner-Api-Root": partner_api_root or PARTNER_API_ROOT
        }

        if method.upper() == "GET":
            return requests.get(url, headers=headers)
        elif method.upper() == "POST":
            return requests.post(url, headers=headers, json=body)
        elif method.upper() == "PUT":
            return requests.put(url, headers=headers, json=body)
        elif method.upper() == "PATCH":
            return requests.patch(url, headers=headers, json=body)
        elif method.upper() == "DELETE":
            return requests.delete(url, headers=headers)

    def run_both_roles(self, test_func, *args, **kwargs):
        """Helper method to run a test function for both Partner OP and Originating OP roles"""
        results = {}

        # Test Partner OP role (external request)
        try:
            results['partner_op'] = test_func('partner_op', *args, **kwargs)
        except Exception as e:
            results['partner_op'] = {'error': str(e)}

        # Test Originating OP role (internal request)
        try:
            results['originating_op'] = test_func('originating_op', *args, **kwargs)
        except Exception as e:
            results['originating_op'] = {'error': str(e)}

        return results

    def post_federation(self, token, role='partner_op'):
        """Create federation context for specified role"""
        federation_context_id = ""

        url = f"http://{self.base_url}/partner"
        body = {
            "origOPFederationId": "string",
            "origOPCountryCode": "US",
            "origOPMobileNetworkCodes": {
                "mcc": "111",
                "mncs": [
                    "11"
                ]
            },
            "origOPFixedNetworkCodes": [
                "string"
            ],
            "initialDate": "2024-02-26T11:05:07.925Z",
            "partnerStatusLink": "string",
            "partnerCallbackCredentials": {
                "tokenUrl": "string",
                "clientId": "string",
                "clientSecret": "string"
            }
        }

        if role == 'originating_op':
            response = self.make_request_originating_op("POST", url, body, token)
        else:
            response = self.make_request_partner_op("POST", url, body, token)

        assert response.status_code == 200
        data_response = response.json()
        federation_context_id = data_response.get("federationContextId")

        return federation_context_id

    def post_availability_zones(self, federation_context_id, zone_id, token, role='partner_op'):
        """Create availability zones for specified role"""
        url = f"http://{self.base_url}/{federation_context_id}/zones"
        body = {
            "acceptedAvailabilityZones": [
                zone_id
            ],
            "availZoneNotifLink": "string"
        }

        if role == 'originating_op':
            response = self.make_request_originating_op("POST", url, body, token)
        else:
            response = self.make_request_partner_op("POST", url, body, token)

        assert response.status_code == 200
        return

    def post_artefact(self, federation_context_id, artefact_id, artefact_name, artefact_repo, token,
                      role='partner_op'):
        """Create artefact for specified role"""
        url = f"http://{self.base_url}/{federation_context_id}/artefact"
        body = {
            "artefactId": artefact_id,
            "appProviderId": self.app_provider,
            "artefactName": artefact_name,
            "artefactVersionInfo": self.artefact_version,
            "artefactVirtType": "CONTAINER_TYPE",
            "artefactDescriptorType": "HELM",
            "repoType": self.repo_type,
            "artefactRepoLocation": {
                "repoURL": artefact_repo
            },
            "componentSpec": [
                {
                    "componentName": artefact_name,
                    "images": [
                        artefact_id
                    ],
                    "numOfInstances": 1,
                    "restartPolicy": "RESTART_POLICY_ALWAYS",
                    "computeResourceProfile": {
                        "cpuArchType": "ISA_X86_64",
                        "numCPU": "500m",
                        "memory": 0
                    }
                }
            ]
        }

        if role == 'originating_op':
            response = self.make_request_originating_op("POST", url, body, token)
        else:
            response = self.make_request_partner_op("POST", url, body, token)

        assert response.status_code == 200
        return

    def post_onboarding(self, federation_context_id, app_id, zone_id, artefact_id, token, role='partner_op'):
        """Create onboarding for specified role"""
        url = f"http://{self.base_url}/{federation_context_id}/application/onboarding"
        body = {
            "appId": app_id,
            "appProviderId": self.app_provider,
            "appDeploymentZones": [
                zone_id
            ],
            "appMetaData": {
                "appName": "dsdsdsdssdssdsdssd",
                "version": "string",
                "appDescription": "sdssdssdsdssdsdsdss",
                "mobilitySupport": False,
                "accessToken": "sdsddssddssdsssdsdsdsdsdsdsdsddsddsdsdsdsdsd",
                "category": "IOT"
            },
            "appQoSProfile": {
                "latencyConstraints": "NONE",
                "bandwidthRequired": 1,
                "multiUserClients": "APP_TYPE_SINGLE_USER",
                "noOfUsersPerAppInst": 1,
                "appProvisioning": True
            },
            "appComponentSpecs": [
                {
                    "serviceNameNB": "dsdsdsdsdsdsdsdsdsdds",
                    "serviceNameEW": "sdsdsdsdddsssdsdssdsd",
                    "componentName": "sdssssssssdsdsdsdsdss",
                    "artefactId": artefact_id
                }
            ],
            "appStatusCallbackLink": "string"
        }

        if role == 'originating_op':
            response = self.make_request_originating_op("POST", url, body, token)
        else:
            response = self.make_request_partner_op("POST", url, body, token)

        assert response.status_code == 202
        return

    def delete_deployments(self, federation_id, app_id, instance_id, zone_id, token, role='partner_op'):
        """Delete deployments for specified role"""
        url = f"http://{self.base_url}/{federation_id}/application/lcm/app/{app_id}/instance/{instance_id}/zone/{zone_id}"

        if role == 'originating_op':
            response = self.make_request_originating_op("DELETE", url, token=token)
        else:
            response = self.make_request_partner_op("DELETE", url, token=token)

        return response

    def delete_onboarding(self, federation_id, app_id, token, role='partner_op'):
        """Delete onboarding for specified role"""
        url = f"http://{self.base_url}/{federation_id}/application/onboarding/app/{app_id}"

        if role == 'originating_op':
            response = self.make_request_originating_op("DELETE", url, token=token)
        else:
            response = self.make_request_partner_op("DELETE", url, token=token)

        return response

    def delete_artefact(self, federation_id, artefact_id, token, role='partner_op'):
        """Delete artefact for specified role"""
        url = f"http://{self.base_url}/{federation_id}/artefact/{artefact_id}"

        if role == 'originating_op':
            response = self.make_request_originating_op("DELETE", url, token=token)
        else:
            response = self.make_request_partner_op("DELETE", url, token=token)

        return response

    def delete_zone(self, federation_id, zone_id, token, role='partner_op'):
        """Delete zone for specified role"""
        url = f"http://{self.base_url}/{federation_id}/zones/{zone_id}"

        if role == 'originating_op':
            response = self.make_request_originating_op("DELETE", url, token=token)
        else:
            response = self.make_request_partner_op("DELETE", url, token=token)

        return response

    def delete_federation(self, federation_id, token, role='partner_op'):
        """Delete federation for specified role"""
        url = f"http://{self.base_url}/{federation_id}/partner"

        if role == 'originating_op':
            response = self.make_request_originating_op("DELETE", url, token=token)
        else:
            response = self.make_request_partner_op("DELETE", url, token=token)

        return response

    def get_federation(self, federation_id, token, role='partner_op'):
        """Get federation for specified role"""
        url = f"http://{self.base_url}/{federation_id}/partner"

        if role == 'originating_op':
            response = self.make_request_originating_op("GET", url, token=token)
        else:
            response = self.make_request_partner_op("GET", url, token=token)

        return response.json()

    def get_availability_zone(self, federation_id, zone_id, token, role='partner_op'):
        """Get zone details for specified role"""
        url = f"http://{self.base_url}/{federation_id}/zones/{zone_id}"

        if role == 'originating_op':
            response = self.make_request_originating_op("GET", url, token=token)
        else:
            response = self.make_request_partner_op("GET", url, token=token)

        return response.json()

    def get_zone_from_partner_details(self, federation_id, token, role='partner_op'):
        zone_selected = ""

        try:
            partner_details = self.get_federation(federation_id, token, role)
            # Get zone list
            zones_list = partner_details.get("offeredAvailabilityZones")

            if not zones_list:
                return zone_selected

            for zone in zones_list:
                # If the zone value is a dict, is a correct zone, else there is an issue and returns a str
                if isinstance(zone, dict):
                    zone_id = zone.get("zoneId")
                    if zone_id:
                        zone_selected = zone_id
                        break
        except Exception as e:
            print(f"Error getting zone from partner details: {e}")
            zone_selected = ""

        return zone_selected

    def get_flavour_from_zone_details(self, federation_id, zone_id, token, role='partner_op'):
        flavour_selected = ""

        try:
            zone_details = self.get_availability_zone(federation_id, zone_id, token, role)
            flavours = zone_details.get("flavoursSupported")
            if len(flavours) > 0:
                for f in flavours:
                    flavour_selected = f.get("flavourId")
                    break
        except:
            flavour_selected = ""

        return flavour_selected

    def get_federation_context(self, token, role='partner_op'):
        """Get federation resources for specified role"""
        url = f"http://{self.base_url}/fed-context-id"

        if role == 'originating_op':
            response = self.make_request_originating_op("GET", url, token=token)
        else:
            response = self.make_request_partner_op("GET", url, token=token)

        return response.json()
