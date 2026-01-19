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
import util


class TestArtefactManagementController(BaseTestCase):
    """ArtefactManagementController integration test stubs"""

    BaseTestCase.federation_context_id_partner = ""
    BaseTestCase.federation_context_id_originating = ""
    BaseTestCase.token = ""
    BaseTestCase.zone_partner = ""
    BaseTestCase.zone_originating = ""
    BaseTestCase.artefact_public = "3fa85f64-5717-4562-b3fc-2c963f66afa7"
    BaseTestCase.artefact_private = "3fa85f64-5717-4562-b3fc-2c963f66afa8"
    BaseTestCase.artefact_name_private = "orchestrator"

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

            super(TestArtefactManagementController, self).run(result)
        except Exception as error:
            raise Exception(f"Test failed. Reason: {error}")

    def test_00_setup(self):
        """Setup federation contexts for both Partner OP and Originating OP roles"""

        # Check if the artefacts id of this test have been created previously at Edge Cloud Platform and remains there due
        # to a possible issue of the same test
        try:
            tf_sdk.delete_artefact(BaseTestCase.artefact_public)
        except Exception:
            pass

        try:
            tf_sdk.delete_artefact(BaseTestCase.artefact_private)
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

        except Exception as error:
            raise Exception(f"Test setup failed. Reason: {error}")

    def test_01_upload_public_artefact(self):
        """Test case for uploading public artefact - dual role"""

        def test_upload_public(role, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "artefactId": artefact_id,
                "appProviderId": self.app_provider,
                "artefactName": "ollama",
                "artefactVersionInfo": "1.0.0",
                "artefactDescription": "Public artefact for dual role testing",
                "artefactVirtType": "CONTAINER_TYPE",
                "artefactFileName": "public_artefact.tar",
                "artefactFileFormat": "TAR",
                "artefactDescriptorType": "HELM",
                "repoType": util.RepoType.PUBLIC.value,
                "artefactRepoLocation": {
                    "repoURL": "https://otwld.github.io/ollama-helm/",
                    "userName": "",
                    "password": "",
                    "token": ""
                },
                "componentSpec": [
                    {
                        "componentName": f"public_component_{role}",
                        "images": ["nginx:latest"],
                        "numOfInstances": 1,
                        "restartPolicy": "RESTART_POLICY_ALWAYS",
                        "computeResourceProfile": {
                            "cpuArchType": "ISA_X86_64",
                            "numCPU": "1",
                            "memory": 1024,
                            "diskStorage": 10240
                        }
                    }
                ]
            }

            url = f"http://{self.base_url}/{federation_id}/artefact"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_upload_public('partner_op', BaseTestCase.artefact_public)
        originating_response = test_upload_public('originating_op', BaseTestCase.artefact_public)

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 200)
        self.assertEqual(originating_response.status_code, 200)

    def test_02_upload_private_artefact(self):
        """Test case for uploading private artefact - dual role"""

        def test_upload_private(role, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            body = {
                "artefactId": artefact_id,
                "appProviderId": self.app_provider,
                "artefactName": BaseTestCase.artefact_name_private,
                "artefactVersionInfo": "1.0.0",
                "artefactDescription": "string",
                "artefactVirtType": "VM_TYPE",
                "artefactFileFormat": "WINZIP",
                "artefactDescriptorType": "HELM",
                "repoType": util.RepoType.PRIVATE.value,
                "artefactRepoLocation": {
                    "repoURL": "https://gitlab.i2cat.net/api/v4/projects/1458/packages/helm/stable",
                    "userName": "i2edge",
                    "password": "3wZztr7cLvypoCCCdwJt",
                    "token": ""
                },
                "artefactFile": "",
                "componentSpec": [
                    {
                        "componentName": "string",
                        "images": [
                            "3fa85f64-5717-4562-b3fc-2c963f66afa6"
                        ],
                        "numOfInstances": 0,
                        "restartPolicy": "RESTART_POLICY_ALWAYS",
                        "commandLineParams": {
                            "command": [
                                "string"
                            ],
                            "commandArgs": [
                                "string"
                            ]
                        },
                        "exposedInterfaces": [
                            {
                                "interfaceId": "a123456789012345678901234567890b",
                                "commProtocol": "TCP",
                                "commPort": 1,
                                "visibilityType": "VISIBILITY_EXTERNAL",
                                "network": "a123456789012345678901234567890b",
                                "InterfaceName": "abcd"
                            }
                        ],
                        "computeResourceProfile": {
                            "cpuArchType": "ISA_X86_64",
                            "numCPU":  "1",
                            "memory": 0,
                            "diskStorage": 0,
                            "gpu": [
                                {
                                    "gpuVendorType": "GPU_PROVIDER_NVIDIA",
                                    "gpuModeName": "string",
                                    "gpuMemory": 0,
                                    "numGPU": 0
                                }
                            ],
                            "vpu": 0,
                            "fpga": 0,
                            "hugepages": [
                                {
                                    "pageSize": "2MB",
                                    "number": 0
                                }
                            ],
                            "cpuExclusivity": True
                        },
                        "compEnvParams": [
                            {
                                "envVarName": "a123456789012345678901234567890b",
                                "envValueType": "USER_DEFINED",
                                "envVarValue": "a123456789012345678901234567890b",
                                "envVarSrc": "string"
                            }
                        ],
                        "deploymentConfig": {
                            "configType": "DOCKER_COMPOSE",
                            "contents": "string"
                        },
                        "persistentVolumes": [
                            {
                                "volumeSize": "10Gi",
                                "volumeMountPath": "string",
                                "volumeName": "string",
                                "ephemeralType": False,
                                "accessMode": "RW",
                                "sharingPolicy": "EXCLUSIVE"
                            }
                        ]
                    }
                ]
            }

            url = f"http://{self.base_url}/{federation_id}/artefact"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_upload_private('partner_op', BaseTestCase.artefact_private)
        originating_response = test_upload_private('originating_op', BaseTestCase.artefact_private)

        # Both should succeed with 200
        self.assertEqual(partner_response.status_code, 200)
        self.assertEqual(originating_response.status_code, 200)

    def test_03_get_artefact(self):
        """Test case for get_artefact in both Partner OP and Originating OP modes"""

        def test_get_artefact(role, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            url = f"http://{self.base_url}/{federation_id}/artefact/{artefact_id}"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test get artefact for both roles and all artefact types
        artefacts_to_test = [
            BaseTestCase.artefact_public,
            BaseTestCase.artefact_private
        ]

        for artefact_id in artefacts_to_test:
            partner_response = test_get_artefact('partner_op', artefact_id)
            originating_response = test_get_artefact('originating_op', artefact_id)

            # Both should succeed with 200
            self.assertEqual(partner_response.status_code, 200, f"Failed to get artefact {artefact_id} for partner_op")
            self.assertEqual(originating_response.status_code, 200, f"Failed to get artefact {artefact_id} for originating_op")

            # Verify response contains artefact ID
            partner_data = partner_response.json()
            originating_data = originating_response.json()
            self.assertEqual(partner_data.get("artefactId"), artefact_id)
            self.assertEqual(originating_data.get("artefactId"), artefact_id)

    def test_04_upload_duplicate_artefact(self):
        """Test case for uploading duplicate artefact - dual role"""

        def test_duplicate_upload(role, artefact_id):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            # Same artefact ID as already uploaded
            body = {
                "artefactId": artefact_id,
                "appProviderId": self.app_provider,
                "artefactName": "ollama",
                "artefactVersionInfo": "1.0.0",
                "artefactDescription": "Public artefact for dual role testing",
                "artefactVirtType": "CONTAINER_TYPE",
                "artefactFileName": "public_artefact.tar",
                "artefactFileFormat": "TAR",
                "artefactDescriptorType": "HELM",
                "repoType": util.RepoType.PUBLIC.value,
                "artefactRepoLocation": {
                    "repoURL": "https://otwld.github.io/ollama-helm/",
                    "userName": "",
                    "password": "",
                    "token": ""
                },
                "componentSpec": [
                    {
                        "componentName": f"public_component_{role}",
                        "images": ["nginx:latest"],
                        "numOfInstances": 1,
                        "restartPolicy": "RESTART_POLICY_ALWAYS",
                        "computeResourceProfile": {
                            "cpuArchType": "ISA_X86_64",
                            "numCPU": "1",
                            "memory": 1024,
                            "diskStorage": 10240
                        }
                    }
                ]
            }

            url = f"http://{self.base_url}/{federation_id}/artefact"

            if role == 'originating_op':
                response = self.make_request_originating_op("POST", url, body, BaseTestCase.token)
            else:
                response = self.make_request_partner_op("POST", url, body, BaseTestCase.token)

            return response

        # Test duplicate upload for both roles
        partner_response = test_duplicate_upload('partner_op', BaseTestCase.artefact_public)
        originating_response = test_duplicate_upload('originating_op', BaseTestCase.artefact_public)

        # Both should reject duplicate with 409 or 422
        self.assertIn(partner_response.status_code, [409, 422])
        self.assertIn(originating_response.status_code, [409, 422])

    def test_05_upload_artefact_invalid_federation(self):
        """Test case for uploading artefact with invalid federation ID - dual role"""

        def test_invalid_federation(role):

            body = {
                "artefactId": BaseTestCase.artefact_public,
                "appProviderId": self.app_provider,
                "artefactName": "ollama",
                "artefactVersionInfo": "1.0.0",
                "artefactDescription": "Public artefact for dual role testing",
                "artefactVirtType": "CONTAINER_TYPE",
                "artefactFileName": "public_artefact.tar",
                "artefactFileFormat": "TAR",
                "artefactDescriptorType": "HELM",
                "repoType": util.RepoType.PUBLIC.value,
                "artefactRepoLocation": {
                    "repoURL": "https://otwld.github.io/ollama-helm/",
                    "userName": "",
                    "password": "",
                    "token": ""
                },
                "componentSpec": [
                    {
                        "componentName": f"public_component_{role}",
                        "images": ["nginx:latest"],
                        "numOfInstances": 1,
                        "restartPolicy": "RESTART_POLICY_ALWAYS",
                        "computeResourceProfile": {
                            "cpuArchType": "ISA_X86_64",
                            "numCPU": "1",
                            "memory": 1024,
                            "diskStorage": 10240
                        }
                    }
                ]
            }

            url = f"http://{self.base_url}/invalid-federation-id/artefact"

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

    def test_06_get_nonexistent_artefact(self):
        """Test case for getting non-existent artefact - dual role"""

        def test_get_nonexistent(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            url = f"http://{self.base_url}/{federation_id}/artefact/nonexistent_artefact_id"

            if role == 'originating_op':
                response = self.make_request_originating_op("GET", url, token=BaseTestCase.token)
            else:
                response = self.make_request_partner_op("GET", url, token=BaseTestCase.token)

            return response

        # Test both roles
        partner_response = test_get_nonexistent('partner_op')
        originating_response = test_get_nonexistent('originating_op')

        # Both should return 404 for non-existent artefact
        self.assertEqual(partner_response.status_code, 404)
        self.assertEqual(originating_response.status_code, 404)

    def test_07_upload_artefact_invalid_body(self):
        """Test case for uploading artefact with invalid body - dual role"""

        def test_invalid_body(role):
            if role == 'partner_op':
                federation_id = BaseTestCase.federation_context_id_partner
            else:
                federation_id = BaseTestCase.federation_context_id_originating

            # Missing required fields
            body = {
                "invalidField": "invalid_value"
            }

            url = f"http://{self.base_url}/{federation_id}/artefact"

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

    def test_99_cleanup(self):
        """Cleanup resources for both roles"""
        try:
            # Delete artefacts for both roles
            artefacts_to_delete = [
                BaseTestCase.artefact_public,
                BaseTestCase.artefact_private
            ]

            for artefact_id in artefacts_to_delete:
                self.delete_artefact(BaseTestCase.federation_context_id_partner, artefact_id, BaseTestCase.token, 'partner_op')
                self.delete_artefact(BaseTestCase.federation_context_id_originating, artefact_id, BaseTestCase.token, 'originating_op')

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
