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
from datetime import date, datetime  # noqa: F401

from typing import List, Dict  # noqa: F401

from models.base_model_ import Model
import util


class VirtImageType(Model):
    """
    allowed enum values
    """
    QCOW2 = "QCOW2"
    DOCKER = "DOCKER"
    OVA = "OVA"

    def __init__(self):  # noqa: E501
        """VirtImageType - a model defined in Swagger

        """
        self.swagger_types = {
        }

        self.attribute_map = {
        }

    @classmethod
    def from_dict(cls, dikt) -> 'VirtImageType':
        """Returns the dict as a model

        :param dikt: A dict.
        :type: dict
        :return: The VirtImageType of this VirtImageType.  # noqa: E501
        :rtype: VirtImageType
        """
        return util.deserialize_model(dikt, cls)
