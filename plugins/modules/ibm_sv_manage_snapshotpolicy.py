#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright (C) 2022 IBM CORPORATION
# Author(s): Shilpi Jain <shilpi.jain1@ibm.com>
#            Sandip Gulab Rajbanshi <sandip.rajbanshi@ibm.com>
#
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = '''
---
module: ibm_sv_manage_snapshotpolicy
short_description: This module manages snapshot policy configuration on IBM Storage Virtualize family systems
version_added: "1.9.0"
description:
  - Ansible interface to manage 'mksnapshotpolicy', 'chsnapshotpolicy' and 'rmsnapshotpolicy' snapshot policy commands.
  - Snapshot policy is introduced in IBM Storage Virtualize 8.5.1.0.
options:
    clustername:
        description:
            - The hostname or management IP of the Storage Virtualize system.
        required: true
        type: str
    domain:
        description:
            - Domain for the Storage Virtualize system.
            - Valid when hostname is used for the parameter I(clustername).
        type: str
    username:
        description:
            - REST API username for the Storage Virtualize system.
            - The parameters I(username) and I(password) are required if not using I(token) to authenticate a user.
        type: str
    password:
        description:
            - REST API password for the Storage Virtualize system.
            - The parameters I(username) and I(password) are required if not using I(token) to authenticate a user.
        type: str
    token:
        description:
            - The authentication token to verify a user on the Storage Virtualize system.
            - To generate a token, use the M(ibm.storage_virtualize.ibm_svc_auth) module.
        type: str
    log_path:
        description:
            - Path of debug log file.
        type: str
    state:
        description:
            - Creates (C(present)) or deletes (C(absent)) a snapshot policy.
            - Resume (C(resume)) or suspend (C(suspend)) the snapshot policy, system-wide.
        choices: [ present, absent, suspend, resume ]
        required: true
        type: str
    name:
        description:
            - Specifies a unique name or UUID of the snapshot policy.
            - Not applicable when I(state=suspend) or I(state=resume).
        type: str
    old_name:
        description:
            - Specifies the old name or UUID of the snapshot policy during renaming.
            - Valid when I(state=present), to rename an existing snapshot policy.
        type: str
    backupunit:
        description:
            - Specifies the backup unit in mentioned metric.
            - Applies when I(state=present).
        choices: [ minute, hour, day, week, month ]
        type: str
    backupinterval:
        description:
            - Specifies the backup interval.
            - Applies when I(state=present).
        type: str
    backupstarttime:
        description:
            - Specifies the start time of backup in the format YYMMDDHHMM.
            - Applies when I(state=present).
        type: str
    retentiondays:
        description:
            - Specifies the retention days for the backup.
            - Applies when I(state=present).
        type: str
    removefromvolumegroups:
        description:
            - Specify to remove the volume group association from the snapshot policy.
            - Applies when I(state=absent).
            - This option is allowed only for SecurityAdmin users.
        type: bool
    partition:
        description:
            - Specifies the partition name or UUID.
            - Partition snapshot policies are immutable, so partition is valid only to create a policy, and to check or delete one.
        type: str
        version_added: '3.6.0'
    draftpartition:
        description:
            - Specifies the draft partition name or ID.
            - Assigns a partition snapshot policy to a draft partition during a partition split operation.
        type: str
        version_added: '3.6.0'
    validate_certs:
        description:
            - Validates certification.
        default: false
        type: bool
author:
    - Shilpi Jain(@Shilpi-J)
    - Sandip Gulab Rajbanshi (@sandip-rajbanshi)
notes:
    - This module supports C(check_mode).
'''

EXAMPLES = '''
- name: Create snapshot policy
  ibm.storage_virtualize.ibm_sv_manage_snapshotpolicy:
    clustername: "{{ cluster }}"
    username: "{{ username }}"
    password: "{{ password }}"
    name: policy0
    backupunit: day
    backupinterval: 1
    backupstarttime: 2102281800
    retentiondays: 15
    state: present
- name: Create a partition snapshot policy
  ibm.storage_virtualize.ibm_sv_manage_snapshotpolicy:
    clustername: "{{ cluster }}"
    username: "{{ username }}"
    password: "{{ password }}"
    name: policy1
    backupunit: day
    backupinterval: 1
    backupstarttime: 2102281800
    retentiondays: 15
    partition: partition0
    state: present
- name: Assign an existing partition snapshot policy to a draft partition during partition split
  ibm.storage_virtualize.ibm_sv_manage_snapshotpolicy:
    clustername: "{{ cluster }}"
    username: "{{ username }}"
    password: "{{ password }}"
    name: policy1
    draftpartition: draftpartition0
    state: present
- name: Suspend snapshot policy functionality
  ibm.storage_virtualize.ibm_sv_manage_snapshotpolicy:
    clustername: "{{ cluster }}"
    username: "{{ username }}"
    password: "{{ password }}"
    state: suspend
- name: Resume snapshot policy functionality
  ibm.storage_virtualize.ibm_sv_manage_snapshotpolicy:
    clustername: "{{ cluster }}"
    username: "{{ username }}"
    password: "{{ password }}"
    state: resume
- name: Delete snapshot policy
  ibm.storage_virtualize.ibm_sv_manage_snapshotpolicy:
    clustername: "{{ cluster }}"
    username: "{{ username }}"
    password: "{{ password }}"
    name: policy0
    state: absent
'''

