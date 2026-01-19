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


class TestAvailabilityZoneInfoSynchronizationController(BaseTestCase):
    """AvailabilityZoneInfoSynchronizationController integration test stubs"""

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

            super(TestAvailabilityZoneInfoSynchronizationController, self).run(result)
        except Exception as error:
            raise Exception(f"Test failed. Reason: {error}")

    def test_00_setup(self):
        """Setup federation contexts for both Partner OP and Originating OP roles"""
        try:
            # Create federation context for Partner OP role
            BaseTestCase.federation_context_id_partner = self.post_federation(BaseTestCase.token, 'partner_op')

            # # Create federation context for Originating OP role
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

        except Exception as error:
            raise Exception(f"Test setup failed. Reason: {error}")

    def test_01_zone_subscribe(self):
        """Test case for zone_subscribe in both Partner OP and Originating OP modes"""

        def test_zone_subscribe(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            body = {
                "acceptedAvailabilityZones": [
                    zone
                ],
                "availZoneNotifLink": f"https://{role}.notification.example.com/zones"
            }

            url = f"http://{self.base_url}/{federation_id}/zones"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_zone_subscribe('partner_op')
        originating_response = test_zone_subscribe('originating_op')

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 200)
        self.assertEqual(originating_response.status_code, 200)

        # Verify response contains zone registration data
        partner_data = partner_response.json()
        originating_data = originating_response.json()
        self.assertIn("acceptedZoneResourceInfo", partner_data)
        self.assertIn("acceptedZoneResourceInfo", originating_data)

    def test_02_zone_subscribe_duplicate(self):
        """Test case for duplicate zone subscription - dual role"""

        def test_duplicate_subscription(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            # Same zone as test_01 - should be already subscribed
            body = {
                "acceptedAvailabilityZones": [
                    zone
                ],
                "availZoneNotifLink": f"https://{role}.duplicate.example.com/zones"
            }

            url = f"http://{self.base_url}/{federation_id}/zones"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_duplicate_subscription('partner_op')
        originating_response = test_duplicate_subscription('originating_op')

        # May succeed (update) or reject duplicate - both are valid behaviors
        self.assertIn(partner_response.status_code, [200, 409, 422])
        self.assertIn(originating_response.status_code, [200, 409, 422])

    def test_03_get_zone_data(self):
        """Test case for get_zone_data in both Partner OP and Originating OP modes"""

        def test_get_zone_data(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            url = f"http://{self.base_url}/{federation_id}/zones/{zone}"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_zone_data('partner_op')
        originating_response = test_get_zone_data('originating_op')

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 200)
        self.assertEqual(originating_response.status_code, 200)

        # Verify response contains zone data
        partner_data = partner_response.json()
        originating_data = originating_response.json()
        self.assertEqual(partner_data.get("zoneId"), BaseTestCase.zone_partner)
        self.assertEqual(originating_data.get("zoneId"), BaseTestCase.zone_originating)

    def test_04_get_zone_data_nonexistent(self):
        """Test case for getting non-existent zone data - dual role"""

        def test_get_nonexistent_zone(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            url = f"http://{self.base_url}/{federation_id}/zones/nonexistent-zone-id"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_nonexistent_zone('partner_op')
        originating_response = test_get_nonexistent_zone('originating_op')

        # Both should return error for non-existent zone
        self.assertIn(partner_response.status_code, [404, 422])
        self.assertIn(originating_response.status_code, [404, 422])

    def test_05_zone_subscribe_invalid_federation(self):
        """Test case for zone subscription with invalid federation ID - dual role"""

        def test_invalid_federation(role):
            if role == 'partner_op':
                zone = BaseTestCase.zone_partner
            else:
                zone = BaseTestCase.zone_originating

            body = {
                "acceptedAvailabilityZones": [zone],
                "availZoneNotifLink": f"https://{role}.invalid.example.com/zones"
            }

            url = f"http://{self.base_url}/invalid-federation-id/zones"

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

    def test_06_zone_subscribe_invalid_zone(self):
        """Test case for zone subscription with invalid zone ID - dual role"""

        def test_invalid_zone(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "acceptedAvailabilityZones": ["invalid-zone-id"],
                "availZoneNotifLink": f"https://{role}.invalid-zone.example.com/zones"
            }

            url = f"http://{self.base_url}/{federation_id}/zones"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_invalid_zone('partner_op')
        originating_response = test_invalid_zone('originating_op')

        # Both should return error for invalid zone
        self.assertIn(partner_response.status_code, [404, 422])
        self.assertIn(originating_response.status_code, [404, 422])

    def test_07_zone_subscribe_empty_zones(self):
        """Test case for zone subscription with empty zones list - dual role"""

        def test_empty_zones(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "acceptedAvailabilityZones": [],  # Empty list
                "availZoneNotifLink": f"https://{role}.empty.example.com/zones"
            }

            url = f"http://{self.base_url}/{federation_id}/zones"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_empty_zones('partner_op')
        originating_response = test_empty_zones('originating_op')

        # May succeed (unsubscribe all) or return validation error
        self.assertIn(partner_response.status_code, [200, 400, 422])
        self.assertIn(originating_response.status_code, [200, 400, 422])

    def test_08_zone_subscribe_invalid_body(self):
        """Test case for zone subscription with invalid body - dual role"""

        def test_invalid_body(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            # Missing required fields
            body = {
                "invalidField": "invalid_value"
            }

            url = f"http://{self.base_url}/{federation_id}/zones"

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

    def test_09_zone_subscribe_multiple_zones(self):
        """Test case for zone subscription with multiple zones - dual role"""

        def test_multiple_zones(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
                zone = BaseTestCase.zone_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating
                zone = BaseTestCase.zone_originating

            # Try to subscribe to multiple zones (may not all be available)
            body = {
                "acceptedAvailabilityZones": [
                    zone,
                    "additional-zone-1",
                    "additional-zone-2"
                ],
                "availZoneNotifLink": f"https://{role}.multiple.example.com/zones"
            }

            url = f"http://{self.base_url}/{federation_id}/zones"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_multiple_zones('partner_op')
        originating_response = test_multiple_zones('originating_op')

        # May succeed (partial subscription) or fail due to invalid zones
        self.assertIn(partner_response.status_code, [200, 404, 422])
        self.assertIn(originating_response.status_code, [200, 404, 422])

    def test_10_get_zone_data_invalid_federation(self):
        """Test case for getting zone data with invalid federation ID - dual role"""

        def test_get_invalid_federation(role):
            if role == 'partner_op':
                zone = BaseTestCase.zone_partner
            else:
                zone = BaseTestCase.zone_originating

            url = f"http://{self.base_url}/invalid-federation-id/zones/{zone}"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_invalid_federation('partner_op')
        originating_response = test_get_invalid_federation('originating_op')

        # Both should return error for invalid federation
        self.assertIn(partner_response.status_code, [400, 404, 422])
        self.assertIn(originating_response.status_code, [400, 404, 422])

    def test_99_cleanup(self):
        """Cleanup resources for both roles"""
        try:
            # Delete zone subscriptions for both roles
            self.delete_zone(BaseTestCase.federation_context_id_partner, BaseTestCase.zone_partner, BaseTestCase.token,
                             'partner_op')
            self.delete_zone(BaseTestCase.federation_context_id_originating, BaseTestCase.zone_orginating,
                             BaseTestCase.token, 'originating_op')

            # Delete federations for both roles
            self.delete_federation(BaseTestCase.federation_context_id_partner, BaseTestCase.token, 'partner_op')
            self.delete_federation(BaseTestCase.federation_context_id_originating, BaseTestCase.token, 'originating_op')

        except Exception as error:
            print(f"Cleanup failed: {error}")


if __name__ == '__main__':
    import unittest
    unittest.main()
