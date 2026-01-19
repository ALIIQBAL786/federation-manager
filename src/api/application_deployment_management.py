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
from models.application_lcm_body import ApplicationLcmBody  # noqa: E501
import connexion
import util


def get_all_app_instances(federation_context_id, app_id, app_provider_id):  # noqa: E501
    """Retrieves all application instance of partner OP

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes
    :param app_provider_id:
    :type app_provider_id: dict | bytes

    :rtype: List[InlineResponse2009]
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_deployment_management.get_all_app_instances(federation_context_id, app_id,
                                                                               app_provider_id, bearer_token,
                                                                               partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def get_app_instance_details(federation_context_id, app_id, app_instance_id, zone_id):  # noqa: E501
    """Retrieves an application instance details from partner OP.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes
    :param app_instance_id:
    :type app_instance_id: dict | bytes
    :param zone_id:
    :type zone_id: dict | bytes

    :rtype: InlineResponse2008
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_deployment_management.get_app_instance_details(federation_context_id, app_id,
                                                                                  app_instance_id, zone_id,
                                                                                  bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def install_app(federation_context_id, body=None):  # noqa: E501
    """Instantiates an application on a partner OP zone.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param body: Details about application and zones where application instance should be created. It also definea call back URI which the partner OP shall use update home OP about a change in instance status.
    :type body: dict | bytes

    :rtype: InlineResponse202
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = ApplicationLcmBody.from_dict(body)  # noqa: E501
    except Exception as error:
        raise APIError(422, f" Error: {error}")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_deployment_management.install_app(federation_context_id, body, bearer_token,
                                                                     partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def remove_app(federation_context_id, app_id, app_instance_id, zone_id):  # noqa: E501
    """Terminate an application instance on a partner OP zone.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes
    :param app_instance_id:
    :type app_instance_id: dict | bytes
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
        return adapter.application_deployment_management.remove_app(federation_context_id, app_id, app_instance_id,
                                                                    zone_id, bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)
