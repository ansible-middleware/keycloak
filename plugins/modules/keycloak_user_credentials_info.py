#!/usr/bin/python

# Copyright (c) Ansible project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
from __future__ import annotations
__metaclass__ = type

DOCUMENTATION = r"""
module: keycloak_user_credentials_info

short_description: Retrieve the credentials of a Keycloak user using the Keycloak API

version_added: "3.2.0"

description:
  - This module retrieves information about the credentials of a user (for example password, OTP) from a Keycloak realm.
  - Secret values are never returned by Keycloak; only metadata such as type, label and creation date is available.
  - Access to the REST API is performed via OpenID Connect. The user and client used must have the necessary permissions.
  - Authentication can be performed either with username/password or with a token.
  - The names of module options are snake_case versions of the camelCase ones found in the Keycloak API and its documentation
    at U(https://www.keycloak.org/docs-api/latest/rest-api/index.html).

options:
  auth_username:
    aliases: []
  realm:
    type: str
    description:
      - The Keycloak realm in which the user resides.
    default: 'master'
  username:
    type: str
    description:
      - Username of the user whose credentials should be retrieved.
      - Exactly one of O(username) and O(user_id) is required.
  user_id:
    type: str
    description:
      - ID of the user whose credentials should be retrieved.
      - Exactly one of O(username) and O(user_id) is required.

extends_documentation_fragment:
  - middleware_automation.keycloak.keycloak
  - middleware_automation.keycloak.actiongroup_keycloak
  - middleware_automation.keycloak.attributes
  - middleware_automation.keycloak.attributes.info_module

author:
  - Felix Grzelka (@felix-grzelka)
"""

EXAMPLES = r"""
- name: Get the credentials of a user by username
  middleware_automation.keycloak.keycloak_user_credentials_info:
    realm: MyCustomRealm
    username: jdoe
    auth_client_id: admin-cli
    auth_keycloak_url: https://auth.example.com
    auth_realm: master
    auth_username: USERNAME
    auth_password: PASSWORD
  delegate_to: localhost

- name: Get the credentials of a user by ID using a token
  middleware_automation.keycloak.keycloak_user_credentials_info:
    realm: MyCustomRealm
    user_id: 1234-5678-90
    auth_keycloak_url: https://auth.example.com
    token: TOKEN
  delegate_to: localhost
"""

RETURN = r"""
credentials:
  description: List of credentials of the user.
  returned: always
  type: list
  elements: dict
  sample:
    - id: "a1b2c3"
      type: "password"
      userLabel: "My password"
      createdDate: 1700000000000
      credentialData: '{"hashIterations":5,"algorithm":"argon2"}'
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.middleware_automation.keycloak.plugins.module_utils.identity.keycloak.keycloak import (
    KeycloakAPI,
    KeycloakError,
    get_token,
    keycloak_argument_spec,
)


def main():
    argument_spec = keycloak_argument_spec()

    meta_args = dict(
        realm=dict(type="str", default="master"),
        username=dict(type="str"),
        user_id=dict(type="str"),
    )
    argument_spec.update(meta_args)
    # "username" is an alias of auth_username by default and would clash with the username option
    argument_spec["auth_username"]["aliases"] = []

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True,
        required_one_of=(
            [
                ["token", "auth_realm", "auth_username", "auth_password", "auth_client_id", "auth_client_secret"],
                ["username", "user_id"],
            ]
        ),
        mutually_exclusive=[["username", "user_id"]],
        required_together=([["auth_username", "auth_password"]]),
        required_by={"refresh_token": "auth_realm"},
    )

    result = dict(changed=False, msg="", credentials=[])

    try:
        connection_header = get_token(module.params)
    except KeycloakError as e:
        module.fail_json(msg=str(e))

    kc = KeycloakAPI(module, connection_header)

    realm = module.params.get("realm")
    username = module.params.get("username")
    user_id = module.params.get("user_id")

    if user_id is None:
        user = kc.get_user_by_username(username=username, realm=realm)
        if user is None:
            module.fail_json(msg=f"User {username} not found in realm {realm}")
        user_id = user["id"]

    result["credentials"] = kc.get_user_credentials(user_id=user_id, realm=realm)
    module.exit_json(**result)


if __name__ == "__main__":
    main()
