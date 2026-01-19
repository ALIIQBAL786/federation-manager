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
from flask import abort
from adapters.error import APIError
from adapters.injector import resolve_adapter
from models.federation_context_id_artefact_body import FederationContextIdArtefactBody
import connexion
import util


def get_artefact(federation_context_id, artefact_id):  # noqa: E501
    """Retrieves details about an artefact.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param artefact_id:
    :type artefact_id: dict | bytes

    :rtype: InlineResponse2005
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.artefact_management.get_artefact(federation_context_id, artefact_id, bearer_token,
                                                        partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def remove_artefact(federation_context_id, artefact_id):  # noqa: E501
    """Removes an artefact from partner OP.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param artefact_id:
    :type artefact_id: dict | bytes

    :rtype: None
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.artefact_management.remove_artefact(federation_context_id, artefact_id, bearer_token,
                                                           partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def upload_artefact(body, federation_context_id):  # noqa: E501
    """Uploads application artefact on partner OP. Artefact is a zip file containing scripts and/or packaging files like Terraform or Helm which are required to create an instance of an application.

     # noqa: E501

    :param artefact_id:
    :type artefact_id: dict | bytes
    :param app_provider_id:
    :type app_provider_id: dict | bytes
    :param artefact_name:
    :type artefact_name: str
    :param artefact_version_info:
    :type artefact_version_info: str
    :param artefact_description:
    :type artefact_description: str
    :param artefact_virt_type:
    :type artefact_virt_type: str
    :param artefact_file_name:
    :type artefact_file_name: str
    :param artefact_file_format:
    :type artefact_file_format: str
    :param artefact_descriptor_type:
    :type artefact_descriptor_type: str
    :param repo_type:
    :type repo_type: str
    :param artefact_repo_location:
    :type artefact_repo_location: dict | bytes
    :param artefact_file:
    :type artefact_file: strstr
    :param component_spec:
    :type component_spec: list | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: None
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = FederationContextIdArtefactBody.from_dict(connexion.request.get_json())
    except Exception as error:
        raise APIError(422, f"Artefact Validation Error. Message: {error}")

    try:
        adapter = resolve_adapter(headers)
        return adapter.artefact_management.upload_artefact(body, federation_context_id, bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)
