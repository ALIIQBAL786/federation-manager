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
from configparser import ConfigParser
from sunrise6g_opensdk.common.sdk import Sdk as sdkclient
import logging

logger = logging.getLogger(__name__)

CONFIG = ConfigParser()
CONFIG.read("conf/config.cfg")
HOST = CONFIG.get("edge_cloud_platform", "host")
PORT = int(CONFIG.get("edge_cloud_platform", "port"))
CLIENT_NAME = CONFIG.get("edge_cloud_platform", "client_name")
FLAVOUR_ID = CONFIG.get("edge_cloud_platform", "flavour_id")


class EdgeCloudClient:
    """
    EdgeCloud Client using sunrise6g_opensdk with _gsma functions for FM operations
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EdgeCloudClient, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, host=HOST, port=PORT, client_name=CLIENT_NAME):
        if self._initialized:
            return

        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.client_name = client_name

        client_specs = {
            "edgecloud": {
                "client_name": client_name,
                "base_url": self.base_url,
                "flavour_id": FLAVOUR_ID
            }
        }

        try:
            clients = sdkclient.create_adapters_from(client_specs)
            self.edgecloud_client = clients.get("edgecloud")
            self._initialized = True
            logger.info(f"EdgeCloud client initialized with base_url: {self.base_url}")
        except Exception as e:
            logger.error(f"Failed to initialize EdgeCloud client: {e}")
            raise

    # Zone Management Functions
    def get_list_zones(self):
        """Get list of all available zones using GSMA-compliant API"""
        try:
            response = self.edgecloud_client.get_edge_cloud_zones_list_gsma()
            return response.json()
        except Exception as e:
            logger.error(f"Error getting zones: {e}")
            raise

    def get_zones(self):
        """Get detailed info of all available zones using GSMA-compliant API"""
        try:
            response = self.edgecloud_client.get_edge_cloud_zones_gsma()
            return response.json()
        except Exception as e:
            logger.error(f"Error getting zones: {e}")
            raise

    def get_zone_by_zone_id(self, zone_id):
        """Get zone details by zone ID using GSMA-compliant API"""
        try:
            response = self.edgecloud_client.get_edge_cloud_zone_details_gsma(zone_id)
            return response.json()
        except Exception as e:
            logger.error(f"Error getting zone {zone_id}: {e}")
            raise

    # Artefact Management Functions
    def onboarding_artefact_gsma(self, artefact_data):
        """Upload artefact using GSMA-compliant API"""
        try:
            return self.edgecloud_client.create_artefact_gsma(artefact_data)
        except Exception as e:
            logger.error(f"Error uploading artefact: {e}")
            raise

    def delete_artefact_gsma(self, artefact_id):
        """Delete artefact using GSMA-compliant API"""
        try:
            return self.edgecloud_client.delete_artefact_gsma(artefact_id)
        except Exception as e:
            logger.error(f"Error deleting artefact {artefact_id}: {e}")
            raise

    # Application Onboarding Functions
    def get_onboarding(self, app_id):
        """Get application onboarding details using GSMA-compliant API"""
        try:
            return self.edgecloud_client.get_onboarded_app_gsma(app_id)
        except Exception as e:
            logger.error(f"Error getting onboarding for app {app_id}: {e}")
            raise

    def post_onboarding(self, onboarding_data):
        """Create application onboarding using GSMA-compliant API"""
        try:
            return self.edgecloud_client.onboard_app_gsma(onboarding_data)
        except Exception as e:
            logger.error(f"Error creating onboarding: {e}")
            raise

    def update_onboarding(self, app_id, onboarding_data):
        """Update application onboarding using GSMA-compliant API"""
        try:
            return self.edgecloud_client.patch_onboarded_app_gsma(app_id, onboarding_data)
        except Exception as e:
            logger.error(f"Error updating onboarding for app {app_id}: {e}")
            raise

    def delete_onboarding(self, app_id):
        """Delete application onboarding using GSMA-compliant API"""
        try:
            return self.edgecloud_client.delete_onboarded_app_gsma(app_id)
        except Exception as e:
            logger.error(f"Error deleting onboarding for app {app_id}: {e}")
            raise

    # Application Deployment Functions
    def post_app_command(self, deployment_data):
        """Deploy application using GSMA-compliant API"""
        try:
            return self.edgecloud_client.deploy_app_gsma(deployment_data)
        except Exception as e:
            logger.error(f"Error deploying app: {e}")
            raise

    def get_app_by_zone_app_instance_id(self, app_id, app_instance_id, zone_id):
        """Get application instance details using GSMA-compliant API"""
        try:
            return self.edgecloud_client.get_deployed_app_gsma(app_id, app_instance_id, zone_id)
        except Exception as e:
            logger.error(f"Error getting app instance {app_instance_id} in zone {zone_id}: {e}")
            raise

    def delete_app(self, app_id, app_instance_id, zone_id):
        """Delete application instance using GSMA-compliant API"""
        try:
            return self.edgecloud_client.undeploy_app_gsma(app_id, app_instance_id, zone_id)
        except Exception as e:
            logger.error(f"Error deleting app instance {app_instance_id}: {e}")
            raise


# Global client instance
_client_instance = None


def get_client():
    """Get the singleton EdgeCloud client instance"""
    global _client_instance
    if _client_instance is None:
        _client_instance = EdgeCloudClient()
    return _client_instance


# Convenience functions for direct usage
def get_list_zones():
    """Get all available zones"""
    return get_client().get_list_zones()


def get_zones():
    """Get all available zones"""
    return get_client().get_zones()


def get_zone_by_zone_id(zone_id):
    """Get zone details by zone ID"""
    return get_client().get_zone_by_zone_id(zone_id)


def onboarding_artefact(artefact_data):
    """Upload artefact"""
    return get_client().onboarding_artefact_gsma(artefact_data)


def delete_artefact(artefact_id):
    """Delete artefact"""
    return get_client().delete_artefact_gsma(artefact_id)


def get_onboarding(app_id):
    """Get application onboarding details"""
    return get_client().get_onboarding(app_id)


def post_onboarding(onboarding_data):
    """Create application onboarding"""
    return get_client().post_onboarding(onboarding_data)


def update_onboarding(app_id, onboarding_data):
    """Update application onboarding"""
    return get_client().update_onboarding(app_id, onboarding_data)


def delete_onboarding(app_id):
    """Delete application onboarding"""
    return get_client().delete_onboarding(app_id)


def post_app_command(deployment_data):
    """Deploy application"""
    return get_client().post_app_command(deployment_data)


def get_app_by_zone_app_instance_id(app_id, app_instance_id, zone_id):
    """Get application instance details"""
    return get_client().get_app_by_zone_app_instance_id(app_id, app_instance_id, zone_id)


def delete_app(app_id, app_instance_id, zone_id):
    """Delete application instance"""
    return get_client().delete_app(app_id, app_instance_id, zone_id)
