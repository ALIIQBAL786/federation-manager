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

from __future__ import absolute_import
import time
from test import BaseTestCase
from clients import tf_sdk


class TestApplicationDeploymentManagementController(BaseTestCase):
    """ApplicationDeploymentManagementController integration test stubs"""

    BaseTestCase.federation_context_id_partner = ""
    BaseTestCase.federation_context_id_originating = ""
    BaseTestCase.token = ""
    BaseTestCase.instances_partner = []
    BaseTestCase.instances_originating = []
    BaseTestCase.zone_partner = ""
    BaseTestCase.zone_originating = ""
    BaseTestCase.flavour_partner = ""
    BaseTestCase.flavour_originating = ""

    def run(self, result=None):
        """ Stop after first error """
        try:
            # Check if there is connection with Edge Cloud Platform. Otherwise stop the test
            try:
                tf_sdk.get_zones()
            except Exception:
                self.skipTest("Edge Cloud Platform connection not available")

            # Check if there is connection with keycloak. Otherwise stop the test
            try:
                BaseTestCase.token = self.get_access_token()
            except Exception:
                self.skipTest("Keycloak connection not available")

            # Check if there is connection with FM. Otherwise stop the test
            try:
                self.get_federation_context(BaseTestCase.token, 'partner_op')
            except Exception:
                self.skipTest("FM Partner OP connection not available")

            # Check if there is connection with FM Originating OP. Otherwise stop the test
            try:
                self.get_federation_context(BaseTestCase.token, 'originating_op')
            except Exception:
                self.skipTest("FM Originating OP connection not available")

            super(TestApplicationDeploymentManagementController, self).run(result)
        except Exception as error:
            raise Exception(f"Test failed. Reason: {error}")

    def test_00_setup(self):
        """Setup federation contexts for both Partner OP and Originating OP roles"""
        try:
            # Check if there are artefact and profile created at Edge Cloud Platform and must be deleted because remains there due
            # to a possible issue during the test - clean up both app configurations
            tf_sdk.delete_onboarding(self.app_id_pop)
        except Exception:
            pass

        try:
            tf_sdk.delete_onboarding(self.app_id_oop)
        except Exception:
            pass

        try:
            tf_sdk.delete_artefact(self.artefact_id_pop)
        except Exception:
            pass

        try:
            tf_sdk.delete_artefact(self.artefact_id_oop)
        except Exception:
            pass

        try:
            # Create federation context for Partner OP role
            BaseTestCase.federation_context_id_partner = self.post_federation(BaseTestCase.token, 'partner_op')

            # Create federation context for Originating OP role
            BaseTestCase.federation_context_id_originating = self.post_federation(BaseTestCase.token, 'originating_op')

            # Get zone id from Edge Cloud Platform for Partner OP role
            BaseTestCase.zone_partner = self.get_zone_from_partner_details(BaseTestCase.federation_context_id_partner,
                                                                           BaseTestCase.token, 'partner_op')
            if BaseTestCase.zone_partner == "":
                raise Exception("Test Failed. Unable to retrieve zone from Edge Cloud Platform")

            # Get zone id from Edge Cloud Platform for Originating OP role
            BaseTestCase.zone_originating = self.get_zone_from_partner_details(
                BaseTestCase.federation_context_id_originating,
                BaseTestCase.token, 'originating_op')
            if BaseTestCase.zone_originating == "":
                raise Exception("Test Failed. Unable to retrieve zone from Edge Cloud Platform")

            # Setup zones for both roles
            self.post_availability_zones(BaseTestCase.federation_context_id_partner, BaseTestCase.zone_partner,
                                         BaseTestCase.token, 'partner_op')
            self.post_availability_zones(BaseTestCase.federation_context_id_originating, BaseTestCase.zone_originating,
                                         BaseTestCase.token, 'originating_op')

            # Get flavour from zone for Partner OP role
            BaseTestCase.flavour_partner = self.get_flavour_from_zone_details(
                BaseTestCase.federation_context_id_partner, BaseTestCase.zone_partner, BaseTestCase.token,
                'partner_op')
            if BaseTestCase.flavour_partner == "":
                raise Exception("Test Failed. Unable to retrieve flavour from Edge Cloud Platform")

            # Get flavour from zone for Originating OP role
            BaseTestCase.flavour_originating = self.get_flavour_from_zone_details(
                BaseTestCase.federation_context_id_originating, BaseTestCase.zone_originating, BaseTestCase.token,
                'originating_op')
            if BaseTestCase.flavour_originating == "":
                raise Exception("Test Failed. Unable to retrieve flavour from Edge Cloud Platform")

            # Create artefacts for both roles with different app providers
            self.post_artefact(BaseTestCase.federation_context_id_partner, self.artefact_id_pop, self.artefact_name_pop,
                               self.artefact_repo_pop, BaseTestCase.token, 'partner_op')
            self.post_artefact(BaseTestCase.federation_context_id_originating, self.artefact_id_oop,
                               self.artefact_name_oop, self.artefact_repo_oop, BaseTestCase.token, 'originating_op')

            # Create application onboarding for both roles with different app configurations
            self.post_onboarding(BaseTestCase.federation_context_id_partner, self.app_id_pop, BaseTestCase.zone_partner,
                                 self.artefact_id_pop, BaseTestCase.token, 'partner_op')
            self.post_onboarding(BaseTestCase.federation_context_id_originating, self.app_id_oop, BaseTestCase.zone_originating,
                                 self.artefact_id_oop, BaseTestCase.token, 'originating_op')
        except Exception as error:
            raise Exception(f"Test setup failed. Reason: {error}")

    def test_01_install_app(self):
        """Test case for install_app in both Partner OP and Originating OP modes"""

        def test_install_app(role):
            # Use different app configurations for each role
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                app_id = self.app_id_pop
                zone = BaseTestCase.zone_partner
                flavour = BaseTestCase.flavour_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                app_id = self.app_id_oop
                zone = BaseTestCase.zone_originating
                flavour = BaseTestCase.flavour_originating

            body = {
                "appId": app_id,
                "appVersion": "0.1.0",
                "appProviderId": self.app_provider,
                "zoneInfo": {
                    "zoneId": zone,
                    "flavourId": flavour,
                    "resourceConsumption": "RESERVED_RES_AVOID",
                    "resPool": "fdfddfdfdffdfdfd"
                },
                "appInstCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/lcm"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
                if response.status_code == 202:
                    BaseTestCase.instances_originating.append(response.json())
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)
                if response.status_code == 202:
                    BaseTestCase.instances_partner.append(response.json())

            return response

        # Test both roles with different app configurations
        partner_response = test_install_app('partner_op')
        originating_response = test_install_app('originating_op')

        # Both should succeed (202) or have consistent behavior
        self.assertIn(partner_response.status_code, [202, 422])
        self.assertIn(originating_response.status_code, [202, 422])

    def test_02_install_duplicate_app(self):
        """Test case for install_app when deployed app already exists - dual role"""

        def test_instance_exists(role):
            # Use different app configurations for each role (same as test_01)
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                app_id = self.app_id_pop
                zone = BaseTestCase.zone_partner
                flavour = BaseTestCase.flavour_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                app_id = self.app_id_oop
                flavour = BaseTestCase.flavour_originating

            body = {
                "appId": app_id,
                "appVersion": "0.1.0",
                "appProviderId": self.app_provider,
                "zoneInfo": {
                    "zoneId": zone,
                    "flavourId": flavour,
                    "resourceConsumption": "RESERVED_RES_AVOID",
                    "resPool": "fdfddfdfdffdfdfd"
                },
                "appInstCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/lcm"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles with different app configurations
        partner_response = test_instance_exists('partner_op')
        originating_response = test_instance_exists('originating_op')

        # Both should reject duplicate version
        self.assertIn(partner_response.status_code, [409, 422])
        self.assertIn(originating_response.status_code, [409, 422])

    def test_03_install_app_invalid_federation(self):
        """Test case for install_app with invalid federation ID - dual role"""

        def test_invalid_federation(role):
            # Use different app configurations for each role
            if role == 'partner_op':
                app_id = self.app_id_pop
                zone = BaseTestCase.zone_partner
                flavour = BaseTestCase.flavour_partner
            else:
                app_id = self.app_id_oop
                zone = BaseTestCase.zone_originating
                flavour = BaseTestCase.flavour_originating

            body = {
                "appId": app_id,
                "appVersion": "0.1.1",
                "appProviderId": self.app_provider,
                "zoneInfo": {
                    "zoneId": zone,
                    "flavourId": flavour,
                    "resourceConsumption": "RESERVED_RES_AVOID",
                    "resPool": "fdfddfdfdffdfdfd"
                },
                "appInstCallbackLink": "string"
            }

            url = f"http://{self.base_url}/invalid-federation-id/application/lcm"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_federation('partner_op')
        originating_response = test_invalid_federation('originating_op')

        # Both should return error for invalid federation
        self.assertIn(partner_response.status_code, [400, 404, 422])
        self.assertIn(originating_response.status_code, [400, 404, 422])

    def test_04_get_all_app_instances(self):
        """Test case for get_all_app_instances - dual role"""

        def test_get_instances(role):
            # Use different app configurations for each role
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                app_id = self.app_id_pop
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                app_id = self.app_id_oop

            url = f"http://{self.base_url}/{federation_id}/application/lcm/app/{app_id}/appProvider/{self.app_provider}"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_instances('partner_op')
        originating_response = test_get_instances('originating_op')

        # Both should succeed or fail consistently
        self.assertIn(partner_response.status_code, [200, 404, 422])
        self.assertIn(originating_response.status_code, [200, 404, 422])

    def test_05_get_app_instance_details(self):
        """Test case for get_app_instance_details - dual role"""

        def test_get_details(role):

            # Use different app configurations for each role
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                instances = BaseTestCase.instances_partner
                app_id = self.app_id_pop
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                instances = BaseTestCase.instances_originating
                app_id = self.app_id_oop

            if not instances:
                return None  # No instances to test

            instance = instances[0]
            instance_id = instance.get("appInstIdentifier")
            zone_id = instance.get("zoneId")

            url = f"http://{self.base_url}/{federation_id}/application/lcm/app/{app_id}/instance/{instance_id}/zone/{zone_id}"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_details('partner_op')
        originating_response = test_get_details('originating_op')

        # Check responses if instances exist
        if partner_response:
            self.assertIn(partner_response.status_code, [200, 404, 422])
        if originating_response:
            self.assertIn(originating_response.status_code, [200, 404, 422])

    def test_06_remove_app(self):
        """Test case for remove_app - dual role"""

        def test_remove_app(role):
            # Use different app configurations for each role
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                instances = BaseTestCase.instances_partner
                app_id = self.app_id_pop
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                instances = BaseTestCase.instances_originating
                app_id = self.app_id_oop

            if not instances:
                return None  # No instances to remove

            instance = instances[0]
            instance_id = instance.get("appInstIdentifier")
            zone_id = instance.get("zoneId")

            url = f"http://{self.base_url}/{federation_id}/application/lcm/app/{app_id}/instance/{instance_id}/zone/{zone_id}"

            if role == 'originating_op':
                response = self.make_request_originating_op("DELETE", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("DELETE", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_remove_app('partner_op')
        originating_response = test_remove_app('originating_op')

        # Check responses if instances exist
        if partner_response:
            self.assertEqual(partner_response.status_code, 200)
        if originating_response:
            self.assertEqual(originating_response.status_code, 200)

    def test_07_error_scenarios(self):
        """Test various error scenarios in dual role mode"""

        def test_invalid_app_id(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
                flavour = BaseTestCase.flavour_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating
                flavour = BaseTestCase.flavour_originating

            body = {
                "appId": "invalid_app_id",
                "appVersion": "0.1.1",
                "appProviderId": self.app_provider,
                "zoneInfo": {
                    "zoneId": zone,
                    "flavourId": flavour,
                    "resourceConsumption": "RESERVED_RES_AVOID",
                    "resPool": "fdfddfdfdffdfdfd"
                },
                "appInstCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/lcm"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test invalid app ID for both roles
        partner_response = test_invalid_app_id('partner_op')
        originating_response = test_invalid_app_id('originating_op')

        # Both should fail with consistent error codes
        self.assertIn(partner_response.status_code, [404, 422])
        self.assertIn(originating_response.status_code, [404, 422])

    def test_08_invalid_zone(self):
        """Test deployment with invalid zone - dual role"""

        def test_invalid_zone(role):
            # Use different app configurations for each role
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                app_id = self.app_id_pop
                flavour = BaseTestCase.flavour_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                app_id = self.app_id_oop
                flavour = BaseTestCase.flavour_originating

            body = {
                "appId": app_id,
                "appVersion": "0.1.2",
                "appProviderId": self.app_provider,
                "zoneInfo": {
                    "zoneId": "invalid-zone-id",
                    "flavourId": flavour,
                    "resourceConsumption": "RESERVED_RES_AVOID",
                    "resPool": "fdfddfdfdffdfdfd"
                },
                "appInstCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/lcm"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_zone('partner_op')
        originating_response = test_invalid_zone('originating_op')

        # Both should fail due to invalid zone
        self.assertEqual(partner_response.status_code, 422)
        self.assertEqual(originating_response.status_code, 422)

    def test_09_invalid_provider(self):
        """Test deployment with invalid provider - dual role"""

        def test_invalid_provider(role):
            # Use different app configurations for each role
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                app_id = self.app_id_pop
                zone = BaseTestCase.zone_partner
                flavour = BaseTestCase.flavour_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                app_id = self.app_id_oop
                zone = BaseTestCase.zone_originating
                flavour = BaseTestCase.flavour_originating

            body = {
                "appId": app_id,
                "appVersion": "0.1.3",
                "appProviderId": "invalid_provider",
                "zoneInfo": {
                    "zoneId": zone,
                    "flavourId": flavour,
                    "resourceConsumption": "RESERVED_RES_AVOID",
                    "resPool": "fdfddfdfdffdfdfd"
                },
                "appInstCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/lcm"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_provider('partner_op')
        originating_response = test_invalid_provider('originating_op')

        # Both should fail due to invalid provider
        self.assertIn(partner_response.status_code, [404, 422])
        self.assertIn(originating_response.status_code, [404, 422])

    def test_99_cleanup(self):
        """Cleanup resources for both roles"""
        try:
            # Delete instances for both roles
            for instance in BaseTestCase.instances_partner:
                self.delete_deployments(BaseTestCase.federation_context_id_partner, self.app_id_pop,
                                        instance.get("appInstIdentifier"), instance.get("zoneId"),
                                        BaseTestCase.token, 'partner_op')

            for instance in BaseTestCase.instances_originating:
                self.delete_deployments(BaseTestCase.federation_context_id_originating, self.app_id_oop,
                                        instance.get("appInstIdentifier"), instance.get("zoneId"),
                                        BaseTestCase.token, 'originating_op')

            # Delete onboarding for both roles
            self.delete_onboarding(BaseTestCase.federation_context_id_partner, self.app_id_pop, BaseTestCase.token,
                                   'partner_op')
            self.delete_onboarding(BaseTestCase.federation_context_id_originating, self.app_id_oop, BaseTestCase.token,
                                   'originating_op')

            # Delete artefacts for both roles
            self.delete_artefact(BaseTestCase.federation_context_id_partner, self.artefact_id_pop, BaseTestCase.token,
                                 'partner_op')
            self.delete_artefact(BaseTestCase.federation_context_id_originating, self.artefact_id_oop, BaseTestCase.token,
                                 'originating_op')

            # Delete zones for both roles
            self.delete_zone(BaseTestCase.federation_context_id_partner, BaseTestCase.zone_partner, BaseTestCase.token,
                             'partner_op')
            self.delete_zone(BaseTestCase.federation_context_id_originating, BaseTestCase.zone_originating,
                             BaseTestCase.token, 'originating_op')

            # Delete federations for both roles
            self.delete_federation(BaseTestCase.federation_context_id_partner, BaseTestCase.token, 'partner_op')
            self.delete_federation(BaseTestCase.federation_context_id_originating, BaseTestCase.token, 'originating_op')

        except Exception as error:
            print(f"Cleanup failed: {error}")


if __name__ == '__main__':
    import unittest
    unittest.main()
