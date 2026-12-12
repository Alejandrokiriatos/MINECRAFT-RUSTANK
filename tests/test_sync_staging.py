import pytest

from verify_sync_staging import load_staging_config
from verify_sync_staging import _validate_staging_repository_metadata


def test_staging_repository_requires_private_visibility():
    with pytest.raises(RuntimeError, match="debe ser privado"):
        _validate_staging_repository_metadata({"private": False, "permissions": {"push": True}})


@pytest.mark.parametrize("permissions", [None, {}, {"pull": True}, {"push": False}, {"push": None}])
def test_staging_repository_fails_closed_without_confirmed_push_permission(permissions):
    with pytest.raises(RuntimeError, match="no confirmó el permiso de escritura"):
        _validate_staging_repository_metadata({"private": True, "permissions": permissions})


def test_staging_repository_accepts_private_repo_with_explicit_push_permission():
    _validate_staging_repository_metadata({"private": True, "permissions": {"pull": True, "push": True}})



def test_staging_config_requires_its_own_token():
    with pytest.raises(RuntimeError, match="GH_STAGING_TOKEN"):
        load_staging_config({"GH_STAGING_REPO": "owner/staging"})


def test_staging_config_rejects_production_repository():
    env = {
        "GH_STAGING_TOKEN": "staging-token",
        "GH_STAGING_REPO": "Alejandrokiriatos/GAME-ANK-DATA",
        "GH_DATA_REPO": "Alejandrokiriatos/GAME-ANK-DATA",
    }
    with pytest.raises(RuntimeError, match="producción"):
        load_staging_config(env)


def test_staging_config_requires_separate_credentials():
    env = {
        "GH_STAGING_TOKEN": "same-token",
        "GH_TOKEN": "same-token",
        "GH_STAGING_REPO": "owner/private-staging",
        "GH_DATA_REPO": "owner/production-data",
    }
    with pytest.raises(RuntimeError, match="credencial separada"):
        load_staging_config(env)


def test_staging_config_rejects_public_or_malformed_repo_name_shape():
    env = {
        "GH_STAGING_TOKEN": "staging-token",
        "GH_STAGING_REPO": "https://github.com/owner/staging",
    }
    with pytest.raises(RuntimeError, match="formato"):
        load_staging_config(env)


def test_staging_config_accepts_isolated_private_repository():
    env = {
        "GH_STAGING_TOKEN": "staging-token",
        "GH_STAGING_REPO": "owner/private-staging",
        "GH_DATA_REPO": "owner/production-data",
        "GH_TOKEN": "production-token",
        "GH_STAGING_BRANCH": "main",
        "GH_STAGING_PATH_PREFIX": "integration/probes",
    }
    config = load_staging_config(env)
    assert config == {
        "token": "staging-token",
        "repository": "owner/private-staging",
        "branch": "main",
        "path_prefix": "integration/probes",
    }


def test_staging_config_rejects_unsafe_path_prefix():
    env = {
        "GH_STAGING_TOKEN": "staging-token",
        "GH_STAGING_REPO": "owner/private-staging",
        "GH_STAGING_PATH_PREFIX": "../production",
    }
    with pytest.raises(RuntimeError, match="ruta segura"):
        load_staging_config(env)
