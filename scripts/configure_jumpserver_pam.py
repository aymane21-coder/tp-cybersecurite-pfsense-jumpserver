"""
Configuration automatisée des TP 2 (TP1-TP6) et TP 3 (PAM avancé) dans JumpServer.

Exécution dans le conteneur jms_core (fournissez vos propres mots de passe via variables d'env) :
  docker exec -i \
    -e JMS_ADMIN_PASS="..." \
    -e ADMINSYS_PASS="..." \
    -e OPERATEUR_PASS="..." \
    -e TECHNICIEN_PASS="..." \
    -e ADMIN_M2_PASS="..." \
    -e OPER_M2_PASS="..." \
    -e TECH_M2_PASS="..." \
    -e PAMTEST_PASS="..." \
    -e ROUNDCUBE_PASS="..." \
    -e VAULT_ENC_KEY="..." \
    jms_core python /opt/jumpserver/apps/manage.py shell < scripts/configure_jumpserver_pam.py
"""
import os
import sys
import django

sys.path.insert(0, '/opt/jumpserver/apps')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'jumpserver.settings')
django.setup()

from orgs.models import Organization
from orgs.utils import tmp_to_org, tmp_to_root_org
from users.models import User, UserGroup, Preference
from assets.models import Host, Node, Platform, Protocol
from accounts.models import (
    Account,
    GatherAccountsAutomation,
    PushAccountAutomation,
    BackupAccountAutomation,
    IntegrationApplication,
)
from perms.models import AssetPermission
from acls.models import CommandFilterACL, CommandGroup
from settings.models import Setting
from rbac.models import Role, RoleBinding


