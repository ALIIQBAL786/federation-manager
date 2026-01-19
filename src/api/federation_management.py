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
import connexion
from configparser import ConfigParser
from flask import abort

from adapters.error import APIError
import util

from models.federation_request_data import FederationRequestData  # noqa: E501
from models.federation_context_id_partner_body import FederationContextIdPartnerBody  # noqa: E501
from adapters.injector import resolve_adapter

CONFIG = ConfigParser()
CONFIG.read("conf/config.cfg")
partnerOPFederationId = CONFIG.get("op_data", "partnerOPFederationId")
partnerOPCountryCode = CONFIG.get("op_data", "partnerOPCountryCode")
partnerOPMobileNetworkCode_MCC = CONFIG.get("op_data", "partnerOPMobileNetworkCode_MCC")
partnerOPMobileNetworkCode_MNC = CONFIG.get("op_data", "partnerOPMobileNetworkCode_MNC")
partnerOPFixedNetworkCode = CONFIG.get("op_data", "partnerOPFixedNetworkCode")
platformCaps = CONFIG.get("op_data", "platformCaps")


def create_federation(body):  # noqa: E501
    """Creates one direction federation with partner operator platform.

     # noqa: E501

    :param body:
    :type body: dict | bytes

    :rtype: FederationResponseData
    """
    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = FederationRequestData.from_dict(connexion.request.get_json())  # noqa: E501
    except Exception as error:
        abort(422, f"Federation Validation Error. Message: {error}")
    try:
        adapter = resolve_adapter(headers)
        return adapter.federation_management.create_federation(body, bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def get_federation_details(federation_context_id):  # noqa: E501
    """Retrieves details about the federation context with the partner OP. The response shall provide info about the zones offered by the partner, partner OP network codes, information about edge discovery and LCM service etc.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: InlineResponse2001
    """
    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.federation_management.get_federation_details(federation_context_id, bearer_token,
                                                                    partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def update_federation(federation_context_id, body):  # noqa: E501
    """API used by the Originating OP towards the partner OP, to update the parameters associated to the existing federation

     # noqa: E501

    :param body: Details about changes origination OP wished to apply
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: InlineResponse2001
    """
    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = FederationContextIdPartnerBody.from_dict(body)  # noqa: E501
    except Exception as error:
        raise APIError(422, f"Federation Validation Error. Message: {error}")

    try:
        adapter = resolve_adapter(headers)
        return adapter.federation_management.update_federation(federation_context_id, body, bearer_token,
                                                               partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def delete_federation_details(federation_context_id):  # noqa: E501
    """Remove existing federation with the partner OP

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: None
    """
    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.federation_management.delete_federation_details(federation_context_id, bearer_token,
                                                                       partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def get_federation_context_id():  # noqa: E501
    """Retrieves the existing federationContextId with partner operator platform.

     # noqa: E501

    :rtype: InlineResponse2002
    """
    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.federation_management.get_federation_context_id(bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)
