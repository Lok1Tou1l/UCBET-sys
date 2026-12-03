from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.core.roles import ROLE_IDS, normalize_role
from app.modules.renovation.core.config import MODULE_ROOT
from app.modules.renovation.core.security import load_role_permissions


def test_hash_is_not_plaintext():
    assert hash_password("secret123") != "secret123"


def test_verify_correct_and_wrong_password():
    h = hash_password("secret123")
    assert verify_password("secret123", h)
    assert not verify_password("wrong", h)


def test_verify_garbage_hash_returns_false():
    assert verify_password("x", "not-a-hash") is False


def test_token_roundtrip():
    token = create_access_token(5, "teacher")
    data = decode_access_token(token)
    assert data["sub"] == "5" and data["role"] == "teacher"


def test_token_uses_canonical_role_aliases():
    token = create_access_token(5, "system administrator")
    assert decode_access_token(token)["role"] == "sys_admin"
    assert normalize_role("sysadmin") == "sys_admin"


def test_demo_leadership_roles_fold_into_department_head():
    assert normalize_role("Dean") == "dept_head"
    assert normalize_role("jury member") == "dept_head"


def test_renovation_role_map_matches_shared_catalog():
    role_map = load_role_permissions(
        MODULE_ROOT / "config" / "role_permissions.dev.json"
    )
    assert role_map.roles == ROLE_IDS
    assert role_map.permissions_for(["administrator"]) == {"*"}
    assert role_map.permissions_for(["dean"]) == frozenset()


def test_tampered_token_rejected():
    token = create_access_token(5, "teacher")
    assert decode_access_token(token + "x") is None
