# Copyright (C) 2022 IBM CORPORATION
# Author(s): Shilpi Jain <shilpi1.jain@ibm.com>
#
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

""" unit tests IBM Storage Virtualize Ansible module: ibm_sv_manage_snapshotpolicy """

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type
import unittest
import pytest
import json
from mock import patch
from ansible.module_utils import basic
from ansible.module_utils._text import to_bytes
from ansible_collections.ibm.storage_virtualize.plugins.module_utils.ibm_svc_utils import IBMSVCRestApi
from ansible_collections.ibm.storage_virtualize.plugins.modules.ibm_sv_manage_snapshotpolicy import IBMSVCSnapshotPolicy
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


class TestIBMSVCSnapshotPolicy(unittest.TestCase):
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
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    def test_module_without_state_parameter(self):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '2'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_snapshot_policy(self, svc_authorize_mock,
                                    svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy0',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'present'
        }):
            sp_exists_mock.return_value = {}

            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_snapshotpolicy_idempotency(self, svc_authorize_mock,
                                               svc_run_command_mock, svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy0',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'present'
        }):
            svc_obj_info_mock.return_value = {
                "policy_id": "3",
                "policy_name": "snapshotpolicy0",
                "schedule_id": "1",
                "backup_unit": "day",
                "backup_interval": "1",
                "backup_start_time": "210228180000",
                "retention_days": "10"
            }

            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_rename_snapshot_policy(self, svc_authorize_mock,
                                    svc_run_command_mock, svc_obj_info_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy1',
            'old_name': 'snapshotpolicy0',
            'state': 'present'
        }):
            sp_exists_mock.return_value = {}
            svc_obj_info_mock.return_value = [{"id": "3", "name": "snapshotpolicy0"}]

            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])
            self.assertEqual(exc.value.args[0]['msg'], 'Snapshot policy [snapshotpolicy0] has been successfully renamed to [snapshotpolicy1]')

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_rename_snapshot_policy_with_unsupported_parameters(self, svc_authorize_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy1',
            'old_name': 'snapshotpolicy0',
            'backupinterval': '1',
            'state': 'present'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("Parameters ['backupinterval'] not supported while renaming a snapshot policy", exc.value.args[0]['msg'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_snapshot_policy_failure(self, svc_authorize_mock,
                                            svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy0',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'absent'
        }):
            sp_exists_mock.return_value = {
                "policy_id": "3",
                "policy_name": "snapshotpolicy0",
                "schedule_id": "1",
                "backup_unit": "day",
                "backup_interval": "1",
                "backup_start_time": "210228180000",
                "retention_days": "10"
            }

            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_snapshot_policy(self, svc_authorize_mock,
                                    svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy0',
            'state': 'absent'
        }):
            sp_exists_mock.return_value = {
                "policy_id": "3",
                "policy_name": "snapshotpolicy0",
                "schedule_id": "1",
                "backup_unit": "day",
                "backup_interval": "1",
                "backup_start_time": "210228180000",
                "retention_days": "10"
            }

            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_snapshotpolicy_idempotency(self, svc_authorize_mock,
                                               svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy0',
            'state': 'absent'
        }):
            sp_exists_mock.return_value = {}

            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_suspend_snapshotpolicy_failure(self, svc_authorize_mock,
                                            svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'snapshotpolicy0',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'suspend'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_suspend_snapshotpolicy(self, svc_authorize_mock,
                                    svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'state': 'suspend'
        }):
            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_resume_snapshotpolicy(self, svc_authorize_mock,
                                   svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'state': 'resume'
        }):
            sp = IBMSVCSnapshotPolicy()

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_snapshot_policy_using_UUID_name_idempotency(self, svc_authorize_mock,
                                                                svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': '058C1215-9786-5C3E-AC19-5E73D2F8B640',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'present'
        }):
            svc_obj_info_mock.return_value = [{
                "policy_id": "3",
                "policy_name": "058C1215-9786-5C3E-AC19-5E73D2F8B640",
                "schedule_id": "1",
                "backup_unit": "day",
                "backup_interval": "1",
                "backup_start_time": "210228180000",
                "retention_days": "10"
            }]
            sp = IBMSVCSnapshotPolicy()
            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.modules.'
           'ibm_sv_manage_snapshotpolicy.IBMSVCSnapshotPolicy.policy_exists')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_delete_snapshot_policy_using_UUID_name(self, svc_authorize_mock,
                                                    svc_run_command_mock, sp_exists_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': '058C1215-9786-5C3E-9D17-4E82B6F0A3C5',
            'state': 'absent'
        }):
            sp_exists_mock.return_value = {
                "policy_id": "3",
                "policy_name": "058C1215-9786-5C3E-9D17-4E82B6F0A3C5",
                "schedule_id": "1",
                "backup_unit": "day",
                "backup_interval": "1",
                "backup_start_time": "210228180000",
                "retention_days": "10"
            }
            svc_run_command_mock.return_value = {}
            sp = IBMSVCSnapshotPolicy()
            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])
            # Verify UUID was stripped in the command
            args, kwargs = svc_run_command_mock.call_args
            # svc_run_command(cmd, cmdopts, cmdargs) - cmdargs is passed as keyword argument
            self.assertEqual(kwargs['cmdargs'][0], '058C1215-9786-5C3E-9D17-4E82B6F0A3C5')

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_parameter_validation_1(self, svc_authorize_mock):
        """
        Parameter old_name is invalid with partition draftpartition
        """
        # 1. partition is invalid with old_name
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy1',
            'old_name': 'policy0',
            'partition': 'part0',
            'state': 'present'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("Parameters ['partition'] not supported while renaming a snapshot policy.", exc.value.args[0]['msg'])

        # 2. draftpartition is invalid with old_name
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy1',
            'old_name': 'policy0',
            'draftpartition': 'part0_draft',
            'state': 'present'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("Parameters ['draftpartition'] not supported while renaming a snapshot policy.", exc.value.args[0]['msg'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_parameter_validation_2(self, svc_authorize_mock):
        """
        Parameters partition / draftpartition are invalid when state is suspend/resume
        """
        # state=suspend with partition
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'partition': 'part0',
            'state': 'suspend'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("Parameters [partition] / [draftpartition] are invalid when state is suspend.", exc.value.args[0]['msg'])

        # state=resume with draftpartition
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'draftpartition': 'part0_draft',
            'state': 'resume'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("Parameters [partition] / [draftpartition] are invalid when state is resume.", exc.value.args[0]['msg'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_parameter_validation_3(self, svc_authorize_mock, svc_obj_info_mock):
        """
        Parameter draftpartition requires state=present and an existing policy
        """
        # 1. draftpartition is invalid with state=absent
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'draftpartition': 'part0_draft',
            'state': 'absent'
        }):
            with pytest.raises(AnsibleFailJson) as exc:
                IBMSVCSnapshotPolicy()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("draftpartition should not be passed when state=absent", exc.value.args[0]['msg'])

        # 2. draftpartition requires an existing policy. When creating (policy doesn't exist), it fails.
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'draftpartition': 'part0_draft',
            'state': 'present'
        }):
            def mock_svc_obj_info(cmd, cmdopts=None, cmdargs=None):
                if cmd == 'lspartition':
                    return [{'name': 'part0_draft', 'id': '0', 'uuid': '123'}]
                return None

            svc_obj_info_mock.side_effect = mock_svc_obj_info

            sp = IBMSVCSnapshotPolicy()
            with pytest.raises(AnsibleFailJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn("Parameter [draftpartition] is not supported while creating a snapshot policy.", exc.value.args[0]['msg'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_create_flow_with_partition(self, svc_authorize_mock, svc_run_command_mock, svc_obj_info_mock):
        # partition given as UUID is passed as-is to mksnapshotpolicy
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'partition': '058C1215-9786-5C3E-AC19-5E73D2F8B640',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'present'
        }):
            svc_obj_info_mock.return_value = None  # Policy doesn't exist
            svc_run_command_mock.return_value = {}

            sp = IBMSVCSnapshotPolicy()
            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])
            args, kwargs = svc_run_command_mock.call_args
            self.assertEqual(args[0], 'mksnapshotpolicy')
            self.assertEqual(args[1]['partition'], '058C1215-9786-5C3E-AC19-5E73D2F8B640')

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_update_flow_draftpartition_updated(self, svc_authorize_mock, svc_run_command_mock, svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'draftpartition': '058C1215-9786-5C3E-AC19-5E73D2F8B640',
            'state': 'present'
        }):
            def mock_svc_obj_info(cmd, cmdopts=None, cmdargs=None):
                if cmd == 'lssnapshotpolicy':
                    return {
                        "policy_id": "3",
                        "policy_name": "policy0",
                        "partition_name": "part0",
                        "draft_partition_name": "old_draft"
                    }
                if cmd == 'lssnapshotschedule':
                    return {
                        "backup_unit": "day",
                        "backup_interval": "1",
                        "backup_start_time": "210228180000",
                        "retention_days": "10"
                    }
                return None

            svc_obj_info_mock.side_effect = mock_svc_obj_info
            svc_run_command_mock.return_value = {}

            sp = IBMSVCSnapshotPolicy()
            sp.backupunit = 'day'
            sp.backupinterval = '1'
            sp.backupstarttime = '2102281800'
            sp.retentiondays = '10'

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['changed'])
            args, kwargs = svc_run_command_mock.call_args
            self.assertEqual(args[1]['draftpartition'], '058C1215-9786-5C3E-AC19-5E73D2F8B640')
            self.assertEqual(args[0], 'chsnapshotpolicy')

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_update_flow_draftpartition_no_change_when_matching(self, svc_authorize_mock, svc_run_command_mock, svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'draftpartition': 'part0_draft',
            'state': 'present'
        }):
            def mock_svc_obj_info(cmd, cmdopts=None, cmdargs=None):
                if cmd == 'lspartition':
                    return [{'name': 'part0_draft', 'uuid': 'draft_uuid'}]
                if cmd == 'lssnapshotpolicy':
                    return {
                        "policy_id": "3",
                        "policy_name": "policy0",
                        "partition_name": "part0",
                        "draft_partition_name": "part0_draft"
                    }
                if cmd == 'lssnapshotschedule':
                    return {
                        "backup_unit": "day",
                        "backup_interval": "1",
                        "backup_start_time": "210228180000",
                        "retention_days": "10"
                    }
                return None

            svc_obj_info_mock.side_effect = mock_svc_obj_info

            sp = IBMSVCSnapshotPolicy()
            sp.backupunit = 'day'
            sp.backupinterval = '1'
            sp.backupstarttime = '2102281800'
            sp.retentiondays = '10'

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_run_command')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_update_flow_draftpartition_no_change_when_published(self, svc_authorize_mock, svc_run_command_mock, svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'draftpartition': 'part0',
            'state': 'present'
        }):
            def mock_svc_obj_info(cmd, cmdopts=None, cmdargs=None):
                if cmd == 'lspartition':
                    return [{'name': 'part0', 'uuid': 'part0_uuid'}]
                if cmd == 'lssnapshotpolicy':
                    return {
                        "policy_id": "3",
                        "policy_name": "policy0",
                        "partition_name": "part0",
                        "draft_partition_name": ""
                    }
                if cmd == 'lssnapshotschedule':
                    return {
                        "backup_unit": "day",
                        "backup_interval": "1",
                        "backup_start_time": "210228180000",
                        "retention_days": "10"
                    }
                return None

            svc_obj_info_mock.side_effect = mock_svc_obj_info

            sp = IBMSVCSnapshotPolicy()
            sp.backupunit = 'day'
            sp.backupinterval = '1'
            sp.backupstarttime = '2102281800'
            sp.retentiondays = '10'

            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertFalse(exc.value.args[0]['changed'])

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_failure_idempotency_scope_mismatch(self, svc_authorize_mock, svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'partition': 'requested_part',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'present'
        }):
            def mock_svc_obj_info(cmd, cmdopts=None, cmdargs=None):
                if cmd == 'lspartition':
                    return [{'name': 'requested_part'}]
                if cmd == 'lssnapshotpolicy':
                    return {
                        "policy_id": "3",
                        "policy_name": "policy0",
                        "partition_name": "existing_different_part"
                    }
                return None

            svc_obj_info_mock.side_effect = mock_svc_obj_info

            sp = IBMSVCSnapshotPolicy()
            with pytest.raises(AnsibleFailJson) as exc:
                sp.apply()
            self.assertTrue(exc.value.args[0]['failed'])
            self.assertIn(
                "Scope mismatch: snapshot policy 'policy0' already exists under partition 'existing_different_part'. "
                "You cannot move a policy between scopes.",
                exc.value.args[0]['msg']
            )

    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi.svc_obj_info')
    @patch('ansible_collections.ibm.storage_virtualize.plugins.module_utils.'
           'ibm_svc_utils.IBMSVCRestApi._svc_authorize')
    def test_idempotency_omitted_partition(self, svc_authorize_mock, svc_obj_info_mock):
        with set_module_args({
            'clustername': 'clustername',
            'domain': 'domain',
            'username': 'username',
            'password': 'password',
            'name': 'policy0',
            'backupunit': 'day',
            'backupinterval': '1',
            'backupstarttime': '2102281800',
            'retentiondays': '10',
            'state': 'present'
        }):
            def mock_svc_obj_info(cmd, cmdopts=None, cmdargs=None):
                if cmd == 'lssnapshotpolicy':
                    return {
                        "policy_id": "3",
                        "policy_name": "policy0",
                        "partition_name": "existing_part"
                    }
                if cmd == 'lssnapshotschedule':
                    return {
                        "backup_unit": "day",
                        "backup_interval": "1",
                        "backup_start_time": "210228180000",
                        "retention_days": "10"
                    }
                return None

            svc_obj_info_mock.side_effect = mock_svc_obj_info

            sp = IBMSVCSnapshotPolicy()
            with pytest.raises(AnsibleExitJson) as exc:
                sp.apply()
            self.assertFalse(exc.value.args[0]['changed'])
            self.assertIn("in partition existing_part already exists. No modifications done.", exc.value.args[0]['msg'])


if __name__ == '__main__':
    unittest.main()
