#!/usr/bin/env python3
"""
Package Scanner Backend
Fetches and analyzes installed packages using dpkg, apt, and related tools
"""

import subprocess
import re
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple


# Essential packages that should NEVER be removed
PROTECTED_PACKAGES = {
    'bash', 'libc6', 'libc-bin', 'libgcc-s1', 'gcc-12-base',
    'systemd', 'systemd-sysv', 'udev', 'dbus', 'libdbus-1-3',
    'apt', 'dpkg', 'base-files', 'base-passwd', 'coreutils',
    'util-linux', 'mount', 'login', 'passwd', 'shadow-utils',
    'grep', 'sed', 'gawk', 'tar', 'gzip', 'bzip2', 'xz-utils',
    'libssl3', 'openssl', 'ca-certificates', 'tzdata',
    'linux-image-generic', 'linux-headers-generic',
    'grub-common', 'grub-pc', 'grub2-common',
    'network-manager', 'ifupdown', 'iproute2',
    'init', 'sysvinit-utils', 'procps', 'psmisc',
    'python3', 'python3-minimal', 'python3.10', 'python3.11', 'python3.12',
    'perl', 'perl-base', 'libperl5.34',
}


def run_command(cmd: List[str], timeout: int = 30) -> Tuple[str, str, int]:
    """Run a shell command safely and return stdout, stderr, returncode."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", "Command timed out", 1
    except FileNotFoundError:
        return "", f"Command not found: {cmd[0]}", 1
    except Exception as e:
        return "", str(e), 1


def get_installed_packages() -> Dict[str, Dict]:
    """
    Fetch all installed packages with name, version, size, install date.
    Returns dict keyed by package name.
    """
    packages = {}

    # Get package list with size and status
    stdout, stderr, rc = run_command([
        'dpkg-query', '-W',
        '-f=${Package}\t${Version}\t${Installed-Size}\t${Status}\t${Section}\t${Priority}\t${Description}\n'
    ])

    if rc != 0:
        print(f"Error fetching packages: {stderr}")
        return packages

    for line in stdout.strip().split('\n'):
        if not line.strip():
            continue
        parts = line.split('\t')
        if len(parts) < 6:
            continue

        name, version, size_kb, status, section, priority = parts[0], parts[1], parts[2], parts[3], parts[4], parts[5]
        description = parts[6] if len(parts) > 6 else ""

        # Only include properly installed packages
        if 'installed' not in status:
            continue

        try:
            size_bytes = int(size_kb) * 1024 if size_kb.strip().isdigit() else 0
        except (ValueError, AttributeError):
            size_bytes = 0

        packages[name] = {
            'name': name,
            'version': version,
            'size': size_bytes,
            'size_display': format_size(size_bytes),
            'status': status,
            'section': section,
            'priority': priority,
            'description': description.strip(),
            'install_date': get_install_date(name),
            'is_essential': priority == 'required' or name in PROTECTED_PACKAGES,
            'is_protected': name in PROTECTED_PACKAGES,
            'category': 'unknown',
            'reverse_deps': [],
            'dependencies': [],
            'services': [],
            'risk_level': 'LOW',
        }

    return packages


def get_install_date(package_name: str) -> str:
    """Get the installation date of a package from dpkg log."""
    log_file = '/var/log/dpkg.log'
    if not os.path.exists(log_file):
        return 'Unknown'

    try:
        stdout, _, _ = run_command(['grep', f'install {package_name} ', log_file])
        if stdout:
            lines = stdout.strip().split('\n')
            last_line = lines[-1]
            date_match = re.match(r'(\d{4}-\d{2}-\d{2})', last_line)
            if date_match:
                return date_match.group(1)
    except Exception:
        pass

    # Try newer log files
    for i in range(1, 5):
        log_gz = f'/var/log/dpkg.log.{i}.gz'
        if os.path.exists(log_gz):
            try:
                stdout, _, _ = run_command(['zgrep', f'install {package_name} ', log_gz])
                if stdout:
                    lines = stdout.strip().split('\n')
                    date_match = re.match(r'(\d{4}-\d{2}-\d{2})', lines[-1])
                    if date_match:
                        return date_match.group(1)
            except Exception:
                pass

    return 'Unknown'


def get_auto_installed() -> set:
    """Get packages marked as automatically installed."""
    stdout, _, rc = run_command(['apt-mark', 'showauto'])
    if rc == 0:
        return set(stdout.strip().split('\n'))
    return set()


def get_manually_installed() -> set:
    """Get packages marked as manually installed."""
    stdout, _, rc = run_command(['apt-mark', 'showmanual'])
    if rc == 0:
        return set(stdout.strip().split('\n'))
    return set()


def get_held_packages() -> set:
    """Get packages marked as held."""
    stdout, _, rc = run_command(['apt-mark', 'showhold'])
    if rc == 0:
        return set(stdout.strip().split('\n'))
    return set()


def get_package_dependencies(package_name: str) -> List[str]:
    """Get direct dependencies of a package."""
    stdout, _, rc = run_command([
        'dpkg-query', '-W', '-f=${Depends}\n', package_name
    ])
    if rc != 0:
        return []

    deps = []
    raw = stdout.strip()
    if not raw:
        return []

    # Parse dependency string
    for dep in re.split(r',\s*', raw):
        # Remove version constraints
        dep_name = re.split(r'\s*\(', dep.strip())[0]
        # Handle alternatives (|)
        for alt in dep_name.split('|'):
            alt = alt.strip()
            if alt:
                deps.append(alt)

    return deps


def get_reverse_dependencies(package_name: str) -> List[str]:
    """Get packages that depend on this package."""
    stdout, _, rc = run_command(['apt-cache', 'rdepends', '--installed', package_name])
    if rc != 0:
        return []

    rdeps = []
    lines = stdout.strip().split('\n')
    # Skip header lines
    for line in lines[2:]:
        line = line.strip()
        if line and not line.startswith('|') and not line.startswith('<'):
            rdeps.append(line.lstrip('|').strip())

    return [r for r in rdeps if r]


def classify_packages(packages: Dict, auto_installed: set, manually_installed: set) -> Dict:
    """Classify packages into categories."""
    # Get orphan candidates from apt
    stdout, _, _ = run_command(['apt-get', 'autoremove', '--simulate'])
    orphan_candidates = set()
    if stdout:
        for line in stdout.split('\n'):
            if line.startswith('  ') and not line.startswith('  NOTE'):
                pkg = line.strip().split('/')[0]
                if pkg:
                    orphan_candidates.add(pkg)

    for name, pkg in packages.items():
        # Determine category
        if pkg['is_essential'] or pkg['priority'] in ('required', 'important'):
            category = 'core'
            risk = 'HIGH'
        elif name in manually_installed and name not in auto_installed:
            category = 'user'
            risk = 'LOW'
        elif name in orphan_candidates:
            category = 'orphan'
            risk = 'LOW'
        elif name in auto_installed:
            category = 'dependency'
            risk = 'MEDIUM'
        else:
            category = 'user'
            risk = 'LOW'

        # Override risk for protected packages
        if pkg['is_protected']:
            risk = 'HIGH'

        packages[name]['category'] = category
        packages[name]['risk_level'] = risk

    return packages


def get_services_for_package(package_name: str) -> List[Dict]:
    """Map a package to its systemd services."""
    services = []

    # Check if package has any systemd units
    stdout, _, rc = run_command([
        'dpkg-query', '-L', package_name
    ])

    if rc != 0:
        return services

    unit_files = []
    for line in stdout.split('\n'):
        line = line.strip()
        if '/lib/systemd/system/' in line or '/etc/systemd/system/' in line:
            if line.endswith('.service') or line.endswith('.socket') or line.endswith('.timer'):
                unit_files.append(os.path.basename(line))

    for unit in unit_files:
        status_out, _, _ = run_command(['systemctl', 'is-active', unit])
        is_active = status_out.strip() == 'active'

        enabled_out, _, _ = run_command(['systemctl', 'is-enabled', unit])
        is_enabled = enabled_out.strip() in ('enabled', 'static')

        services.append({
            'name': unit,
            'active': is_active,
            'enabled': is_enabled,
        })

    return services


def simulate_removal(package_name: str) -> Dict:
    """
    Simulate package removal using apt-get --simulate.
    Returns detailed removal impact analysis.
    """
    result = {
        'packages_removed': [],
        'packages_kept': [],
        'disk_freed': 0,
        'disk_freed_display': '',
        'services_affected': [],
        'risk_level': 'LOW',
        'risk_reasons': [],
        'would_break_core': False,
        'error': None,
    }

    stdout, stderr, rc = run_command([
        'apt-get', 'remove', '--simulate', '--auto-remove', package_name
    ], timeout=60)

    if rc != 0 and 'E:' in stderr:
        result['error'] = stderr
        return result

    removed = []
    for line in stdout.split('\n'):
        # Lines starting with "Remv" indicate removal
        if line.startswith('Remv '):
            parts = line.split()
            if len(parts) >= 2:
                pkg_name = parts[1]
                removed.append(pkg_name)

    result['packages_removed'] = removed

    # Calculate freed space
    total_freed = 0
    for pkg in removed:
        size_out, _, _ = run_command([
            'dpkg-query', '-W', '-f=${Installed-Size}\n', pkg
        ])
        try:
            total_freed += int(size_out.strip()) * 1024
        except (ValueError, AttributeError):
            pass

    result['disk_freed'] = total_freed
    result['disk_freed_display'] = format_size(total_freed)

    # Check risk
    protected_in_removal = [p for p in removed if p in PROTECTED_PACKAGES]
    if protected_in_removal:
        result['risk_level'] = 'HIGH'
        result['risk_reasons'].append(f"Would remove protected packages: {', '.join(protected_in_removal)}")
        result['would_break_core'] = True

    core_sections = {'admin', 'base', 'devel', 'libs', 'kernel', 'utils'}
    core_removals = []
    for pkg in removed:
        section_out, _, _ = run_command([
            'dpkg-query', '-W', '-f=${Section}\n', pkg
        ])
        if section_out.strip() in core_sections:
            core_removals.append(pkg)

    if core_removals and result['risk_level'] != 'HIGH':
        result['risk_level'] = 'MEDIUM'
        result['risk_reasons'].append(f"Affects system-level packages: {', '.join(core_removals[:3])}")

    if len(removed) > 5 and result['risk_level'] == 'LOW':
        result['risk_level'] = 'MEDIUM'
        result['risk_reasons'].append(f"Removes {len(removed)} packages including dependencies")

    return result


def get_cleanup_suggestions(packages: Dict) -> List[Dict]:
    """Generate cleanup suggestions."""
    suggestions = []

    # Orphan packages
    orphans = [p for p in packages.values() if p['category'] == 'orphan']
    if orphans:
        suggestions.append({
            'type': 'orphan',
            'title': 'Remove Orphaned Packages',
            'description': f'{len(orphans)} packages are no longer needed as dependencies',
            'packages': [p['name'] for p in orphans],
            'total_size': sum(p['size'] for p in orphans),
            'risk': 'LOW',
        })

    # Large user packages
    large_user = sorted(
        [p for p in packages.values() if p['category'] == 'user' and p['size'] > 50 * 1024 * 1024],
        key=lambda x: x['size'], reverse=True
    )[:10]

    if large_user:
        suggestions.append({
            'type': 'large',
            'title': 'Large User Packages',
            'description': 'These user-installed packages take significant disk space',
            'packages': [p['name'] for p in large_user],
            'total_size': sum(p['size'] for p in large_user),
            'risk': 'LOW',
        })

    return suggestions


def format_size(size_bytes: int) -> str:
    """Format byte size to human-readable string."""
    if size_bytes == 0:
        return '0 B'
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def get_dependency_tree(package_name: str, depth: int = 3) -> Dict:
    """Build a dependency tree for visualization."""
    def build_tree(pkg, current_depth, visited):
        if current_depth == 0 or pkg in visited:
            return {'name': pkg, 'children': [], 'truncated': pkg in visited}
        visited.add(pkg)
        deps = get_package_dependencies(pkg)
        children = []
        for dep in deps[:8]:  # Limit children for performance
            children.append(build_tree(dep, current_depth - 1, visited.copy()))
        return {'name': pkg, 'children': children, 'truncated': False}

    return build_tree(package_name, depth, set())