RETURN = '''#'''

from traceback import format_exc
from ansible.module_utils.basic import AnsibleModule
from ansible_collections.ibm.storage_virtualize.plugins.module_utils.ibm_svc_utils import (
    IBMSVCRestApi, is_uuid, svc_argument_spec, get_logger
)
from ansible.module_utils.common.text.converters import to_native


class IBMSVCSnapshotPolicy:

    def __init__(self):
        argument_spec = svc_argument_spec()
        argument_spec.update(
            dict(
                state=dict(
                    type='str',
                    required=True,
                    choices=['present', 'absent', 'suspend', 'resume']
                ),
                name=dict(
                    type='str',
                ),
                old_name=dict(
                    type='str',
                ),
                backupunit=dict(
                    type='str',
                    choices=['minute', 'hour', 'day', 'week', 'month'],
                ),
                backupinterval=dict(
                    type='str',
                ),
                backupstarttime=dict(
                    type='str',
                ),
                retentiondays=dict(
                    type='str',
                ),
                removefromvolumegroups=dict(
                    type='bool'
                ),
                partition=dict(
                    type='str',
                ),
                draftpartition=dict(
                    type='str',
                ),
            )
        )

        self.module = AnsibleModule(argument_spec=argument_spec,
                                    supports_check_mode=True)

        # Required parameters
        self.name = self.module.params['name']
        self.old_name = self.module.params.get('old_name')
        self.state = self.module.params['state']
        self.backupunit = self.module.params.get('backupunit', '')
        self.backupinterval = self.module.params.get('backupinterval', '')
        self.backupstarttime = self.module.params.get('backupstarttime', '')
        self.retentiondays = self.module.params.get('retentiondays', '')
        self.removefromvolumegroups = self.module.params.get('removefromvolumegroups', False)
        self.partition = self.module.params.get('partition')
        self.draftpartition = self.module.params.get('draftpartition')

        self.basic_checks()

        # Variable to cache data
        self.snapshot_policy_details = None

        # logging setup
        self.log_path = self.module.params['log_path']
        log = get_logger(self.__class__.__name__, self.log_path)
        self.log = log.info
        self.changed = False
        self.msg = ''

        self.restapi = IBMSVCRestApi(
            module=self.module,
            clustername=self.module.params['clustername'],
            domain=self.module.params['domain'],
            username=self.module.params['username'],
            password=self.module.params['password'],
            validate_certs=self.module.params['validate_certs'],
            log_path=self.log_path,
            token=self.module.params['token']
        )

    def basic_checks(self):
        if self.state == 'present':
            if not self.name:
                self.module.fail_json(msg="Missing mandatory parameter: name")

            fields = ['backupinterval', 'backupstarttime', 'retentiondays', 'backupunit']
            if self.old_name:
                rename_fields = fields + ['partition', 'draftpartition']
                exists = [field for field in rename_fields if getattr(self, field)]
                if exists:
                    self.module.fail_json(
                        msg="Parameters {0} not supported while renaming a snapshot policy.".format(exists)
                    )
            else:
                if not self.draftpartition:
                    exists = list(filter(lambda x: not getattr(self, x), fields))

                    if any(exists):
                        self.module.fail_json(
                            msg="State is present but following parameters are missing: {0}".format(', '.join(exists))
                        )

            if self.removefromvolumegroups:
                self.module.fail_json(
                    msg="`removefromvolumegroups` parameter is not supported when state=present"
                )
        elif self.state == 'absent':
            if not self.name:
                self.module.fail_json(msg="Missing mandatory parameter: name")

            fields = ['backupinterval', 'backupstarttime', 'retentiondays', 'backupunit', 'partition', 'draftpartition']
            exists = list(filter(lambda x: getattr(self, x) or getattr(self, x) == '', fields))

            if any(exists):
                self.module.fail_json(msg='{0} should not be passed when state=absent'.format(', '.join(exists)))
        elif self.state in ['suspend', 'resume']:
            if self.partition or self.draftpartition:
                self.module.fail_json(
                    msg="Parameters [partition] / [draftpartition] are invalid when state is {0}. "
                        "Use snapshotpolicysuspended in ibm_svc_manage_volumegroup for per-volume-group suspension.".format(self.state)
                )

            fields = ['name', 'backupinterval', 'backupstarttime', 'retentiondays', 'backupunit']
            exists = list(filter(lambda x: getattr(self, x) or getattr(self, x) == '', fields))

            if any(exists):
                self.module.fail_json(msg='{0} should not be passed when state={1}'.format(', '.join(exists), self.state))

    def partition_matches(self, requested, existing_name):
        """Compare a requested partition (name or UUID) with an existing partition name."""
        if not existing_name:
            return False
        if is_uuid(requested):
            info = self.restapi.svc_obj_info('lspartition', cmdopts=None, cmdargs=[existing_name])
            return bool(info) and info.get('uuid', '') == requested
        return requested == existing_name

    def policy_exists(self):
        merged_result = {}
        policy_info = None
        policy_info = self.restapi.svc_obj_info(
            cmd='lssnapshotpolicy',
            cmdopts=None,
            cmdargs=[self.name]
        )

        if policy_info:
            policy_detail = policy_info[0] if isinstance(policy_info, list) else policy_info
            if policy_detail:
                if is_uuid(self.name) and policy_detail.get('name'):
                    self.name = policy_detail.get('name')
                merged_result.update(policy_detail)

                try:
                    data = self.restapi.svc_obj_info(
                        cmd='lssnapshotschedule',
                        cmdopts=None,
                        cmdargs=[self.name]
                    )
                    if isinstance(data, list):
                        for d in data:
                            merged_result.update(d)
                    elif data:
                        merged_result.update(data)
                except Exception as e:
                    self.log("lssnapshotschedule lookup failed for %s: %s", self.name, str(e))

        self.snapshot_policy_details = merged_result
        return merged_result

    def snapshotpolicy_rename(self, policy_data):
        msg = None
        old_policy_data = self.restapi.svc_obj_info(
            cmd='lssnapshotpolicy',
            cmdopts=None,
            cmdargs=[self.old_name]
        )
        if not old_policy_data and not policy_data:
            self.module.fail_json(msg="Snapshot policy [{0}] does not exist.".format(self.old_name))
        elif old_policy_data and policy_data:
            old_name_from_sys = old_policy_data[0].get('name') if isinstance(old_policy_data, list) else old_policy_data.get('name')
            if old_name_from_sys == policy_data.get('policy_name'):
                msg = "Snapshot policy [{0}] already renamed.".format(self.name)
            else:
                self.module.fail_json(msg="Snapshot policy [{0}] already exists.".format(self.name))
        elif not old_policy_data and policy_data:
            if is_uuid(self.old_name):
                self.module.fail_json(msg="Snapshot policy with UUID [{0}] does not exist.".format(self.old_name))
            msg = "Snapshot policy with name [{0}] already exists.".format(self.name)
        elif old_policy_data and not policy_data:
            if self.module.check_mode:
                self.changed = True
                return msg

            cmd = 'chsnapshotpolicy'
            self.restapi.svc_run_command(cmd, {'name': self.name}, [self.old_name])
            self.changed = True
            msg = "Snapshot policy [{0}] has been successfully renamed to [{1}]".format(self.old_name, self.name)
        return msg

    def create_snapshot_policy(self):
        if is_uuid(self.name):
            self.module.fail_json(
                msg='Snapshot policy cannot be created with UUID. '
                    'Please specify user-defined snapshot policy name to create snapshot policy.'
            )
        if self.module.check_mode:
            self.changed = True
            return

        cmd = 'mksnapshotpolicy'
        cmdopts = {
            'name': self.name,
            'backupstarttime': self.backupstarttime,
            'backupinterval': self.backupinterval,
            'backupunit': self.backupunit,
            'retentiondays': self.retentiondays
        }
        if self.partition:
            cmdopts['partition'] = self.partition

        self.restapi.svc_run_command(cmd, cmdopts, cmdargs=None)
        self.log('Snapshot policy (%s) created', self.name)
        self.changed = True

    def snapshot_policy_probe(self):
        field_mappings = (
            ('backupinterval', self.snapshot_policy_details['backup_interval']),
            ('backupstarttime', self.snapshot_policy_details['backup_start_time']),
            ('retentiondays', self.snapshot_policy_details['retention_days']),
            ('backupunit', self.snapshot_policy_details['backup_unit'])
        )
        updates = []

        for field, existing_value in field_mappings:
            if field == 'backupstarttime':
                updates.append(existing_value != '{0}00'.format(getattr(self, field)))
            else:
                updates.append(existing_value != getattr(self, field))

        return updates

    def update_snapshot_policy(self):
        if self.module.check_mode:
            self.changed = True
            return

        cmd = 'chsnapshotpolicy'
        cmdopts = {
            'draftpartition': self.draftpartition
        }
        self.restapi.svc_run_command(cmd, cmdopts, [self.name])
        self.log('Snapshot policy (%s) draftpartition changed to %s', self.name, self.draftpartition)
        self.changed = True

    def delete_snapshot_policy(self):
        if self.module.check_mode:
            self.changed = True
            return

        cmd = 'rmsnapshotpolicy'
        cmdargs = [self.name]
        cmdopts = None

        if self.removefromvolumegroups:
            cmdopts = {
                'removefromvolumegroups': True
            }

        self.restapi.svc_run_command(cmd, cmdopts=cmdopts, cmdargs=cmdargs)
        self.log('Snapshot policy (%s) deleted', self.name)
        self.changed = True

    def update_snapshot_scheduler(self):
        if self.module.check_mode:
            self.changed = True
            return

        cmd = 'chsystem'
        cmdopts = {'snapshotpolicysuspended': 'yes' if self.state == 'suspend' else 'no'}

        self.restapi.svc_run_command(cmd, cmdopts=cmdopts, cmdargs=None)
        self.log('Snapshot scheduler status changed: %s', self.state)
        self.changed = True

    def apply(self):
        if self.state in ['resume', 'suspend']:
            self.update_snapshot_scheduler()
            self.msg = 'Snapshot scheduler {0}ed'.format(self.state.rstrip('e'))
        else:
            policy_data = self.policy_exists()
            if self.state == "present" and self.old_name:
                if self.name == self.old_name:
                    self.msg = "Snapshot policy's name is same as old name."
                else:
                    self.msg = self.snapshotpolicy_rename(policy_data)
            elif self.state == "absent" and self.old_name:
                self.module.fail_json(msg="Rename functionality is not supported when 'state' is absent.")
            else:
                if policy_data:
                    existing_p = policy_data.get('partition_name', '')
                    scope_str = " in partition {0}".format(existing_p) if existing_p else ""
                    if self.state == 'present':
                        # Check scope mismatch first
                        if self.partition:
                            if not self.partition_matches(self.partition, existing_p):
                                self.module.fail_json(
                                    msg="Scope mismatch: snapshot policy '{0}' already exists under partition '{1}'. "
                                        "You cannot move a policy between scopes.".format(self.name, existing_p)
                                )

                        if self.draftpartition:
                            # Schedule checking is not applicable for draftpartition updates
                            existing_dp = policy_data.get('draft_partition_name', '')

                            # Check if draftpartition needs update
                            draft_changed = False
                            if self.partition_matches(self.draftpartition, existing_dp):
                                self.log("Draftpartition matches existing draft_partition_name. No change needed.")
                            elif not existing_dp and self.partition_matches(self.draftpartition, existing_p):
                                self.log("Partition %s is already published and policy was already applied on partition.", self.draftpartition)
                            else:
                                draft_changed = True

                            if draft_changed:
                                self.update_snapshot_policy()
                                self.msg = 'Snapshot policy ({0}) for partition updated.'.format(self.name)
                            else:
                                self.msg = 'Snapshot policy ({0}){1} already exists. No modifications done.'.format(self.name, scope_str)
                                self.changed = False
                        else:
                            modifications = self.snapshot_policy_probe()
                            if any(modifications):
                                self.msg = 'Policy modification is not supported in ansible. Please delete and recreate new policy.'
                                self.changed = False
                            else:
                                self.msg = 'Snapshot policy ({0}){1} already exists. No modifications done.'.format(self.name, scope_str)
                                self.changed = False
                    else:
                        # Deleting a policy
                        self.delete_snapshot_policy()
                        self.msg = 'Snapshot policy ({0}) deleted.'.format(self.name)
                else:
                    if self.state == 'absent':
                        self.msg = 'Snapshot policy ({0}) does not exist. No modifications done.'.format(self.name)
                    else:
                        # Creating a policy
                        if self.draftpartition:
                            self.module.fail_json(
                                msg="Parameter [draftpartition] is not supported while creating a snapshot policy."
                            )
                        self.create_snapshot_policy()
                        self.msg = 'Snapshot policy ({0}) created.'.format(self.name)

        if self.module.check_mode:
            self.msg = 'skipping changes due to check mode.'

        self.module.exit_json(
            changed=self.changed,
            msg=self.msg
        )


def main():
    v = IBMSVCSnapshotPolicy()
    try:
        v.apply()
    except Exception as e:
        v.log("Exception in apply(): \n%s", format_exc())
        v.module.fail_json(msg="Module failed. Error [%s]." % to_native(e))


if __name__ == '__main__':
    main()
