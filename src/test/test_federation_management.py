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


class TestFederationManagementController(BaseTestCase):
    """FederationManagementController integration test stubs"""

    BaseTestCase.federation_context_id_partner = ""
    BaseTestCase.federation_context_id_originating = ""
    BaseTestCase.token = ""

    def run(self, result=None):
        """ Stop after first error """
        try:
            time.sleep(5)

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

            # Check if there is connection with FM Partner OP. Otherwise stop the test
            try:
                self.get_federation_context(BaseTestCase.token, 'partner_op')
            except Exception:
                self.skipTest("FM Partner OP connection not available")

            # Check if there is connection with FM Originating OP. Otherwise stop the test
            try:
                self.get_federation_context(BaseTestCase.token, 'originating_op')
            except Exception:
                self.skipTest("FM Originating OP connection not available")

            super(TestFederationManagementController, self).run(result)
        except Exception as error:
            raise Exception(f"Test failed. Reason: {error}")

    def test_01_create_federation(self):
        """Test case for create_federation in both Partner OP and Originating OP modes"""

        def test_create_federation(role):
            body = {
                "origOPFederationId": f"test-federation-{role}",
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

            url = f"http://{self.base_url}/partner"

            if role == 'originating-op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            if response.status_code == 200:
                federation_id = response.json().get("federationContextId")
                if role == 'partner-op':
                    BaseTestCase.federation_context_id_partner = federation_id
                else:
                    BaseTestCase.federation_context_id_originating = federation_id

            return response

        # Test both roles
        partner_response = test_create_federation('partner-op')
        originating_response = test_create_federation('originating-op')

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 200)
        self.assertEqual(originating_response.status_code, 200)

        # Verify response contains federation context ID
        partner_data = partner_response.json()
        originating_data = originating_response.json()
        self.assertIn("federationContextId", partner_data)
        self.assertIn("federationContextId", originating_data)

    def test_02_create_federation_invalid_body(self):
        """Test case for creating federation with invalid body - dual role"""

        def test_invalid_body(role):
            # Missing required fields
            body = {
                "invalidField": "invalid_value"
            }

            url = f"http://{self.base_url}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_body('partner_op')
        originating_response = test_invalid_body('originating_op')

        # Both should return validation error
        self.assertIn(partner_response.status_code, [400, 422])
        self.assertIn(originating_response.status_code, [400, 422])

    def test_03_get_federation(self):
        """Test case for get_federation in both Partner OP and Originating OP modes"""

        def test_get_federation(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            if not federation_id:
                return None  # Skip if federation not created

            url = f"http://{self.base_url}/{federation_id}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_federation('partner_op')
        originating_response = test_get_federation('originating_op')

        # Both should succeed with 200 if federation exists
        if partner_response:
            self.assertEqual(partner_response.status_code, 200)

        if originating_response:
            self.assertEqual(originating_response.status_code, 200)

    def test_04_get_nonexistent_federation(self):
        """Test case for getting non-existent federation - dual role"""

        def test_get_nonexistent(role):
            url = f"http://{self.base_url}/626bccb9697a12204fb22ea3/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_nonexistent('partner_op')
        originating_response = test_get_nonexistent('originating_op')

        # Both should return 404 for non-existent federation
        self.assertEqual(partner_response.status_code, 404)
        self.assertEqual(originating_response.status_code, 404)

    def test_05_get_federation_invalid_format(self):
        """Test case for getting federation with invalid ID format - dual role"""

        def test_invalid_format(role):
            url = f"http://{self.base_url}/invalid_format_123/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_format('partner_op')
        originating_response = test_invalid_format('originating_op')

        # Both should return error for invalid format
        self.assertIn(partner_response.status_code, [400, 404, 422])
        self.assertIn(originating_response.status_code, [400, 404, 422])

    def test_06_update_federation(self):
        """Test case for updating federation - dual role"""

        def test_update_federation(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            if not federation_id:
                return None  # Skip if federation not created

            body = {
                "objectType": "MOBILE_NETWORK_CODES",
                "operationType": "ADD_CODES",
                "addMobileNetworkIds": {
                    "mcc": "111",
                    "mncs": [
                        "22"
                    ]
                },
                "removeMobileNetworkIds": {
                    "mcc": "111",
                    "mncs": [
                        "11"
                    ]
                },
                "addFixedNetworkIds": [
                    "string"
                ],
                "removeFixedNetworkIds": [
                    "string"
                ],
                "modificationDate": "2024-03-18T14:47:17.054Z"
            }

            url = f"http://{self.base_url}/{federation_id}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("PATCH", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("PATCH", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_update_federation('partner_op')
        originating_response = test_update_federation('originating_op')

        # Check responses if federations exist
        if partner_response:
            self.assertIn(partner_response.status_code, [200])
        if originating_response:
            self.assertIn(originating_response.status_code, [200])

    def test_07_update_federation_invalid_body(self):
        """Test case for updating federation with invalid body - dual role"""

        def test_update_federation(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            if not federation_id:
                return None  # Skip if federation not created

            body = {
                "objectType": "MOBILE_NETWORK_CODES",
                "operationType": "ADD_CODES",
                "addMobileNetworkIds": {
                    "mcc": "1111",
                    "mncs": [
                        "22"
                    ]
                },
                "removeMobileNetworkIds": {
                    "111": "string",
                    "mncs": [
                        "11"
                    ]
                },
                "addFixedNetworkIds": [
                    "string"
                ],
                "removeFixedNetworkIds": [
                    "string"
                ],
                "modificationDate": "2024-03-18T14:47:17.054Z"
            }

            url = f"http://{self.base_url}/{federation_id}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("PATCH", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("PATCH", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_update_federation('partner_op')
        originating_response = test_update_federation('originating_op')

        # Check responses if federations exist
        if partner_response:
            self.assertIn(partner_response.status_code, [400])
        if originating_response:
            self.assertIn(originating_response.status_code, [400])

    def test_08_update_nonexistent_federation(self):
        """Test case for updating nonexistent federation - dual role"""

        def test_update_federation(role):
            body = {
                "objectType": "MOBILE_NETWORK_CODES",
                "operationType": "ADD_CODES",
                "addMobileNetworkIds": {
                    "mcc": "111",
                    "mncs": [
                        "22"
                    ]
                },
                "removeMobileNetworkIds": {
                    "mcc": "111",
                    "mncs": [
                        "11"
                    ]
                },
                "addFixedNetworkIds": [
                    "string"
                ],
                "removeFixedNetworkIds": [
                    "string"
                ],
                "modificationDate": "2024-03-18T14:47:17.054Z"
            }

            url = f"http://{self.base_url}/{'65b799f576063bc1ac9e6999'}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("PATCH", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("PATCH", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_update_federation('partner_op')
        originating_response = test_update_federation('originating_op')

        # Check responses if federations exist
        if partner_response:
            self.assertIn(partner_response.status_code, [404])
        if originating_response:
            self.assertIn(originating_response.status_code, [404])

    # test update a federation. Conflict with mcc
    def test_09_update_federation_conflicting_body(self):
        """Test case for updating federation with conflicting body - dual role"""

        def test_update_federation(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            if not federation_id:
                return None  # Skip if federation not created

            body = {
                "objectType": "MOBILE_NETWORK_CODES",
                "operationType": "ADD_CODES",
                "addMobileNetworkIds": {
                    "mcc": "222",
                    "mncs": [
                        "22"
                    ]
                },
                "removeMobileNetworkIds": {
                    "mcc": "111",
                    "mncs": [
                        "11"
                    ]
                },
                "addFixedNetworkIds": [
                    "string"
                ],
                "removeFixedNetworkIds": [
                    "string"
                ],
                "modificationDate": "2024-03-18T14:47:17.054Z"
            }

            url = f"http://{self.base_url}/{federation_id}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("PATCH", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("PATCH", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_update_federation('partner_op')
        originating_response = test_update_federation('originating_op')

        # Check responses if federations exist
        if partner_response:
            self.assertIn(partner_response.status_code, [409])
        if originating_response:
            self.assertIn(originating_response.status_code, [409])

    def test_10_delete_federation_invalid_format(self):
        """Test case for deleting federation with invalid ID format - dual role"""

        def test_delete_federation(role):
            url = f"http://{self.base_url}/{3232222232323232}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("DELETE", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("DELETE", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_delete_federation('partner_op')
        originating_response = test_delete_federation('originating_op')

        # Check responses if federations exist
        if partner_response:
            self.assertIn(partner_response.status_code, [422])
        if originating_response:
            self.assertIn(originating_response.status_code, [422])

    def test_11_delete_nonexistent_federation(self):
        """Test case for deleting not existing federation - dual role"""

        def test_delete_federation(role):
            url = f"http://{self.base_url}/{'65b799f576063bc1ac9e6999'}/partner"

            if role == 'originating_op':
                response = self.make_request_originating_op("DELETE", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("DELETE", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_delete_federation('partner_op')
        originating_response = test_delete_federation('originating_op')

        # Check responses if federations exist
        if partner_response:
            self.assertIn(partner_response.status_code, [422])
        if originating_response:
            self.assertIn(originating_response.status_code, [422])

    def test_12_get_federation_context_not_found(self):
        """Test case for getting federation context not found - dual role"""

        def test_federation_context(role):
            url = f"http://{self.base_url}/fed-context-id"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_federation_context('partner_op')
        originating_response = test_federation_context('originating_op')

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 404)
        self.assertEqual(originating_response.status_code, 404)

        # Verify response contains resource information
        partner_data = partner_response.json()
        originating_data = originating_response.json()
        self.assertIsInstance(partner_data, (dict, list))
        self.assertIsInstance(originating_data, (dict, list))

    def test_99_cleanup(self):
        """Cleanup resources for both roles"""
        try:
            # Delete federations for both roles
            if BaseTestCase.federation_context_id_partner:
                self.delete_federation(BaseTestCase.federation_context_id_partner, BaseTestCase.token, 'partner_op')

            if BaseTestCase.federation_context_id_originating:
                self.delete_federation(BaseTestCase.federation_context_id_originating, BaseTestCase.token, 'originating_op')

        except Exception as error:
            print(f"Cleanup failed: {error}")


if __name__ == '__main__':
    import unittest
    unittest.main()
