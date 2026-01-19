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
import base64
import json
from mongoengine.errors import ValidationError

from models.inline_response2005 import InlineResponse2005  # noqa: E501
import util
from adapters.error import APIError
from models.mongo_document import OriginatingOperatorPlatform
from models.mongo_document import OriginatingArtefactManagement
from models.mongo_document import OriginatingApplicationOnboardingManagement
from clients import artefact_manager
from clients import tf_sdk
from configparser import ConfigParser

CONFIG = ConfigParser()
CONFIG.read("conf/config.cfg")
ARTEFACT_MANAGER_ENABLED = CONFIG.getboolean("artefact_manager", "enabled")
DST_REGISTRY = CONFIG.get("artefact_manager", "dst_registry")
DST_USERNAME = CONFIG.get("artefact_manager", "dst_username")
DST_PASSWORD = CONFIG.get("artefact_manager", "dst_password")
DST_TOKEN = CONFIG.get("artefact_manager", "dst_token")


def get_artefact(federation_context_id, artefact_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Retrieves details about an artefact.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param artefact_id:
    :type artefact_id: dict | bytes

    :rtype: InlineResponse2005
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

    # Check if exist Federation Context Id and Artefact Id in Artefact Management
    originating_am_objects = OriginatingArtefactManagement.objects(
        orig_am_federation_context_id=federation_context_id,
        orig_am_artefact_id=artefact_id)
    if not originating_am_objects:
        raise APIError(404, "Federation Context and Artefact Id Not Found at Artefact Management")

    artefact = originating_am_objects.get()

    artefactRepoLocation = {'repoURL': artefact.orig_am_artefact_repo_location_repo_url,
                            'userName': artefact.orig_am_artefact_repo_location_user_name,
                            'password': artefact.orig_am_artefact_repo_location_password,
                            'token': artefact.orig_am_artefact_repo_location_token}

    response_data = {
        "artefactId": artefact.orig_am_artefact_id,
        "appProviderId": artefact.orig_am_app_provider_id,
        "artefactName": artefact.orig_am_artefact_name,
        "artefactDescription": artefact.orig_am_artefact_description,
        "artefactVersionInfo": artefact.orig_am_artefact_version_info,
        "artefactVirtType": artefact.orig_am_artefact_virt_type,
        "artefactFileName": artefact.orig_am_artefact_filename,
        "artefactFileFormat": artefact.orig_am_artefact_file_format,
        "artefactDescriptorType": artefact.orig_am_artefact_descriptor_type,
        "repoType": artefact.orig_am_repo_type,
        "artefactRepoLocation": artefactRepoLocation
    }
    artefact_response_data = InlineResponse2005.from_dict(response_data)
    return artefact_response_data


def remove_artefact(federation_context_id, artefact_id, bearer_token=None, partner_api_root=None):  # noqa: E501
    """Removes an artefact from partner OP.

     # noqa: E501

    :param federation_context_id:
    :type federation_context_id: dict | bytes
    :param artefact_id:
    :type artefact_id: dict | bytes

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

    # Check if exist Federation Context Id and Artefact Id in Artefact Management
    originating_am_objects = OriginatingArtefactManagement.objects(
        orig_am_federation_context_id=federation_context_id,
        orig_am_artefact_id=artefact_id)
    if not originating_am_objects:
        raise APIError(404, "Federation Context and Artefact Id Not Found at Artefact Management")
    artefact_instance = originating_am_objects.get()

    # Check if there are onboardings dependents of the artefact by provider
    if check_child_artefact(federation_context_id, artefact_id, artefact_instance):
        raise APIError(409, "Unable to remove Artefact. There are application onboardings dependent. Remove it and try again ")

    try:
        response = tf_sdk.delete_artefact(artefact_id)
        if response.status_code != 200:
            raise APIError(422, f"Unable to delete artefact from Edge Cloud Platform. Response: {response.content}")
    except Exception as error:
        raise APIError(422, f"Unable to delete artefact from Edge Cloud Platform. Error: {error}")

    # Delete artefact from Federation Manager
    originating_am_objects.delete()
    # TODO: delete artefact from AM

    return 'Artefact deletion successful', 200


def upload_artefact(body, federation_context_id, bearer_token=None, partner_api_root=None):  # noqa: E501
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

    # Check if exist Federation Context Id and Artefact Id in Artefact Management
    originating_am_objects = OriginatingArtefactManagement.objects(
        orig_am_federation_context_id=federation_context_id,
        orig_am_artefact_id=body.artefact_id)
    if originating_am_objects:
        raise APIError(409, "Federation Context and Artefact Id already exists at Artefact Management")

    # Check if exist artefact id in the database. If found artefact id belongs to another federation
    originating_am_objects = OriginatingArtefactManagement.objects(
        orig_am_artefact_id=body.artefact_id)
    if originating_am_objects:
        raise APIError(409, "Artefact Id already exists for another Federation at Artefact Management")

    # Provider is mandatory
    if body.app_provider_id == "":
        raise APIError(400, f"appProviderId is empty")

    # Artefact name is mandatory
    if body.artefact_name == "":
        raise APIError(400, f"artefactName is empty")

    # Artefact version info is mandatory
    if body.artefact_version_info == "":
        raise APIError(400, f"artefactVersionInfo is empty")

    # Artefact virtualization type is mandatory
    if body.artefact_virt_type == "":
        raise APIError(400, f"artefactVirtType is empty")

    # Artefact descriptor type is mandatory
    if body.artefact_descriptor_type is None:
        raise APIError(400, f"artefactDescriptorType is empty")

    if body.repo_type == util.RepoType.UPLOAD.value:

        # Check artefact file
        if body.artefact_file == "":
            raise APIError(400, f"artefactFile is empty")

        try:
            decoded_data = base64.b64decode(body.artefact_file)
        except Exception as error:
            raise APIError(422, f"Incorrect Artefact File. Error: {error}")

    if body.repo_type == util.RepoType.PUBLIC.value:
        if body.artefact_repo_location.repo_url == "":
            raise APIError(400, f"You have chosen PUBLICREPO but the repoUrl is empty")
        body.artefact_file = ""

    if body.repo_type == util.RepoType.PRIVATE.value:
        if body.artefact_repo_location.repo_url == "":
            raise APIError(400, f"You have chosen PRIVATEREPO but the repoUrl is empty")
        if (body.artefact_repo_location.user_name == "" and body.artefact_repo_location.password == "" and
                body.artefact_repo_location.token == ""):
            raise APIError(400, f"You have chosen PRIVATEREPO but credentials or token are empty")
        if body.artefact_repo_location.user_name != "" and body.artefact_repo_location.password == "":
            raise APIError(400, f"You have chosen PRIVATEREPO with userName but Password is empty")
        if body.artefact_repo_location.user_name == "" and body.artefact_repo_location.password != "":
            raise APIError(400, f"You have chosen PRIVATEREPO with Password but userName is empty")
        body.artefact_file = ""

    if ARTEFACT_MANAGER_ENABLED:
        # Onboarding artefact to Artefact Manager
        if body.repo_type == util.RepoType.PUBLIC.value or body.repo_type == util.RepoType.PRIVATE.value:
            artefact_manager_adapted_body = create_artefact_manager_adapted_body(body)
            artefact_manager_response = artefact_manager.post_copy_artefact(artefact_manager_adapted_body)

            if artefact_manager_response.status_code != 200:
                raise APIError(422, f"Unable to copy artefact. Response: {artefact_manager_response.content}")

            body.artefact_repo_location.repo_url = DST_REGISTRY
            body.artefact_repo_location.user_name = DST_USERNAME
            body.artefact_repo_location.password = DST_PASSWORD
            body.artefact_repo_location.token = DST_TOKEN
        # TODO: RepoType = UPLOAD

    # Onboarding artefact to Edge Cloud Platform
    try:
        response = tf_sdk.onboarding_artefact(body.to_gsma_input())
        if response.status_code != 200:
            response_data = response.json()
            return response_data, 409
    except Exception as error:
        raise APIError(422, f"Unable to upload artefact to Edge Cloud Platform. Error: {error}")

    # Convert the original model instance to the MongoEngine document
    artefact_data = fill_artefact_mongo_document(federation_context_id, body)

    # Create a new MongoEngine document and save it to MongoDB
    new_artefact = OriginatingArtefactManagement(**artefact_data)
    new_artefact.save()

    return 'Artefact uploaded successfully', 200


def fill_artefact_mongo_document(federation_context_id, body):

    component_spec_list = []
    for c in body.component_spec:

        exposed_interfaces_list = []
        for e in c.exposed_interfaces or []:
            data_ei = {
                "orig_ei_interface_id": e.interface_id,
                "orig_ei_comm_protocol": e.comm_protocol,
                "orig_ei_comm_port": e.comm_port,
                "orig_ei_visibility_type": e.visibility_type,
                "orig_ei_network": e.network,
                "orig_ei_interface_name": e.interface_name
            }
            exposed_interfaces_list.append(data_ei)

        gpu_list = []
        for g in c.compute_resource_profile.gpu or []:
            data_gpu = {
                "orig_g_gpu_vendor_type": g.gpu_vendor_type,
                "orig_g_gpu_mode_name": g.gpu_mode_name,
                "orig_g_gpu_memory": g.gpu_memory,
                "orig_g_num_gpu": g.num_gpu,
            }
            gpu_list.append(data_gpu)

        huge_pages_list = []
        for h in c.compute_resource_profile.hugepages or []:
            data_hp = {
                "orig_h_page_size": h.page_size,
                "orig_h_number": h.number
            }
            huge_pages_list.append(data_hp)

        comp_env_params_list = []
        for cep in c.comp_env_params or []:
            data_comp = {
                "orig_cep_env_var_name": cep.env_var_name,
                "orig_cep_env_value_type": cep.env_value_type,
                "orig_cep_env_var_value": cep.env_var_value,
                "orig_cep_env_var_src": cep.env_var_src
            }
            comp_env_params_list.append(data_comp)

        pv_list = []
        for v in c.persistent_volumes or []:
            data_pv = {
                "orig_pv_volume_size": v.volume_size,
                "orig_pv_volume_mounth_path": v.volume_mount_path,
                "orig_pv_volume_name": v.volume_name,
                "orig_pv_ephemeral_type": v.ephemeral_type,
                "orig_pv_access_mode": v.access_mode,
                "orig_pv_sharing_policy": v.sharing_policy
            }
            pv_list.append(data_pv)

        command_line_params_command = None
        command_line_params_command_args = None
        if c.command_line_params:
            command_line_params_command = c.command_line_params.command
            command_line_params_command_args = c.command_line_params.command_args

        deployment_config_config_type = None
        deployment_config_contents = None
        if c.deployment_config:
            deployment_config_config_type = c.deployment_config.config_type
            deployment_config_contents = c.deployment_config.contents

        data_ce = {
            "orig_ce_component_name": c.component_name,
            "orig_ce_component_spec_images": c.images,
            "orig_ce_component_spec_num_of_instances": c.num_of_instances,
            "orig_ce_component_spec_restart_policy": c.restart_policy,
            "orig_ce_component_spec_command_line_params_command": command_line_params_command,
            "orig_ce_component_spec_command_line_params_command_args": command_line_params_command_args,
            "orig_ce_component_spec_exposed_interfaces": exposed_interfaces_list,
            "orig_ce_component_spec_compute_resource_profile_cpuarchtype": c.compute_resource_profile.cpu_arch_type,
            "orig_ce_component_spec_compute_resource_profile_numcpu": c.compute_resource_profile.num_cpu,
            "orig_ce_component_spec_compute_resource_profile_memory": c.compute_resource_profile.memory,
            "orig_ce_component_spec_compute_resource_profile_diskstorage": c.compute_resource_profile.disk_storage,
            "orig_ce_component_spec_compute_resource_profile_gpu": gpu_list,
            "orig_ce_component_spec_compute_resource_profile_vpu": c.compute_resource_profile.vpu,
            "orig_ce_component_spec_compute_resource_profile_fpga": c.compute_resource_profile.fpga,
            "orig_ce_component_spec_compute_resource_profile_hugepages": huge_pages_list,
            "orig_ce_component_spec_compute_resource_profile_cpuexclusivity": c.compute_resource_profile.cpu_exclusivity,
            "orig_ce_component_spec_comp_env_params": comp_env_params_list,
            "orig_ce_component_spec_deployment_config_config_type": deployment_config_config_type,
            "orig_ce_component_spec_deployment_config_contents": deployment_config_contents,
            "orig_ce_component_spec_persistent_volumes": pv_list
        }
        component_spec_list.append(data_ce)

    artefact_data = {
        "orig_am_federation_context_id": federation_context_id,
        "orig_am_artefact_id": body.artefact_id,
        "orig_am_app_provider_id": body.app_provider_id,
        "orig_am_artefact_name": body.artefact_name,
        "orig_am_artefact_version_info": body.artefact_version_info,
        "orig_am_artefact_description": body.artefact_description,
        "orig_am_artefact_virt_type": body.artefact_virt_type,
        "orig_am_artefact_filename": body.artefact_file_name,
        "orig_am_artefact_file_format": body.artefact_file_format,
        "orig_am_artefact_descriptor_type": body.artefact_descriptor_type,
        "orig_am_repo_type": body.repo_type,
        "orig_am_artefact_repo_location_repo_url": body.artefact_repo_location.repo_url,
        "orig_am_artefact_repo_location_user_name": body.artefact_repo_location.user_name,
        "orig_am_artefact_repo_location_password": body.artefact_repo_location.password,
        "orig_am_artefact_repo_location_token": body.artefact_repo_location.token,
        # Once is uploaded the file to Edge Cloud Platform is not necessary to save the file in the MEF database
        "orig_am_artefact_file": "",
        # "orig_am_artefact_file": body.artefact_file,
        "orig_am_component_spec": json.dumps(component_spec_list)
    }

    return artefact_data


def check_child_artefact(federation_context_id, artefact_id, artefact_instance):
    found = False

    provider_id = artefact_instance.orig_am_app_provider_id

    originating_ao_objects = OriginatingApplicationOnboardingManagement.objects(
        orig_ao_federation_context_id=federation_context_id,
        orig_ao_app_provider_id=provider_id
    )
    if not originating_ao_objects:
        return False

    instances_onboarding = originating_ao_objects.filter()
    for elem in instances_onboarding:
        list_specs = json.loads(elem.orig_ao_app_component_specs)
        for l in list_specs:
            if l.get("artefactId") == artefact_id:
                return True

    return found


def create_artefact_manager_adapted_body(body):
    artefact_repo_location = body.artefact_repo_location
    repo_url = artefact_repo_location.repo_url
    user_name = artefact_repo_location.user_name or None
    password = artefact_repo_location.password or None
    return {"src_registry_url": repo_url,
            "src_artefact_name": body.artefact_name,
            "src_artefact_tag": body.artefact_version_info,
            "src_registry_username": user_name,
            "src_registry_password": password,
            "dst_registry_url": DST_REGISTRY,
            "dst_artefact_name": body.artefact_name,
            "dst_artefact_tag": body.artefact_version_info,
            "dst_registry_username": DST_USERNAME,
            "dst_registry_password": DST_PASSWORD}
