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
from models.application_onboarding_body import ApplicationOnboardingBody  # noqa: E501
from models.app_app_id_body import AppAppIdBody  # noqa: E501
import connexion
import util


def delete_app(federation_context_id, app_id):  # noqa: E501
    """Deboards the application from any zones, if any, and deletes the App.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes

    :rtype: None
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_onboarding_management.delete_app(federation_context_id, app_id, bearer_token,
                                                                    partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def onboard_application(body, federation_context_id):  # noqa: E501
    """Submits an application details to a partner OP. Based on the details provided,  partner OP shall do bookkeeping, resource validation and other pre-deployment operations.

     # noqa: E501

    :param body: Details about application compute resource requirements, associated artefacts, QoS profile and regions where application shall be made available etc.
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: None
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = ApplicationOnboardingBody.from_dict(connexion.request.get_json())
    except Exception as error:
        abort(422, f"Application Onboarding Validation Error. Message: {error}")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_onboarding_management.onboard_application(body, federation_context_id, bearer_token,
                                                                             partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def update_application(body, federation_context_id, app_id):  # noqa: E501
    """Updates partner OP about changes in application compute resource requirements, QOS Profile, associated descriptor or change in associated components

     # noqa: E501

    :param body: Details about application compute resource requirements, associated artefact and QOS profile that needs to be updated.
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes

    :rtype: None
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        body = AppAppIdBody.from_dict(connexion.request.get_json())
    except Exception as error:
        abort(422, f"Application Update Validation Error. Message: {error}")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_onboarding_management.update_application(body, federation_context_id, app_id,
                                                                            bearer_token, partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)


def view_application(federation_context_id, app_id):  # noqa: E501
    """Retrieves application details from partner OP

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes

    :rtype: InlineResponse2007
    """

    # Extract the token and the headers
    bearer_token = util.get_token_from_request(connexion)
    headers = dict(connexion.request.headers)
    partner_api_root = headers.get("X-Partner-Api-Root")

    try:
        adapter = resolve_adapter(headers)
        return adapter.application_onboarding_management.view_application(federation_context_id, app_id, bearer_token,
                                                                          partner_api_root)
    except APIError as error:
        abort(error.status_code, error.detail_error)
