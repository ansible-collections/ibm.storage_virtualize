# Copyright (C) 2022 IBM CORPORATION
# Author(s): Sanjaikumaar M <sanjaikumaar.m@ibm.com>
#
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

""" unit tests IBM Storage Virtualize Ansible module: ibm_sv_manage_replication_policy """

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type
import unittest
import pytest
import json
from mock import patch
from ansible.module_utils import basic
from ansible.module_utils.common.text.converters import to_bytes
from ansible_collections.ibm.storage_virtualize.plugins.module_utils.ibm_svc_utils import IBMSVCRestApi
from ansible_collections.ibm.storage_virtualize.plugins.modules.ibm_sv_manage_replication_policy import IBMSVReplicationPolicy
import contextlib


@contextlib.contextmanager
def set_module_args(args):
    """
    Context manager that sets module arguments for AnsibleModule
    """
    if '_ansible_remote_tmp' not in args:
        args['_ansible_remote_tmp'] = '/tmp'
    if '_ansible_keep_remote_files' not in args:
        args['_ansible_keep_remote_files'] = False

    try:
        from ansible.module_utils.testing import patch_module_args
        with patch_module_args(args):
            yield
    except ImportError:
        from ansible.module_utils import basic
        serialized_args = to_bytes(json.dumps({'ANSIBLE_MODULE_ARGS': args}))
        with patch.object(basic, '_ANSIBLE_ARGS', serialized_args):
            yield


class AnsibleExitJson(Exception):
    """Exception class to be raised by module.exit_json and caught by the
    test case """
    pass


class AnsibleFailJson(Exception):
    """Exception class to be raised by module.fail_json and caught by the
    test case """
    pass


def exit_json(*args, **kwargs):  # pylint: disable=unused-argument
    """function to patch over exit_json; package return data into an
    exception """
    if 'changed' not in kwargs:
        kwargs['changed'] = False
    raise AnsibleExitJson(kwargs)


def fail_json(*args, **kwargs):
    """function to patch over fail_json; package return data into an
    exception """
    kwargs['failed'] = True
    raise AnsibleFailJson(kwargs)