def env_required(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise RuntimeError(f"Variable d'environnement manquante : {name}")
    return val


with tmp_to_root_org():
    # 1. Mot de passe admin JumpServer + paramètres MFA & Ansible
    admin = User.objects.get(username='admin')
    admin.set_password(env_required('JMS_ADMIN_PASS'))
    admin.need_update_password = False
    admin.save()

    for k, v in {
        'OTP_ISSUER_NAME': 'JumpServer',
        'OTP_VALID_WINDOW': '2',
        'SECURITY_MFA_AUTH_USER_TYPES': '["otp", "email"]',
        'ANSIBLE_DOCKER_ENABLED': 'false',
    }.items():
        Setting.objects.update_or_create(name=k, defaults={'value': v})

org = Organization.default()
with tmp_to_org(org):
    # 2. TP 2 — Nœud DMZ & Actif DMZ-WEB-01
    root_node = Node.org_root()
    dmz_node = Node.objects.filter(value='DMZ', parent_key=root_node.key).first() or root_node.create_child(value='DMZ')
    linux_platform = Platform.objects.get(name='Linux')
    host, _ = Host.objects.update_or_create(
        name='DMZ-WEB-01',
        defaults={
            'address': '192.168.20.5',
            'platform': linux_platform,
            'is_active': True,
            'comment': 'Serveur Web Nginx en DMZ',
        },
    )
    host.nodes.set([dmz_node])
    Protocol.objects.update_or_create(asset=host, name='ssh', defaults={'port': 22})

    # 3. TP 2 — 3 comptes SSH sur DMZ-WEB-01
    for uname, secret, priv, comment in [
        ('adminsys', env_required('ADMINSYS_PASS'), True, 'Compte administrateur avec sudo (sysadmins)'),
        ('operateur', env_required('OPERATEUR_PASS'), False, 'Compte supervision non privilégié'),
        ('technicien', env_required('TECHNICIEN_PASS'), False, 'Compte maintenance non privilégié'),
    ]:
        Account.objects.update_or_create(
            asset=host,
            username=uname,
            defaults={
                'name': uname,
                'secret_type': 'password',
                'secret': secret,
                'privileged': priv,
                'is_active': True,
                'comment': comment,
            },
        )

    # 4. TP 2 — Groupes & Utilisateurs JumpServer
    groups = {}
    for gname, gdesc in [
        ('G_ADMIN', 'Groupe Administrateurs DMZ'),
        ('G_OPERATEUR', 'Groupe Opérateurs Supervision'),
        ('G_TECHNICIEN', 'Groupe Techniciens Maintenance'),
    ]:
        groups[gname], _ = UserGroup.objects.update_or_create(name=gname, defaults={'comment': gdesc})

    user_role = Role.objects.filter(name='User').first()
    org_user_role = Role.objects.filter(name='OrgUser').first()
    users = {}
    for uname, full_name, email, pwd, gname in [
        ('admin.m2', 'Administrateur', 'admin.m2@lab-m2.local', env_required('ADMIN_M2_PASS'), 'G_ADMIN'),
        ('operateur.m2', 'Opérateur', 'operateur.m2@lab-m2.local', env_required('OPER_M2_PASS'), 'G_OPERATEUR'),
        ('technicien.m2', 'Technicien', 'technicien.m2@lab-m2.local', env_required('TECH_M2_PASS'), 'G_TECHNICIEN'),
    ]:
        u = User.objects.filter(username=uname).first() or User(username=uname, name=full_name, email=email)
        u.name, u.email, u.is_active, u.need_update_password = full_name, email, True, False
        u.set_password(pwd)
        u.save()
        u.groups.set([groups[gname]])
        if user_role:
            RoleBinding.objects.get_or_create(user=u, role=user_role, scope='system')
        if org_user_role:
            RoleBinding.objects.get_or_create(user=u, role=org_user_role, scope='org', org=org)
        users[uname] = u

    # 5. TP 2 — Autorisations RBAC (Connect=1, Upload=2, Download=4, Copy=8, Paste=16, Delete=32)
    for pname, grp, accs, actions in [
        ('ADMIN-DMZ', groups['G_ADMIN'], ['adminsys'], 1 | 2 | 4 | 8 | 16 | 32),
        ('OPERATEUR-DMZ', groups['G_OPERATEUR'], ['operateur'], 1),
        ('TECHNICIEN-DMZ', groups['G_TECHNICIEN'], ['technicien'], 1),
    ]:
        perm, _ = AssetPermission.objects.update_or_create(
            name=pname,
            defaults={'accounts': accs, 'protocols': ['ssh'], 'actions': actions, 'is_active': True},
        )
        perm.user_groups.set([grp])
        perm.assets.set([host])

    # 6. TP 2 — Command Filter ACL BLOCK-TECHNICIEN
    cmd_grp, _ = CommandGroup.objects.update_or_create(
        name='CMD-INTERDITES-TECHNICIEN',
        defaults={
            'type': 'command',
            'content': '\n'.join([
                'reboot', 'shutdown', 'poweroff', 'useradd', 'userdel',
                'passwd', 'systemctl restart', 'rm -rf',
                'sudo reboot', 'sudo useradd', 'sudo passwd',
            ]),
            'ignore_case': True,
        },
    )
    acl, _ = CommandFilterACL.objects.update_or_create(
        name='BLOCK-TECHNICIEN',
        defaults={
            'priority': 10,
            'action': 'reject',
            'is_active': True,
            'users': {'type': 'attrs', 'attrs': [{'name': 'groups', 'match': 'm2m', 'value': [str(groups['G_TECHNICIEN'].id)]}]},
            'assets': {'type': 'ids', 'ids': [str(host.id)]},
            'accounts': ['technicien'],
        },
    )
    acl.command_groups.set([cmd_grp])

    # 7. TP 3 — Chiffrement de fichiers, Découverte, Envoi, Sauvegarde & Application Web
    with tmp_to_root_org():
        for u in [admin, users['admin.m2']]:
            Preference.objects.update_or_create(
                user=u, category='basic', name='secret_key',
                defaults={'value': env_required('VAULT_ENC_KEY'), 'encrypted': True},
            )

    disc, _ = GatherAccountsAutomation.objects.update_or_create(
        name='DISCOVERY-DMZ-01',
        defaults={'is_sync_account': True, 'check_risk': True, 'is_periodic': False, 'is_active': True},
    )
    disc.nodes.set([dmz_node])
    disc.assets.set([host])

    push, _ = PushAccountAutomation.objects.update_or_create(
        name='ENVOI-TEST-DMZ',
        defaults={
            'accounts': ['pamtest'],
            'secret_type': 'password',
            'secret_strategy': 'specific',
            'secret': env_required('PAMTEST_PASS'),
            'check_conn_after_change': True,
            'is_periodic': False,
            'is_active': True,
        },
    )
    push.nodes.set([dmz_node])
    push.assets.set([host])

    bkp, _ = BackupAccountAutomation.objects.update_or_create(
        name='BACKUP-ADMIN-DMZ-01',
        defaults={
            'types': ['host/linux'],
            'backup_type': 'email',
            'is_password_divided_by_email': True,
            'is_periodic': False,
            'is_active': True,
        },
    )
    bkp.recipients_part_one.set([admin])
    bkp.recipients_part_two.set([users['admin.m2']])

    rc_acc, _ = Account.objects.update_or_create(
        asset=host,
        username='roundcube',
        defaults={
            'name': 'roundcube-app',
            'secret_type': 'password',
            'secret': env_required('ROUNDCUBE_PASS'),
            'privileged': False,
            'is_active': True,
        },
    )
    app, _ = IntegrationApplication.objects.update_or_create(
        name='ROUNDCUBE-DMZ',
        defaults={'ip_group': ['192.168.20.5'], 'is_active': True},
    )
    app.accounts.set([rc_acc])

print("[OK] Configuration complète TP 2 + TP 3 appliquée avec succès.")
