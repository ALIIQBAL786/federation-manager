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
from configparser import ConfigParser
from mongoengine.errors import ValidationError

from models.federation_context_id import FederationContextId  # noqa: E501
from models.federation_response_data import FederationResponseData  # noqa: E501
from models.inline_response2001 import InlineResponse2001  # noqa: E501
from models.mongo_document import OriginatingOperatorPlatform
from models.mongo_document import OriginatingOperatorPlatformUpdate
from models.mongo_document import OriginatingZoneInfo
from models.mongo_document import OriginatingArtefactManagement
from adapters.error import APIError
from clients import tf_sdk

CONFIG = ConfigParser()
CONFIG.read("conf/config.cfg")
partnerOPFederationId = CONFIG.get("op_data", "partnerOPFederationId")
partnerOPCountryCode = CONFIG.get("op_data", "partnerOPCountryCode")
partnerOPMobileNetworkCode_MCC = CONFIG.get("op_data", "partnerOPMobileNetworkCode_MCC")
partnerOPMobileNetworkCode_MNC = CONFIG.get("op_data", "partnerOPMobileNetworkCode_MNC")
partnerOPFixedNetworkCode = CONFIG.get("op_data", "partnerOPFixedNetworkCode")
partnerOPPlatformCaps = CONFIG.get("op_data", "platformCaps")


def create_federation(body, bearer_token, partner_api_root=None):  # noqa: E501
    """Creates one direction federation with partner operator platform.

     # noqa: E501

    :param body:
    :type body: dict | bytes

    :rtype: FederationResponseData
    """

    # Verifies this is a new federation request
    all_originating_ops = OriginatingOperatorPlatform.objects()
    for originating_op in all_originating_ops:
        if originating_op.partner_bearer_token == bearer_token:
            raise APIError(409, "Federation already exists")

    # Convert the original model instance to the MongoEngine document
    mcc = None
    mncs = None
    token_url = None
    client_id = None
    client_secret = None
    if body.orig_op_mobile_network_codes:
        mcc = body.orig_op_mobile_network_codes.mcc or None
        mncs = body.orig_op_mobile_network_codes.mncs or None
    if body.partner_callback_credentials:
        token_url = body.partner_callback_credentials.token_url or None
        client_id = body.partner_callback_credentials.client_id or None
        client_secret = body.partner_callback_credentials.client_secret or None
    federation_data = {
        "orig_op_federation_id": body.orig_op_federation_id,
        "orig_op_country_code": body.orig_op_country_code,
        "orig_op_mobile_network_codes_mcc": mcc,
        "orig_op_mobile_network_codes_mncs": mncs,
        "orig_op_fixed_network_codes": body.orig_op_fixed_network_codes,
        "initial_date": body.initial_date,
        "partner_status_link": body.partner_status_link,
        "partner_callback_credentials_token_url": token_url,
        "partner_callback_credentials_client_id": client_id,
        "partner_callback_credentials_client_secret": client_secret,
        "partner_bearer_token": bearer_token
    }

    # Retrieve zone list from Edge Cloud Platform
    try:
        zones_list = prepare_offered_availability_zones()
    except Exception:
        raise APIError(422, "Unable to get zones list from Edge Cloud Platform")

    # Create a new MongoEngine document and save it to MongoDB
    new_federation = OriginatingOperatorPlatform(**federation_data)
    new_federation.save()

    response_data = {
        "federationContextId": str(new_federation.id),
        "partnerOPFederationId": partnerOPFederationId,
        "partnerOPCountryCode": partnerOPCountryCode,
        "partnerOPMobileNetworkCodes": {
            "mcc": partnerOPMobileNetworkCode_MCC,
            "mncs": [
                partnerOPMobileNetworkCode_MNC
            ]
        },
        "partnerOPFixedNetworkCodes": [
            partnerOPFixedNetworkCode
        ],
        "platformCaps": [
            partnerOPPlatformCaps
        ],
        "edgeDiscoveryServiceEndPoint": {},
        "lcmServiceEndPoint": {},
        "offeredAvailabilityZones": zones_list
    }
    federation_response_data = FederationResponseData.from_dict(response_data)
    return federation_response_data, 200


