# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

"""Ensure module options do not clash with the names or aliases of other options (e.g. the shared keycloak_argument_spec)."""

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import importlib
import pathlib
from unittest import mock

import pytest

MODULES_DIR = pathlib.Path(__file__).resolve().parents[4] / "plugins" / "modules"
MODULE_NAMES = sorted(p.stem for p in MODULES_DIR.glob("keycloak_*.py"))


class _SpecCaptured(Exception):
    pass


def _capture_argument_spec(module_name):
    module = importlib.import_module(f"ansible_collections.middleware_automation.keycloak.plugins.modules.{module_name}")
    captured = {}
    if not hasattr(module, "AnsibleModule"):
        return None

    def fake_ansible_module(*args, **kwargs):
        captured["spec"] = kwargs.get("argument_spec", args[0] if args else None)
        raise _SpecCaptured()

    with mock.patch.object(module, "AnsibleModule", fake_ansible_module):
        try:
            module.main()
        except _SpecCaptured:
            pass
    return captured.get("spec")


@pytest.mark.parametrize("module_name", MODULE_NAMES)
def test_no_option_name_or_alias_conflicts(module_name):
    spec = _capture_argument_spec(module_name)
    if spec is None:
        pytest.skip("module does not build an AnsibleModule argument_spec in main()")

    owners = {}
    conflicts = []
    for option, definition in spec.items():
        for name in [option] + list(definition.get("aliases") or []):
            if name in owners and owners[name] != option:
                conflicts.append(f"'{name}' is used by both '{owners[name]}' and '{option}'")
            owners.setdefault(name, option)

    assert not conflicts, "; ".join(conflicts)
