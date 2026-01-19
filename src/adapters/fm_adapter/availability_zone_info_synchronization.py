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
import json
from mongoengine.errors import ValidationError

from adapters.error import APIError
from clients import fed_manager as fm_client
from models.zone_registered_data import ZoneRegisteredData  # noqa: E501
from models.zone_registration_response_data import ZoneRegistrationResponseData  # noqa: E501
from models.mongo_document import OriginatingOperatorPlatformOriginatingOP
from models.mongo_document import OriginatingZoneInfoOriginatingOP


def verify_required_header(partner_api_root):
    if not partner_api_root:
        raise APIError(400, "X-Partner-API-Root header is missing")


def get_zone_data(federation_context_id, zone_id, bearer_token, partner_api_root):  # noqa: E501
    """Retrieves details about the computation and network resources that partner OP has reserved for this zone.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param zone_id:
    :type zone_id: dict | bytes

    :rtype: ZoneRegisteredData
    """

    # Verify partner API root is provided
    verify_required_header(partner_api_root)

    try:
        # Find federation at originating OP
        originating_op_objects = OriginatingOperatorPlatformOriginatingOP.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]

        # Forward request to partner OP
        zone_response_data = fm_client.get_availability_zones(originating_op_instance.partner_federation_id, zone_id,
                                                              bearer_token, partner_api_root)

        # Check if the response contains an error from the partner API
        if "error" in zone_response_data and "status_code" in zone_response_data:
            status_code = zone_response_data["status_code"]
            error_message = zone_response_data["error"]
            raise APIError(status_code, f"Partner API error: {error_message}")
        elif "zoneId" in zone_response_data:
            # Find zone in originating OP
            if find_zone_at_originating_op(federation_context_id, zone_id):
                zone_response_data = ZoneRegisteredData.from_dict(zone_response_data)
                return zone_response_data, 200
            else:
                raise APIError(409, "Zone exists at partner operator but not in originating operator")
        else:
            if find_zone_at_originating_op(federation_context_id, zone_id):
                raise APIError(409, "Zone exists in originating operator but not at partner operator")
            else:
                raise APIError(404, "Zone not found")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID or zone ID format: {federation_context_id}, {zone_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while getting zone data. Reason: {error}")


def zone_subscribe(federation_context_id, body, bearer_token, partner_api_root):  # noqa: E501
    """Originating OP informs partner OP that it is willing to access the specified zones and partner OP shall reserve compute and network resources for these zones.

     # noqa: E501

    :param body:
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: ZoneRegistrationResponseData
    """

    # Verify partner API root is provided
    verify_required_header(partner_api_root)

    try:
        # Find federation at originating OP
        originating_op_objects = OriginatingOperatorPlatformOriginatingOP.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]

        # Forward request to partner OP
        zone_response_data = fm_client.create_availability_zones(originating_op_instance.partner_federation_id,
                                                                 body, bearer_token, partner_api_root)

        # Check if the response contains an error from the partner API
        if "error" in zone_response_data and "status_code" in zone_response_data:
            status_code = zone_response_data["status_code"]
            error_message = zone_response_data["error"]
            raise APIError(status_code, f"Partner API error: {error_message}")
        elif "acceptedZoneResourceInfo" in zone_response_data:
            # Create zone subscription in originating OP
            create_zone_subscription_originating_op(federation_context_id,
                                                    originating_op_instance.partner_federation_id, body)
            zone_response_data = ZoneRegistrationResponseData.from_dict(zone_response_data)
            return zone_response_data, 200
        else:
            raise APIError(422, f"Unexpected response from partner API: {zone_response_data}")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while creating zone subscription. Reason: {error}")


def zone_unsubscribe(federation_context_id, zone_id, bearer_token, partner_api_root):  # noqa: E501
    """Assert usage of a partner OP zone. Originating OP informs partner OP that it will no longer access the specified zone.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param zone_id:
    :type zone_id: dict | bytes

    :rtype: None
    """

    # Verify partner API root is provided
    verify_required_header(partner_api_root)

    try:
        # Find federation at originating OP
        originating_op_objects = OriginatingOperatorPlatformOriginatingOP.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]

        # Find zone subscription at partner
        zone_response_data = fm_client.get_availability_zones(originating_op_instance.partner_federation_id, zone_id,
                                                              bearer_token, partner_api_root)

        # Check if the response contains an error from the partner API
        if "error" in zone_response_data and "status_code" in zone_response_data:
            status_code = zone_response_data["status_code"]
            error_message = zone_response_data["error"]
            raise APIError(status_code, f"Partner API error: {error_message}")
        elif "zoneId" in zone_response_data:
            originating_zi_objects = find_zone_at_originating_op(federation_context_id, zone_id)
            if originating_zi_objects:
                # Delete zone subscription from partner
                response_data = fm_client.delete_availability_zones(originating_op_instance.partner_federation_id,
                                                                    zone_id, bearer_token, partner_api_root)

                # Check if the response contains an error from the partner API
                if "error" in response_data and "status_code" in response_data:
                    status_code = response_data["status_code"]
                    error_message = response_data["error"]
                    raise APIError(status_code, f"Partner API error: {error_message}")
                elif "deregistered" in response_data:
                    # If zone subscription has been removed, remove zone subscription from originating
                    delete_zone_subscription_originating_op(originating_zi_objects)
                    return response_data, 200
                else:
                    raise APIError(422, f"Unexpected response from partner API: {response_data}")
            else:
                raise APIError(409, "Zone subscription exists at partner operator but not in originating operator")
        else:
            if find_zone_at_originating_op(federation_context_id, zone_id):
                raise APIError(409, "Zone subscription exists in originating operator but not at partner operator")
            else:
                raise APIError(404, "Zone subscription not found")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID or zone ID format: {federation_context_id}, {zone_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while deleting zone subscription. Reason: {error}")


def create_zone_subscription_originating_op(federation_id, partner_federation_id, body):
    zone_data = {
        "orig_zi_federation_context_id": federation_id,
        "orig_zi_acceptedAvailabilityZones": body.accepted_availability_zones,
        "partner_federation_id": partner_federation_id
    }

    # Create a new MongoEngine document and save it to MongoDB
    new_zone_subscription = OriginatingZoneInfoOriginatingOP(**zone_data)
    new_zone_subscription.save()


def delete_zone_subscription_originating_op(originating_zi_objects):
    # Delete zone subscription
    originating_zi_objects.delete()


def find_zone_at_originating_op(federation_id, zone_id):
    originating_zi_objects = OriginatingZoneInfoOriginatingOP.objects(
        orig_zi_federation_context_id=federation_id)

    for zone_info in originating_zi_objects:
        if zone_id in zone_info.orig_zi_acceptedAvailabilityZones:
            return zone_info
    return None
