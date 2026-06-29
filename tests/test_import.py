def test_import():
    """Verify the linkedin_mcp module is importable."""
    from linkedin_mcp import create_post, delete_post, get_profile

    assert callable(create_post)
    assert callable(delete_post)
    assert callable(get_profile)
