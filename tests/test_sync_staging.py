import pytest

from verify_sync_staging import load_staging_config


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
