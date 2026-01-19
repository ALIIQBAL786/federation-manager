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
from models.zone_registration_request_data import ZoneRegistrationRequestData  # noqa: E501
import connexion
import util


def get_zone_data(federation_context_id, zone_id):  # noqa: E501
    """Retrieves details about the computation and network resources that partner OP has reserved for this zone.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param zone_id:
    :type zone_id: dict | bytes

    :rtype: ZoneRegisteredData
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.availability_zone_info_synchronization.get_zone_data(federation_context_id, zone_id,
                                                                            bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def zone_subscribe(body, federation_context_id):  # noqa: E501
    """Originating OP informs partner OP that it is willing to access the specified zones and partner OP shall reserve compute and network resources for these zones.

     # noqa: E501

    :param body:
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: ZoneRegistrationResponseData
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = ZoneRegistrationRequestData.from_dict(body)  # noqa: E501
    except Exception as error:
        raise APIError(422, f"Zone Validation Error. Message: {error}")

    try:
        adapter = resolve_adapter(headers)
        return adapter.availability_zone_info_synchronization.zone_subscribe(federation_context_id, body,
                                                                             bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def zone_unsubscribe(federation_context_id, zone_id):  # noqa: E501
    """Assert usage of a partner OP zone. Originating OP informs partner OP that it will no longer access the specified zone.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param zone_id:
    :type zone_id: dict | bytes

    :rtype: None
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.availability_zone_info_synchronization.zone_unsubscribe(federation_context_id, zone_id,
                                                                               bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)
