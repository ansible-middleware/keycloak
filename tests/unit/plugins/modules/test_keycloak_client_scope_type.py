# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import absolute_import, division, print_function
__metaclass__ = type

from unittest import mock

import pytest

from ansible_collections.middleware_automation.keycloak.plugins.modules import keycloak_client_scope_type


class ModuleExit(Exception):
    pass


class FakeKeycloakAPI:
    """Keeps the client scope types of one realm in memory."""

    def __init__(self):
        self.default = ["profile", "email"]
        self.optional = ["phone", "address"]

    @staticmethod
    def _scopes(names):
        return [{"id": f"{name}-id", "name": name} for name in names]

    def get_client_scopes(self, realm):
        return self._scopes(["profile", "email", "phone", "address"])

    def get_default_client_scopes(self, realm, client_id):
        return self._scopes(self.default)

    def get_optional_client_scopes(self, realm, client_id):
        return self._scopes(self.optional)

    def add_default_client_scope(self, id, realm, client_id):
        self.default.append(id[:-len("-id")])

    def add_optional_client_scope(self, id, realm, client_id):
        self.optional.append(id[:-len("-id")])

    def delete_default_client_scope(self, id, realm, client_id):
        self.default.remove(id[:-len("-id")])

    def delete_optional_client_scope(self, id, realm, client_id):
        self.optional.remove(id[:-len("-id")])


def run_module(**scopes):
    params = {"realm": "test", "client_id": None, "default_client_scopes": None, "optional_client_scopes": None}
    params.update(scopes)
    module = mock.Mock(params=params, check_mode=False, _diff=False)
    module.exit_json.side_effect = ModuleExit
    module.fail_json.side_effect = AssertionError
    kc = FakeKeycloakAPI()

    with mock.patch.object(
        keycloak_client_scope_type, "keycloak_client_scope_type_module", return_value=module
    ), mock.patch.object(keycloak_client_scope_type, "get_token"), mock.patch.object(
        keycloak_client_scope_type, "KeycloakAPI", return_value=kc
    ), pytest.raises(ModuleExit):
        keycloak_client_scope_type.main()

    return module.exit_json.call_args[1]["changed"], sorted(kc.default), sorted(kc.optional)


@pytest.mark.parametrize(
    "scopes, expected",
    [
        # The list that is not set stays as it is
        ({"default_client_scopes": ["profile", "email"]}, (False, ["email", "profile"], ["address", "phone"])),
        ({"default_client_scopes": ["profile"]}, (True, ["profile"], ["address", "phone"])),
        ({"optional_client_scopes": ["phone"]}, (True, ["email", "profile"], ["phone"])),
        # A client scope that gets the other type leaves the list that is not set
        ({"default_client_scopes": ["profile", "phone"]}, (True, ["phone", "profile"], ["address"])),
        ({"optional_client_scopes": ["phone", "email"]}, (True, ["profile"], ["email", "phone"])),
        # An empty list still removes everything
        ({"default_client_scopes": ["profile", "email"], "optional_client_scopes": []}, (True, ["email", "profile"], [])),
        (
            {"default_client_scopes": ["phone"], "optional_client_scopes": ["profile"]},
            (True, ["phone"], ["profile"]),
        ),
    ],
)
def test_client_scope_types(scopes, expected):
    assert run_module(**scopes) == expected