def get_federation_details(federation_context_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Retrieves details about the federation context with the partner OP. The response shall provide info about the zones offered by the partner, partner OP network codes, information about edge discovery and LCM service etc.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: InlineResponse2001
    """

    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    # Retrieve zone list from Edge Cloud Platform
    try:
        zones_list = prepare_offered_availability_zones()
    except:
        raise APIError(422, "Unable to get zones list from Edge Cloud Platform")

    response_data = {
        "edgeDiscoveryServiceEndPoint": {},
        "lcmServiceEndPoint": {},
        "allowedMobileNetworkIds": {
            "mcc": originating_op_instance.orig_op_mobile_network_codes_mcc,
            "mncs": originating_op_instance.orig_op_mobile_network_codes_mncs
        },
        "allowedFixedNetworkIds": originating_op_instance.orig_op_fixed_network_codes,
        "offeredAvailabilityZones": zones_list
    }
    federation_response_data = InlineResponse2001.from_dict(response_data)
    return federation_response_data


def update_federation(federation_context_id, body, bearer_token=None, partner_api_root=None):  # noqa: E501
    """API used by the Originating OP towards the partner OP, to update the parameters associated to the existing federation

     # noqa: E501

    :param body: Details about changes origination OP wished to apply
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: InlineResponse2001
    """
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    partner_update_data = {
        "object_type": body.object_type,
        "operation_type": body.operation_type,
        "modification_date": body.modification_date,
        "federation_context_id": originating_op_instance
    }

    if body.object_type == "MOBILE_NETWORK_CODES":
        mncs = originating_op_instance.orig_op_mobile_network_codes_mncs
        if body.operation_type == "ADD_CODES":
            # addMobileNetworkIds is required
            if not body.add_mobile_network_ids:
                raise APIError(400, f"addMobileNetworkIds is empty")
            if not body.add_mobile_network_ids.mcc:
                raise APIError(400, f"mcc in addMobileNetworkIds is empty")
            if not body.add_mobile_network_ids.mncs:
                raise APIError(400, f"mncs in addMobileNetworkIds is empty")
            if body.add_mobile_network_ids.mcc != originating_op_instance.orig_op_mobile_network_codes_mcc:
                raise APIError(409, "MCC does not match with the one registered")
            partner_update_data["add_mobile_network_ids_mcc"] = body.add_mobile_network_ids.mcc
            partner_update_data["add_mobile_network_ids_mncs"] = body.add_mobile_network_ids.mncs
            mncs.extend(body.add_mobile_network_ids.mncs)
            originating_op_instance.update(set__orig_op_mobile_network_codes_mncs=mncs)
        elif body.operation_type == "REMOVE_CODES":
            # removeMobileNetworkIds is required
            if not body.remove_mobile_network_ids:
                raise APIError(400, f"removeMobileNetworkIds is empty")
            if not body.remove_mobile_network_ids.mcc:
                raise APIError(400, f"mcc in removeMobileNetworkIds is empty")
            if not body.remove_mobile_network_ids.mncs:
                raise APIError(400, f"mncs in removeMobileNetworkIds is empty")
            if body.remove_mobile_network_ids.mcc != originating_op_instance.orig_op_mobile_network_codes_mcc:
                raise APIError(409, "MCC does not match with the one registered")
            partner_update_data["remove_mobile_network_ids_mcc"] = body.remove_mobile_network_ids.mcc
            partner_update_data["remove_mobile_network_ids_mncs"] = body.remove_mobile_network_ids.mncs
            mncs = [code for code in mncs if code not in body.remove_mobile_network_ids.mncs]
            originating_op_instance.update(set__orig_op_mobile_network_codes_mncs=mncs)
        elif body.operation_type == "UPDATE_CODES":
            # addMobileNetworkIds and removeMobileNetworkIds are required
            if not body.add_mobile_network_ids or not body.remove_mobile_network_ids:
                raise APIError(400, f"addMobileNetworkIds or removeMobileNetworkIds are empty")
            partner_update_data["add_mobile_network_ids_mcc"] = body.add_mobile_network_ids.mcc
            partner_update_data["add_mobile_network_ids_mncs"] = body.add_mobile_network_ids.mncs
            partner_update_data["remove_mobile_network_ids_mcc"] = body.remove_mobile_network_ids.mcc
            partner_update_data["remove_mobile_network_ids_mncs"] = body.remove_mobile_network_ids.mncs
            originating_op_instance.update(set__orig_op_mobile_network_codes_mcc=body.add_mobile_network_ids.mcc)
            mncs = body.add_mobile_network_ids.mncs
            if body.remove_mobile_network_ids.mcc == body.add_mobile_network_ids.mcc:
                mncs = [code for code in body.add_mobile_network_ids.mncs if code not in body.remove_mobile_network_ids.mncs]
            originating_op_instance.update(set__orig_op_mobile_network_codes_mncs=mncs)
    elif body.object_type == "FIXED_NETWORK_CODES":
        original_fixed_codes = originating_op_instance.orig_op_fixed_network_codes
        if body.operation_type == "ADD_CODES":
            # addFixedNetworkIds is required
            if not body.add_fixed_network_ids:
                raise APIError(400, f"addFixedNetworkIds is empty")
            partner_update_data["add_fixed_network_ids"] = body.add_fixed_network_ids
            fixed_codes = original_fixed_codes
            fixed_codes.extend(body.add_fixed_network_ids)
            originating_op_instance.update(set__orig_op_fixed_network_codes=fixed_codes)
        if body.operation_type == "REMOVE_CODES":
            # removeFixedNetworkIds is required
            if not body.remove_fixed_network_ids:
                raise APIError(400, f"removeFixedNetworkIds is empty")
            partner_update_data["remove_fixed_network_ids"] = body.remove_fixed_network_ids
            fixed_codes = [code for code in original_fixed_codes if code not in body.remove_fixed_network_ids]
            originating_op_instance.update(set__orig_op_fixed_network_codes=fixed_codes)
        elif body.operation_type == "UPDATE_CODES":
            # addFixedNetworkIds and removeFixedNetworkIds are required
            if not body.add_fixed_network_ids or not body.remove_fixed_network_ids:
                raise APIError(400, f"addFixedNetworkIds or removeFixedNetworkIds are empty")
            partner_update_data["add_fixed_network_ids"] = body.add_fixed_network_ids
            partner_update_data["remove_fixed_network_ids"] = body.remove_fixed_network_ids
            fixed_codes = [code for code in body.add_fixed_network_ids if code not in body.remove_fixed_network_ids]
            originating_op_instance.update(set__orig_op_fixed_network_codes=fixed_codes)

    # Retrieve zone list from Edge Cloud Platform
    try:
        zones_list = prepare_offered_availability_zones()
    except Exception:
        raise APIError(422, "Unable to get zones list from Edge Cloud Platform")

    # Create a new MongoEngine document and save it to MongoDB
    new_partner_update = OriginatingOperatorPlatformUpdate(**partner_update_data)
    new_partner_update.save()

    # Re-fetch the federation instance (this should not fail since we validated it earlier)
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        originating_op_instance = originating_op_objects[0]
    except Exception:
        # This should never happen since we validated the ID earlier
        raise APIError(500, f"Failed to re-fetch federation instance")

    response_data = {
        "edgeDiscoveryServiceEndPoint": {},
        "lcmServiceEndPoint": {},
        "allowedMobileNetworkIds": {
            "mcc": originating_op_instance.orig_op_mobile_network_codes_mcc,
            "mncs": originating_op_instance.orig_op_mobile_network_codes_mncs
        },
        "allowedFixedNetworkIds": originating_op_instance.orig_op_fixed_network_codes,
        "offeredAvailabilityZones": zones_list
    }
    federation_response_data = InlineResponse2001.from_dict(response_data)

    return federation_response_data


def delete_federation_details(federation_context_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Remove existing federation with the partner OP

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: None
    """
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    # Check if there are zones or artefacts dependents of the federation
    if check_child_federation(federation_context_id):
        raise APIError(409, "Unable to remove Federation. There are availability zones dependent. Remove it and try again ")

    # Delete all the federation updates related to federation
    id_federation = originating_op_instance.id
    originating_op_instance_update_objects = OriginatingOperatorPlatformUpdate.objects()
    for o in originating_op_instance_update_objects:
        try:
            if o.federation_context_id.pk == id_federation:
                o.delete()
        except:
            pass

    # Delete Federation
    originating_op_instance.delete()
    return 'Federation removed successfully', 200


def get_federation_context_id(bearer_token, partner_api_root=None):  # noqa: E501
    """Retrieves the existing federationContextId with partner operator platform.

     # noqa: E501

    :rtype: InlineResponse2002
    """

    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(partner_bearer_token=bearer_token)
        if not originating_op_objects:
            raise APIError(404, "Federation not found")
        originating_op_instance = originating_op_objects[0]
        federation_context_id_data = {
            "federationContextId": str(originating_op_instance.id)
        }
        federation_context_id = FederationContextId.from_dict(federation_context_id_data)
        return federation_context_id
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation context ID. Reason: {error}")


def prepare_offered_availability_zones():

    # Dummy zones for bare-metal testing
    offered_zones_array = [
        {
            "zoneId": "zone-1",
            "geographyDetails": "Test Zone 1",
            "geolocation": "40.7128,-74.0060"
        },
        {
            "zoneId": "zone-2",
            "geographyDetails": "Test Zone 2",
            "geolocation": "34.0522,-118.2437"
        }
    ]

    return offered_zones_array

    # offered_zones_array = []
    #
    # # Get the zones list from Edge Cloud Platform
    # zones = tf_sdk.get_list_zones()
    # for zone in zones:
    #     # If the zone value is a dict, is a correct zone, else there is an issue and returns a str
    #     if isinstance(zone, dict):
    #         geolocation = zone.get("geolocation").replace("_", ",")
    #
    #         array_numbers = geolocation.split(",")
    #         numberone = float(array_numbers[0])
    #         numbertwo = float(array_numbers[1])
    #         numberone_4 = f"{numberone:.4f}"
    #         numbertwo_4 = f"{numbertwo:.4f}"
    #
    #         geolocation = f"{numberone_4},{numbertwo_4}"  # 4 decimals
    #
    #         zone_data = {
    #             "zoneId": zone.get("zoneId"),
    #             "geographyDetails": zone.get("geographyDetails"),
    #             "geolocation": geolocation
    #         }
    #         offered_zones_array.append(zone_data)
    #
    # return offered_zones_array


def check_child_federation(federation_context_id):
    found = False

    # Check zones
    originating_az_objects = OriginatingZoneInfo.objects(
        orig_zi_federation_context_id=federation_context_id
    )
    if originating_az_objects:
        return True

    # Check Artefacts
    originating_am_objects = OriginatingArtefactManagement.objects(
        orig_am_federation_context_id=federation_context_id)

    if originating_am_objects:
        return True

    return found