class TestIBMSVReplicationPolicy(unittest.TestCase):
    """
    Group of related Unit Tests
    """

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def setUp(self, connect):
        self.mock_module_helper = patch.multiple(basic.AnsibleModule,
                                                 exit_json=exit_json,
                                                 fail_json=fail_json)
        self.mock_module_helper.start()
        self.addCleanup(self.mock_module_helper.stop)
        self.restapi = IBMSVCRestApi(self.mock_module_helper, '1.2.3.4',
                                     'domain.ibm.com', 'username', 'password',
                                     False, 'test.log', '')

    def test_module_with_blank_values(self):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': ''
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVReplicationPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    def test_module_without_state_parameter(self):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVReplicationPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_without_mandatory_parameter(self,
                                                svc_authorize_mock,
                                                svc_run_command_mock,
                                                rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            svc_run_command_mock.side_effect = fail_json
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleFailJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_replication_policy(self,
                                       svc_authorize_mock,
                                       svc_run_command_mock,
                                       rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-async-dr',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_replication_policy_idempotency(self,
                                                   svc_authorize_mock,
                                                   svc_run_command_mock,
                                                   svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-async-dr',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'rpoalert': 60,
            'state': 'present'
        }):
            svc_obj_info_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': '2-site-async-dr',
                'location1_system_name': 'cluster_A',
                'location1_iogrp_id': '0',
                'location2_system_name': 'cluster_B',
                'location2_iogrp_id': '0',
                'rpo_alert': '60',
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_ha_replication_policy(self,
                                          svc_authorize_mock,
                                          svc_run_command_mock,
                                          rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-ha',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_update_replication_policy(self,
                                               svc_authorize_mock,
                                               svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'location1system': 'cluster_C',
            'state': 'present'
        }):
            svc_obj_info_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'location1_system_name': 'cluster_A'
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleFailJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_replication_policy(self,
                                       svc_authorize_mock,
                                       svc_run_command_mock,
                                       rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'state': 'absent'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0'
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_replication_policy_idempotency(self,
                                                   svc_authorize_mock,
                                                   rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'state': 'absent'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_replication_policy_validation(self,
                                                  svc_authorize_mock,
                                                  rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-async-dr',
            'location1system': 'cluster_A',
            'location1iogrp': '0',
            'location2system': 'cluster_B',
            'location2iogrp': '0',
            'rpoalert': 60,
            'state': 'absent'
        }):
            rp_exists_mock.return_value = {'id': 0, 'name': 'rp0'}

            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVReplicationPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_async_dr_replication_policy(self,
                                                svc_authorize_mock,
                                                svc_run_command_mock,
                                                rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'async-dr',
            'partition': 'ptn0',
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_async_dr_replication_policy_idempotency(self,
                                                            svc_authorize_mock,
                                                            rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'async-dr',
            'partition': 'ptn0',
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': 'async-dr',
                'partition_name': 'ptn0',
                'rpo_alert': 60
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_sync_dr_replication_policy(self,
                                               svc_authorize_mock,
                                               svc_run_command_mock,
                                               rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'sync-dr',
            'partition': 'ptn0',
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])
            args = svc_run_command_mock.call_args[0]
            self.assertEqual(args[0], 'mkreplicationpolicy')
            self.assertEqual(args[1]['topology'], 'sync-dr')
            self.assertEqual(args[1]['partition'], 'ptn0')

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_sync_dr_replication_policy_idempotency(self,
                                                           svc_authorize_mock,
                                                           rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'sync-dr',
            'partition': 'ptn0',
            'state': 'present'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': 'sync-dr',
                'partition_name': 'ptn0',
                'rpo_alert': 0
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_update_sync_dr_replication_policy(self,
                                                       svc_authorize_mock,
                                                       rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'sync-dr',
            'partition': 'ptn1',
            'state': 'present'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': 'sync-dr',
                'partition_name': 'ptn0',
                'rpo_alert': 0
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleFailJson) as exc:
                rp.apply()
            self.assertIn('modification cannot be done', exc.value.args[0]['msg'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_sync_dr_missing_partition(self, svc_authorize_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'sync-dr',
            'state': 'present'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVReplicationPolicy()
            self.assertIn("'partition' is required", exc.value.args[0]['msg'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_sync_dr_invalid_parameters(self, svc_authorize_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'sync-dr',
            'partition': 'ptn0',
            'rpoalert': 60,
            'location1system': 'cluster_A',
            'state': 'present'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVReplicationPolicy()
            self.assertEqual(exc.value.args[0]['msg'],
                             "For topology 'sync-dr' these parameters are invalid: location1system, rpoalert")

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_missing_parameter(self,
                                       svc_authorize_mock,
                                       rp_exists_mock):
        # Module failed if 'partition' is not specified for 'async_dr' replication policy
        # 'async-dr' topology is mutuly inclusive with 'partition'
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'async-dr',
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}

            with pytest.raises(AnsibleFailJson) as exc:
                rp = IBMSVReplicationPolicy()
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_mutually_exclusive_parameter(self,
                                                  svc_authorize_mock,
                                                  rp_exists_mock):
        '''
        for 'asycn_dr' replication policy, all parameter other than 'partiiton' and 'rpoalert' is mutually exlcusive
        '''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'async-dr',
            'partition': 'ptn0',
            'rpoalert': 60,
            'state': 'present',
            'location1system': 'cluster_A',
            'location1iogrp': '0',
            'location2system': 'cluster_B',
            'location2iogrp': '0'
        }):
            rp_exists_mock.return_value = {}

            with pytest.raises(AnsibleFailJson) as exc:
                rp = IBMSVReplicationPolicy()
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_mutually_exclusive_parameter(self,
                                                  svc_authorize_mock,
                                                  rp_exists_mock):
        '''
        Parameter 'partition' is invalid for topology other than 'async-dr'
        '''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-async-dr',
            'partition': 'ptn0',
            'rpoalert': 60,
            'state': 'present',
            'location1system': 'cluster_A',
            'location1iogrp': '0',
            'location2system': 'cluster_B',
            'location2iogrp': '0'
        }):
            rp_exists_mock.return_value = {}

            with pytest.raises(AnsibleFailJson) as exc:
                rp = IBMSVReplicationPolicy()
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_ha_replication_policy_with_ha_snapshots(self,
                                                            svc_authorize_mock,
                                                            svc_run_command_mock,
                                                            rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-ha',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'state': 'present',
            'ha_snapshots': 'yes'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_ha_replication_policy_with_ha_snapshots_idempotency(self,
                                                                        svc_authorize_mock,
                                                                        rp_exists_mock):

        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-ha',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'state': 'present',
            'ha_snapshots': 'yes'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': '2-site-ha',
                'location1_system_name': 'cluster_A',
                'location1_iogrp_id': '0',
                'location2_system_name': 'cluster_B',
                'location2_iogrp_id': '0',
                'snapshots': 'yes'
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_create_dr_replication_policy_with_ha_snapshots(self,
                                                                    svc_authorize_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-async-dr',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'state': 'present',
            'rpoalert': '60',
            'ha_snapshots': 'yes'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                rp = IBMSVReplicationPolicy()
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_update_ha_snapshots(self,
                                         svc_authorize_mock,
                                         rp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': '2-site-ha',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'state': 'present',
            'ha_snapshots': 'no'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': '2-site-ha',
                'location1_system_name': 'cluster_A',
                'location1_iogrp_id': '0',
                'location2_system_name': 'cluster_B',
                'location2_iogrp_id': '0',
                'snapshots': 'yes'
            }
            with pytest.raises(AnsibleFailJson) as exc:
                rp = IBMSVReplicationPolicy()
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_create_replication_policy_using_UUID_name(self,
                                                               svc_authorize_mock,
                                                               rp_exists_mock):
        '''Test creating a replication policy using UUID for name parameter'''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'E1C92B74-8D5F-4A36-B7E2-91F4C8D2A6B3',
            'topology': '2-site-async-dr',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleFailJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertEqual(exc.value.args[0]['msg'], "Replication policy with specified UUID "
                             "(E1C92B74-8D5F-4A36-B7E2-91F4C8D2A6B3) does not exist and cannot be created.")

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_replication_policy_using_UUID_name_idempotency(self,
                                                                   svc_authorize_mock,
                                                                   svc_obj_info_mock):
        '''Test idempotency when creating a replication policy using UUID for name'''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'A7F3D8C1-5B2E-4F69-9A84-2D7E3C1B5F90',
            'topology': '2-site-async-dr',
            'location1system': 'cluster_A',
            'location1iogrp': 0,
            'location2system': 'cluster_B',
            'location2iogrp': 0,
            'rpoalert': 60,
            'state': 'present'
        }):
            svc_obj_info_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': '2-site-async-dr',
                'location1_system_name': 'cluster_A',
                'location1_iogrp_id': '0',
                'location2_system_name': 'cluster_B',
                'location2_iogrp_id': '0',
                'rpo_alert': '60',
                'uuid': 'A7F3D8C1-5B2E-4F69-9A84-2D7E3C1B5F90'
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_async_dr_replication_policy_using_UUID_partition(self,
                                                                     svc_authorize_mock,
                                                                     svc_run_command_mock,
                                                                     rp_exists_mock):
        '''Test creating an async-dr replication policy using UUID for partition parameter'''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'async-dr',
            'partition': '0D6A7840-1AD2-57D1-9E42-6FA8C31D7B25',
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {}
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])
            args, kwargs = svc_run_command_mock.call_args
            self.assertEqual(args[0], 'mkreplicationpolicy')
            self.assertEqual(args[1]['partition'], '0D6A7840-1AD2-57D1-9E42-6FA8C31D7B25')

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_async_dr_replication_policy_using_UUID_partition_idempotency(self,
                                                                                 svc_authorize_mock,
                                                                                 rp_exists_mock,
                                                                                 svc_obj_info_mock):
        '''Test idempotency when creating async-dr replication policy using UUID for partition'''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'rp0',
            'topology': 'async-dr',
            'partition': '0D6A7840-1AD2-57D1-9E42-6FA8C31D7B25',
            'rpoalert': 60,
            'state': 'present'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'topology': 'async-dr',
                'partition_name': 'ptn0',
                'rpo_alert': 60
            }
            # Mock svc_obj_info to return partition UUID when probe checks partition
            svc_obj_info_mock.return_value = {
                'id': '2',
                'name': 'ptn0',
                'uuid': '0D6A7840-1AD2-57D1-9E42-6FA8C31D7B25'
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_replication_policy.IBMSVReplicationPolicy.is_replication_policy_present')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_replication_policy_using_UUID(self,
                                                  svc_authorize_mock,
                                                  svc_run_command_mock,
                                                  rp_exists_mock):
        '''Test deleting a replication policy using UUID'''
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': '7F9A1C38-5E42-4D7B-A8F1-3C6E92B4D1F7',
            'state': 'absent'
        }):
            rp_exists_mock.return_value = {
                'id': 0,
                'name': 'rp0',
                'uuid': '7F9A1C38-5E42-4D7B-A8F1-3C6E92B4D1F7'
            }
            rp = IBMSVReplicationPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                rp.apply()
            self.assertTrue(exc.value.args[0]['changed'])


if __name__ == '__main__':
    unittest.main()
