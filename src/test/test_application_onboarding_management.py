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

from test import BaseTestCase
from clients import tf_sdk
import unittest


class TestApplicationOnboardingManagementController(BaseTestCase):
    """ApplicationOnboardingManagementController integration test stubs"""

    BaseTestCase.federation_context_id_partner = ""
    BaseTestCase.federation_context_id_originating = ""
    BaseTestCase.token = ""
    BaseTestCase.zone_partner = ""
    BaseTestCase.zone_originating = ""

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

            super(TestApplicationOnboardingManagementController, self).run(result)
        except Exception as error:
            raise Exception(f"Test failed. Reason: {error}")

    def test_00_setup(self):
        """Setup federation contexts for both Partner OP and Originating OP roles"""
        try:
            # Check if there are artefact and profile created at Edge Cloud Platform and must be deleted because remains there due
            # to a possible issue during the test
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
            BaseTestCase.zone_originating = self.get_zone_from_partner_details(BaseTestCase.federation_context_id_originating,
                                                                               BaseTestCase.token, 'originating_op')
            if BaseTestCase.zone_originating == "":
                raise Exception("Test Failed. Unable to retrieve zone from Edge Cloud Platform")

            # Assign Zones to both federation contexts
            self.post_availability_zones(BaseTestCase.federation_context_id_partner, BaseTestCase.zone_partner,
                                         BaseTestCase.token, 'partner_op')
            self.post_availability_zones(BaseTestCase.federation_context_id_originating, BaseTestCase.zone_originating,
                                         BaseTestCase.token, 'originating_op')

            # Create artefacts for both federation contexts
            self.post_artefact(BaseTestCase.federation_context_id_partner, self.artefact_id_pop, self.artefact_name_pop,
                               self.artefact_repo_pop, BaseTestCase.token, 'partner_op')
            self.post_artefact(BaseTestCase.federation_context_id_originating, self.artefact_id_oop,
                               self.artefact_name_oop, self.artefact_repo_oop, BaseTestCase.token, 'originating_op')

            # Get token from keycloak
            BaseTestCase.token = self.get_access_token()
        except Exception as error:
            raise Exception(f"Test setup failed. Reason: {error}")

    def test_01_post_onboarding(self):
        """Test case for post_onboarding in both Partner OP and Originating OP modes"""

        def test_post_onboarding(role, app_id, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            body = {
                "appId": app_id,
                "appProviderId": self.app_provider,
                "appDeploymentZones": [
                    zone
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

            url = f"http://{self.base_url}/{federation_id}/application/onboarding"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_post_onboarding('partner_op', self.app_id_pop, self.artefact_id_pop)
        originating_response = test_post_onboarding('originating_op', self.app_id_oop, self.artefact_id_oop)

        # Both should succeed with 202 (accepted)
        self.assertEqual(partner_response.status_code, 202)
        self.assertEqual(originating_response.status_code, 202)

    def test_02_post_onboarding_duplicate(self):
        """Test case for post_onboarding with duplicate app ID - dual role"""

        def test_duplicate_onboarding(role, app_id, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            # Same body as test_01 - should conflict
            body = {
                "appId": app_id,
                "appProviderId": self.app_provider,
                "appDeploymentZones": [
                    zone
                ],
                "appMetaData": {
                    "appName": "duplicate_app",
                    "version": "string",
                    "appDescription": "duplicate description",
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
                        "serviceNameNB": "duplicate_service",
                        "serviceNameEW": "duplicate_service_ew",
                        "componentName": "duplicate_component",
                        "artefactId": artefact_id
                    }
                ],
                "appStatusCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/onboarding"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_duplicate_onboarding('partner_op', self.app_id_pop, self.artefact_id_pop)
        originating_response = test_duplicate_onboarding('originating_op', self.app_id_oop, self.artefact_id_oop)

        # Both should reject duplicate with 409 or 422
        self.assertIn(partner_response.status_code, [409, 422])
        self.assertIn(originating_response.status_code, [409, 422])

    def test_03_onboarding_invalid_federation(self):
        """Test case for onboarding with invalid federation ID - dual role"""

        def test_invalid_federation(role, artefact_id):
            if role == 'partner_op':
                zone = BaseTestCase.zone_partner
            else:
                zone = BaseTestCase.zone_originating

            body = {
                "appId": "test_app_invalid",
                "appProviderId": self.app_provider,
                "appDeploymentZones": [zone],
                "appMetaData": {
                    "appName": "test_app_id",
                    "version": "V1",
                    "accessToken": "AAdfre567bngfgrgrrgrrrgredwwBBeeer3e"
                },
                "appQoSProfile": {
                    "latencyConstraints": "NONE"
                },
                "appComponentSpecs": [
                    {
                        "artefactId": artefact_id
                    }
                ],
                "appStatusCallbackLink": "string"
            }

            url = f"http://{self.base_url}/invalid-federation-id/application/onboarding"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_federation('partner_op', self.artefact_id_pop)
        originating_response = test_invalid_federation('originating_op', self.artefact_id_oop)

        # Both should return error for invalid federation
        self.assertIn(partner_response.status_code, [400, 404, 422])
        self.assertIn(originating_response.status_code, [400, 404, 422])

    def test_04_onboarding_invalid_artefact(self):
        """Test case for onboarding with invalid artefact ID - dual role"""

        def test_invalid_artefact(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            body = {
                "appId": "test_app_invalid_artefact",
                "appProviderId": self.app_provider,
                "appDeploymentZones": [zone],
                "appMetaData": {
                    "appName": "invalid_artefact_test",
                    "version": "1.0.0"
                },
                "appComponentSpecs": [{
                    "artefactId": "invalid_artefact_id",
                    "componentName": "test_component"
                }]
            }

            url = f"http://{self.base_url}/{federation_id}/application/onboarding"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_artefact('partner_op')
        originating_response = test_invalid_artefact('originating_op')

        # Both should return error for invalid artefact
        self.assertIn(partner_response.status_code, [400, 404, 422])
        self.assertIn(originating_response.status_code, [400, 404, 422])

    def test_05_onboarding_invalid_zone(self):
        """Test case for onboarding with invalid zone - dual role"""

        def test_invalid_zone(role, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "appId": "test_app_invalid_zone",
                "appProviderId": self.app_provider,
                "appDeploymentZones": ["invalid-zone-id"],
                "appMetaData": {
                    "appName": "invalid_zone_test",
                    "version": "1.0.0",
                    "accessToken": "AAdfre567bngfgrgrrgrrrgredwwBBeeer3e"
                },
                "appQoSProfile": {
                    "latencyConstraints": "NONE"
                },
                "appComponentSpecs": [
                    {
                        "artefactId": artefact_id
                    }
                ],
                "appStatusCallbackLink": "string"
            }

            url = f"http://{self.base_url}/{federation_id}/application/onboarding"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_zone('partner_op', self.artefact_id_pop)
        originating_response = test_invalid_zone('originating_op', self.artefact_id_oop)

        # Both should return error for invalid zone
        self.assertIn(partner_response.status_code, [404, 422])
        self.assertIn(originating_response.status_code, [404, 422])

    def test_06_get_onboarding(self):
        """Test case for get_onboarding in both Partner OP and Originating OP modes"""

        def test_get_onboarding(role):
            if role == 'originating_op':
                federation_id = BaseTestCase.federation_context_id_originating
                url = f"http://{self.base_url}/{federation_id}/application/onboarding/app/{self.app_id_oop}"
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                federation_id = BaseTestCase.federation_context_id_partner
                url = f"http://{self.base_url}/{federation_id}/application/onboarding/app/{self.app_id_pop}"
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_onboarding('partner_op')
        originating_response = test_get_onboarding('originating_op')

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 200)
        self.assertEqual(originating_response.status_code, 200)

        # Verify response content contains app ID
        partner_data = partner_response.json()
        originating_data = originating_response.json()
        self.assertEqual(partner_data.get("appId"), self.app_id_pop)
        self.assertEqual(originating_data.get("appId"), self.app_id_oop)

    def test_07_get_nonexistent_onboarding(self):
        """Test case for getting non-existent onboarding - dual role"""

        def test_get_nonexistent(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            url = f"http://{self.base_url}/{federation_id}/application/onboarding/app/nonexistent_app_id"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_nonexistent('partner_op')
        originating_response = test_get_nonexistent('originating_op')

        # Both should return 404 for non-existent app
        self.assertEqual(partner_response.status_code, 404)
        self.assertEqual(originating_response.status_code, 404)

    def test_08_update_onboarding(self):
        """Test case for update_onboarding in both Partner OP and Originating OP modes"""

        def test_update_onboarding(role, artefact_id, app_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "appUpdQoSProfile": {
                    "latencyConstraints": "LOW",
                    "bandwidthRequired": 100,
                    "mobilitySupport": True,
                    "multiUserClients": "APP_TYPE_MULTI_USER",
                    "noOfUsersPerAppInst": 10,
                    "appProvisioning": True
                },
                "appComponentSpecs": [
                    {
                        "serviceNameNB": "updated_service_nb",
                        "serviceNameEW": "updated_service_ew",
                        "componentName": "updated_component",
                        "artefactId": artefact_id
                    }
                ]
            }

            url = f"http://{self.base_url}/{federation_id}/application/onboarding/app/{app_id}"

            if role == 'originating_op':
                response = self.make_request_originating_op("PATCH", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("PATCH", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_update_onboarding('partner_op', self.artefact_id_pop, self.app_id_pop)
        originating_response = test_update_onboarding('originating_op', self.artefact_id_oop, self.app_id_oop)

        # Both should succeed with 202 (accepted)
        self.assertEqual(partner_response.status_code, 202)
        self.assertEqual(originating_response.status_code, 202)

    def test_09_update_nonexistent_onboarding(self):
        """Test case for updating non-existent onboarding - dual role"""

        def test_update_nonexistent(role, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "appComponentSpecs": [{
                    "serviceNameNB": "updated_service",
                    "artefactId": artefact_id
                }]
            }

            url = f"http://{self.base_url}/{federation_id}/application/onboarding/app/nonexistent_app_id"

            if role == 'originating_op':
                response = self.make_request_originating_op("PATCH", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("PATCH", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_update_nonexistent('partner_op', self.artefact_id_pop)
        originating_response = test_update_nonexistent('originating_op', self.artefact_id_oop)

        # Both should return 404 for non-existent app
        self.assertEqual(partner_response.status_code, 404)
        self.assertEqual(originating_response.status_code, 404)

    def test_99_cleanup(self):
        """Cleanup resources for both roles"""
        try:
            # Delete onboarding for both roles
            self.delete_onboarding(BaseTestCase.federation_context_id_partner, self.app_id_pop, BaseTestCase.token,
                                   'partner_op')
            self.delete_onboarding(BaseTestCase.federation_context_id_originating, self.app_id_oop, BaseTestCase.token,
                                   'originating_op')

            # Delete artefacts for both roles
            self.delete_artefact(BaseTestCase.federation_context_id_partner, self.artefact_id_pop, BaseTestCase.token,
                                 'partner_op')
            self.delete_artefact(BaseTestCase.federation_context_id_originating, self.artefact_id_oop,
                                 BaseTestCase.token, 'originating_op')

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
    unittest.main()
