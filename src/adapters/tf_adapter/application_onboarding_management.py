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

from models.inline_response2007 import InlineResponse2007  # noqa: E501
from models.mongo_document import OriginatingOperatorPlatform
from models.mongo_document import OriginatingArtefactManagement
from models.mongo_document import OriginatingApplicationOnboardingManagement
from models.mongo_document import OriginatingApplicationOnboardingManagementUpdate
from models.mongo_document import OriginatingZoneInfo
from models.mongo_document import OriginatingApplicationDeploymentManagement
from adapters.error import APIError
from clients import tf_sdk


def delete_app(federation_context_id, app_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Deboards the application from any zones, if any, and deletes the App.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes

    :rtype: None
    """

    # Check if exist Federation Context Id in Operator Platform
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found at Operator Platform")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    # Check if exist Federation Context Id and App Id in Application Onboarding Management
    originating_ao_objects = OriginatingApplicationOnboardingManagement.objects(
        orig_ao_federation_context_id=federation_context_id,
        orig_ao_app_id=app_id)
    if not originating_ao_objects:
        raise APIError(404, "Federation Context and App Id not found at Application Onboarding Management")

    # Check if there are application deployments dependents of the onboarding
    if check_child_onboarding(federation_context_id, app_id):
        raise APIError(409, "Unable to remove application. There are running instances. Remove them and try again ")

    # Delete onboarding at edgecloud_client
    try:
        response = tf_sdk.delete_onboarding(app_id)
        if response.status_code == 200:
            # Delete all the onboarding updates related to onboarding application
            obj_onboarding = originating_ao_objects.get()
            id_onboarding = obj_onboarding.id
            originating_ao_update_objects = OriginatingApplicationOnboardingManagementUpdate.objects()
            for o in originating_ao_update_objects:
                try:
                    if o.federation_context_app_id.pk == id_onboarding:
                        o.delete()
                except Exception as error:
                    print(f"Unable to delete onboarding updates. Error: {error}")

            # Delete Application Onboarding
            originating_ao_objects.delete()
        else:
            raise APIError(500, f"Unable to delete App Onboarding at Edge Cloud Platform. Error {response.status_code} - {response.content}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Unable to delete Application Onboarding at Edge Cloud Platform. Error: {error}")

    return 'App deletion successful', 200


def onboard_application(body, federation_context_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Submits an application details to a partner OP. Based on the details provided,  partner OP shall do bookkeeping, resource validation and other pre-deployment operations.

     # noqa: E501

    :param body: Details about application compute resource requirements, associated artefacts, QoS profile and regions where application shall be made available etc.
    :type body: dict | bytes
    :param federation_context_id:
    :type federation_context_id: dict | bytes

    :rtype: None
    """
    # Check if exist Federation Context Id in Operator Platform
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found at Operator Platform")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    # Check if exist Federation Context Id and App Id in Application Onboarding Management
    originating_ao_objects = OriginatingApplicationOnboardingManagement.objects(
        orig_ao_federation_context_id=federation_context_id,
        orig_ao_app_id=body.app_id)
    if originating_ao_objects:
        raise APIError(409, "Federation Context and App Id already exists at Application Onboarding Management")

    # Check if exist app id in the database. If found app id belongs to another federation
    originating_ao_objects = OriginatingApplicationOnboardingManagement.objects(
        orig_ao_app_id=body.app_id)
    if originating_ao_objects:
        raise APIError(409, "App Id already exists for another Federation at Application Onboarding Management")

    # Check if exist artefact id for this federation context
    if not check_artefact_id(federation_context_id, body):
        raise APIError(404, "Federation Context and Artefact Id not found at Artefact Management")

    # Check if the provider of the body matches with the providers of the artefact in component specs
    if not check_provider_with_artefact_id(federation_context_id, body):
        raise APIError(404, "App provider do not matches with the providers of the artefact in component specs")

    # Check if exist zones for this federation context
    if body.app_deployment_zones:
        if not check_deployment_zones(federation_context_id, body):
            raise APIError(404, "Deployment zones not found for the Federation Context Id or not found at Edge Cloud Platform")

    # Create onboarding at Edge Cloud Platform
    try:
        response = tf_sdk.post_onboarding(body.to_gsma_input())
        if response.status_code == 200:
            # Convert the original model instance to the MongoEngine document
            onboarding_data = fill_application_onboarding_mongo_document(federation_context_id, body)

            # Create a new MongoEngine document and save it to MongoDB
            new_onboarding = OriginatingApplicationOnboardingManagement(**onboarding_data)
            new_onboarding.save()
        else:
            raise APIError(500, f"Unable to save Application Onboarding at Edge Cloud Platform. Error {response.status_code} - {response.content}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Unable to save Application Onboarding at Edge Cloud Platform. Error: {error}")

    return 'Application onboarded request accepted', 202


def update_application(body, federation_context_id, app_id, bearer_token=None, partner_api_root=None):  # noqa: E501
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

    # Check if exist Federation Context Id in Operator Platform
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found at Operator Platform")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    # Check if exist Federation Context Id and App Id in Application Onboarding Management
    originating_ao_objects = OriginatingApplicationOnboardingManagement.objects(
        orig_ao_federation_context_id=federation_context_id,
        orig_ao_app_id=app_id)
    if not originating_ao_objects:
        raise APIError(404, "Federation Context and App Id not found at Application Onboarding Management")
    originating_ao_instance = originating_ao_objects[0]

    # Check if exist artefact id for this federation context
    if not check_artefact_id(federation_context_id, body):
        raise APIError(404, "Federation Context and Artefact Id not found at Artefact Management")

    # Check if the provider of the onboarding natches with the providers of the artefact in component specs
    if not check_provider_with_artefact_id(federation_context_id, body, originating_ao_instance.orig_ao_app_provider_id):
        raise APIError(404, "App provider do not matches with the providers of the artefact in component specs")

    # Update onboarding at Edge Cloud Platform
    # Retrieve JSON
    try:
        response = tf_sdk.update_onboarding(app_id, body.to_gsma_input())
        if response.status_code == 200:
            # Update onboarding in FM
            # Convert the original model instance to the MongoEngine document
            onboarding_update_data = fill_update_application_onboarding_mongo_document(body, originating_ao_instance)
            if body.app_upd_qo_s_profile:
                if body.app_upd_qo_s_profile.latency_constraints:
                    originating_ao_instance.update(orig_ao_app_qos_profile_latency_constraints=body.app_upd_qo_s_profile.latency_constraints)
                if body.app_upd_qo_s_profile.bandwidth_required:
                    originating_ao_instance.update(orig_ao_app_qos_profile_bandwidth_required=body.app_upd_qo_s_profile.bandwidth_required)
                if body.app_upd_qo_s_profile.multi_user_clients:
                    originating_ao_instance.update(orig_ao_app_qos_profile_multi_user_clients=body.app_upd_qo_s_profile.multi_user_clients)
                if body.app_upd_qo_s_profile.no_of_users_per_app_inst:
                    originating_ao_instance.update(orig_ao_app_qos_profile_no_of_users_per_app_inst=body.app_upd_qo_s_profile.no_of_users_per_app_inst)
                if body.app_upd_qo_s_profile.app_provisioning:
                    originating_ao_instance.update(orig_ao_app_qos_profile_app_provisioning=body.app_upd_qo_s_profile.app_provisioning)
                if body.app_upd_qo_s_profile.mobility_support:
                    originating_ao_instance.update(orig_ao_app_meta_data_mobility_support=body.app_upd_qo_s_profile.mobility_support)
            originating_ao_instance.update(orig_ao_app_component_specs=onboarding_update_data.get("app_component_specs"))

            # Create a new MongoEngine document and save it to MongoDB
            new_onboarding_update = OriginatingApplicationOnboardingManagementUpdate(**onboarding_update_data)
            new_onboarding_update.save()
        else:
            raise APIError(500, f"Unable to update Application Onboarding. Error: {response.status_code} from Edge Cloud Platform. {response.content}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Unable to update Application Onboarding at Edge Cloud Platform. Error: {error}")

    return 'Application update request accepted', 202


def view_application(federation_context_id, app_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Retrieves application details from partner OP

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param app_id:
    :type app_id: dict | bytes

    :rtype: InlineResponse2007
    """

    # Check if exist Federation Context Id in Operator Platform
    try:
        originating_op_objects = OriginatingOperatorPlatform.objects(id=federation_context_id)
        if not originating_op_objects:
            raise APIError(404, "Federation not found at Operator Platform")
    except ValidationError:
        raise APIError(400, f"Invalid federation context ID format: {federation_context_id}")
    except APIError:
        raise  # Re-raise APIError as-is
    except Exception as error:
        raise APIError(500, f"Error while retrieving federation. Reason: {error}")

    # Check if exist Federation Context Id and App Id in Application Onboarding Management
    originating_ao_objects = OriginatingApplicationOnboardingManagement.objects(
        orig_ao_federation_context_id=federation_context_id,
        orig_ao_app_id=app_id)
    if not originating_ao_objects:
        raise APIError(404, "Federation Context and App Id not found at Application Onboarding Management")

    operator = originating_op_objects.get()
    application = originating_ao_objects.get()

    appMetadata = {"'appName": application.orig_ao_app_meta_data_app_name,
                   "version": application.orig_ao_app_meta_data_version,
                   "appDescription": application.orig_ao_app_meta_data_app_description,
                   "mobilitySupport": application.orig_ao_app_meta_data_mobility_support,
                   "accessToken": application.orig_ao_app_meta_data_access_token,
                   "category": application.orig_ao_app_meta_data_category
                   }

    appQoSProfile = {"latencyConstraints": application.orig_ao_app_qos_profile_latency_constraints,
                     "bandwidthRequired": application.orig_ao_app_qos_profile_bandwidth_required,
                     "multiUserClients": application.orig_ao_app_qos_profile_multi_user_clients,
                     "noOfUsersPerAppInst": application.orig_ao_app_qos_profile_no_of_users_per_app_inst,
                     "appProvisioning": application.orig_ao_app_qos_profile_app_provisioning
                     }

    zones_list = []
    for z in application.orig_ao_app_deployment_zones:
        zone_element = {
            "countryCode": operator.orig_op_country_code,
            "zoneInfo": z
        }
        zones_list.append(zone_element)

    response_data = {
        "appId": application.orig_ao_app_id,
        "appProviderId": application.orig_ao_app_provider_id,
        "appDeploymentZones": zones_list,
        "appMetaData": appMetadata,
        "appQoSProfile": appQoSProfile,
        "appComponentSpecs": json.loads(application.orig_ao_app_component_specs)
    }
    application_response_data = InlineResponse2007.from_dict(response_data)
    return application_response_data


def check_artefact_id(federation_context_id, body):
    exist_artefact = True
    artefact_id = ""

    for acs in body.app_component_specs:
        artefact_id = acs.get("artefactId")
        # Check if exist Federation Context Id and Artefact Id in Artefact Management
        originating_am_objects = OriginatingArtefactManagement.objects(
            orig_am_federation_context_id=federation_context_id,
            orig_am_artefact_id=artefact_id)
        if not originating_am_objects:
            exist_artefact = False
            break

    return exist_artefact


def check_provider_with_artefact_id(federation_context_id, body, app_provider_id=None):
    same_provider = True
    artefact_id = ""

    for acs in body.app_component_specs:
        artefact_id = acs.get("artefactId")

        # Check if exist Federation Context Id and Artefact Id in Artefact Management
        originating_am_objects = OriginatingArtefactManagement.objects(
            orig_am_federation_context_id=federation_context_id,
            orig_am_artefact_id=artefact_id)
        if not originating_am_objects:
            same_provider = False
            break
        artefact = originating_am_objects.get()
        # Check if the provider of the body matches with the provider of the artefact
        if not app_provider_id:
            app_provider_id = body.app_provider_id
        if app_provider_id != artefact.orig_am_app_provider_id:
            same_provider = False
            break

    return same_provider


def check_deployment_zones(federation_context_id, body):
    exist_zone = True

    # Check if exist Federation Context Id in Availability Zones
    originating_zi_objects = OriginatingZoneInfo.objects(orig_zi_federation_context_id=federation_context_id)
    if not originating_zi_objects:
        raise APIError(404, "Availability Zones not found for this Federation Context. "
                           "Please subscribe to some zone before onboarding your app")

    # check Zones of the Federation Context Id
    zones = originating_zi_objects.get()
    for acs in body.app_deployment_zones:
        # Check if exist Federation Context Id and Zone Id in Availability Zones
        if acs not in zones.orig_zi_acceptedAvailabilityZones:
            return False

    # Check if exist deployment zones in Edge Cloud Platform
    for acs in body.app_deployment_zones:
        # Check if exist Zone Id in i2edge
        zone_data = tf_sdk.get_zone_by_zone_id(acs)
        if not zone_data:
            return False

    return exist_zone


def fill_application_onboarding_mongo_document(federation_context_id, body):

    onboarding_data = {
        "orig_ao_federation_context_id": federation_context_id,
        "orig_ao_app_id": body.app_id,
        "orig_ao_app_provider_id": body.app_provider_id,
        "orig_ao_app_deployment_zones": body.app_deployment_zones,
        "orig_ao_app_meta_data_app_name": body.app_meta_data.app_name,
        "orig_ao_app_meta_data_version": body.app_meta_data.version,
        "orig_ao_app_meta_data_app_description": body.app_meta_data.app_description,
        "orig_ao_app_meta_data_mobility_support": body.app_meta_data.mobility_support,
        "orig_ao_app_meta_data_access_token": body.app_meta_data.access_token,
        "orig_ao_app_meta_data_category": body.app_meta_data.category,
        "orig_ao_app_qos_profile_latency_constraints": body.app_qo_s_profile.latency_constraints,
        "orig_ao_app_qos_profile_bandwidth_required": body.app_qo_s_profile.bandwidth_required,
        "orig_ao_app_qos_profile_multi_user_clients": body.app_qo_s_profile.multi_user_clients,
        "orig_ao_app_qos_profile_no_of_users_per_app_inst": body.app_qo_s_profile.no_of_users_per_app_inst,
        "orig_ao_app_qos_profile_app_provisioning": body.app_qo_s_profile.app_provisioning,
        "orig_ao_app_component_specs": json.dumps(body.app_component_specs),
        "orig_ao_app_status_callback_link": body.app_status_callback_link
    }

    return onboarding_data


def fill_update_application_onboarding_mongo_document(body, originating_ao_instance):

    app_update_component_specs_list = []
    for acs in body.app_component_specs:
        data_acs = {
            "artefactId": acs.get("artefactId")
        }
        if acs.get("serviceNameNB"):
            data_acs["serviceNameNB"] = acs.get("serviceNameNB")
        if acs.get("serviceNameEW"):
            data_acs["serviceNameEW"] = acs.get("serviceNameEW")
        if acs.get("componentName"):
            data_acs["componentName"] = acs.get("componentName")
        app_update_component_specs_list.append(data_acs)

    onboarding_update_data = {
        "app_component_specs": json.dumps(app_update_component_specs_list),
        "federation_context_app_id": originating_ao_instance
    }
    if body.app_upd_qo_s_profile:
        if body.app_upd_qo_s_profile.latency_constraints:
            onboarding_update_data["app_qos_profile_latency_constraints"] = body.app_upd_qo_s_profile.latency_constraints
        if body.app_upd_qo_s_profile.bandwidth_required:
            onboarding_update_data["app_qos_profile_bandwidth_required"] = body.app_upd_qo_s_profile.bandwidth_required
        if body.app_upd_qo_s_profile.multi_user_clients:
            onboarding_update_data["app_qos_profile_multi_user_clients"] = body.app_upd_qo_s_profile.multi_user_clients
        if body.app_upd_qo_s_profile.no_of_users_per_app_inst:
            onboarding_update_data["app_qos_profile_no_of_users_per_app_inst"] = body.app_upd_qo_s_profile.no_of_users_per_app_inst
        if body.app_upd_qo_s_profile.app_provisioning:
            onboarding_update_data["app_qos_profile_app_provisioning"] = body.app_upd_qo_s_profile.app_provisioning
        if body.app_upd_qo_s_profile.mobility_support:
            onboarding_update_data["app_qos_profile_mobility_support"] = body.app_upd_qo_s_profile.mobility_support

    return onboarding_update_data


def check_child_onboarding(federation_context_id, app_id):
    found = False

    originating_ad_objects = OriginatingApplicationDeploymentManagement.objects(
        orig_ad_federation_context_id=federation_context_id,
        orig_ad_app_id=app_id
    )
    if originating_ad_objects:
        return True

    return found
